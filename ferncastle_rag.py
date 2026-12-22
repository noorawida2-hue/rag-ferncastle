"""Local policy retrieval. No database, chat model or credential dependencies."""
import hashlib
import json
import logging
import re
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from pypdf import PdfReader

AS_OF_DATE = date.fromisoformat("2027-02-15")
PDF = Path(__file__).with_name("Ferncastle_Home_Policy.pdf")
SOURCE_SHA = "ed298abcf318e38051a2e629487e11abcf105ba11d4257d2b76d1473d3e194ae"
MODEL = "all-MiniLM-L6-v2"
LOG = logging.getLogger("ferncastle.retrieval")


@dataclass(frozen=True)
class Passage:
    section: str
    heading: str
    parent: str
    first_page: int
    last_page: int
    text: str

    @property
    def id(self):
        return f"policy-{self.section}-p{self.first_page}"

    def metadata(self):
        return {k: v for k, v in asdict(self).items() if k != "text"} | {
            "source": PDF.name, "sha256": SOURCE_SHA, "model": MODEL}


def extract_policy(path=PDF):
    """Only the approved PDF may populate this index. Keep tables intact."""
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Unexpected policy revision. Review the PDF before reindexing.")
    pages = PdfReader(path).pages
    if len(pages) != 7:
        raise ValueError("Incomplete policy")
    sections = {}
    parent = section = None
    for number, page in enumerate(pages, 1):
        lines = page.extract_text().splitlines()
        if "Customer Policy" not in lines[0]:
            raise ValueError("Unexpected page header")
        lines = lines[1:]
        if number == 1:
            # Preserve scope and effective date, skip duplicate contents entries.
            start = next(i for i, line in enumerate(lines) if line.startswith("Effective "))
            toc = [i for i, line in enumerate(lines) if line == "1. About this policy"]
            scope = lines[start:toc[0]]
            lines = lines[toc[1]:]
        for line in lines:
            line = line.strip()
            if not line:
                continue
            main = re.fullmatch(r"(\d+)\. (.+)", line)
            sub = re.fullmatch(r"(\d+\.\d+) (.+)", line)
            if main or sub:
                section, heading = (main or sub).groups()
                if main:
                    parent = heading
                if section in sections:
                    raise ValueError("Duplicate policy heading")
                sections[section] = (heading, parent, number, [(number, s) for s in scope]
                                     if section == "1" else [])
            else:
                sections[section][-1].append((number, line))
    passages = []
    for key, (heading, title, start, body) in sections.items():
        if not body:
            continue
        # Definitions exceed MiniLM's input budget. The page break separates terms.
        if key == "1.2":
            for page in sorted({n for n, _ in body}):
                passages.append(Passage(key, heading, title, page, page,
                                        "\n".join(s for n, s in body if n == page)))
        else:
            passages.append(Passage(key, heading, title, start, body[-1][0],
                                    "\n".join(line for _, line in body)))
    return passages


@dataclass(frozen=True)
class Hit:
    passage: Passage
    similarity: float
    rank: int

    def trace(self):
        return self.passage.metadata() | {"id": self.passage.id,
                                         "score": self.similarity, "rank": self.rank}


# Topic vocabulary only. All operative conditions and amounts come from the PDF.
TOPICS = (
    (r"return|refund|send .{0,15}back|exchange|changed my mind",
     "return windows;final sale items;fees and refunds;condition of returned items;"
     "Ferncastle Club;warranty periods;definitions;how we count days"),
    (r"scratch|\bdent|damage|broken|\btorn\b",
     "reporting damage;damage reported late;what the warranty does not cover;"
     "return windows;condition of returned items;fees and refunds;how we count days"),
    (r"warranty|mechanism|defect", "warranty periods;what the warranty does not cover"),
    (r"being delivered|delivery (?:date|time|slot|window)|when .{0,50}(?:deliver|arriv)", "delivery slots;assembly service prices;assembly booking"),
    (r"move|reschedul", "rescheduling a delivery;Ferncastle Club;how we count days"),
    (r"cheaper|price match|difference back|price drop", "price match;how we count days"),
    (r"cancel", "cancelling an order in-stock items;made-to-order items cancellation;"
     "prices and payment;how we count days"),
    (r"mattress|slept", "mattress trial;fees and refunds;how we count days"),
    (r"deliver to|abroad|international", "delivery methods and fees"),
    (r"discount|contact|support", "contact us customer care"),
)

class PolicyIndex:
    def __init__(self, path=PDF):
        self.passages = extract_policy(path)
        self.by_id = {p.id: p for p in self.passages}
        self.embed = DefaultEmbeddingFunction()
        self.client = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
        self.collection = self.client.get_or_create_collection(
            name="ferncastle-v2-" + SOURCE_SHA[:16], embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}})
        if not self.collection.count():
            vectors = self.embed([f"{p.parent} | {p.heading}\n{p.text}" for p in self.passages])
            self.collection.add(ids=list(self.by_id), embeddings=vectors,
                                documents=[p.text for p in self.passages],
                                metadatas=[p.metadata() for p in self.passages])
        stored = self.collection.get(include=["documents"])
        if dict(zip(stored["ids"], stored["documents"])) != {
                p.id: p.text for p in self.passages}:
            raise ValueError("Incomplete vector index")

    def search(self, question, *, context="", limit=9):
        """Context is optional sanitized product/category information from the app."""
        if not question.strip() or not 1 <= limit <= 12:
            raise ValueError("Provide a question and a limit from 1 to 12")
        query = " ".join((question, context)).strip()
        facets = [term for pattern, terms in TOPICS if re.search(pattern, query, re.I)
                  for term in terms.split(";")]
        probes = list(dict.fromkeys([query, *facets]))
        results = self.collection.query(query_embeddings=self.embed(probes), n_results=5,
                                        include=["distances"])
        best, priority = {}, {}
        for probe, ids, distances in zip(probes, results["ids"], results["distances"]):
            for pos, (key, distance) in enumerate(zip(ids, distances)):
                p = self.by_id[key]
                score = 1 - distance
                best[key] = max(best.get(key, -1), score)
                # Prefer the leading semantic match per facet and exact heading overlap.
                heading = p.heading.lower() in probe.lower()
                rank_score = score + .35 * heading + .18 * (pos == 0)
                if probe == query:
                    rank_score += .36
                priority[key] = max(priority.get(key, -1), rank_score)
        size = min(limit, max(4, len(probes) + 1))
        ranked = sorted(best, key=lambda k: (-priority[k], k))[:size]
        hits = [Hit(self.by_id[key], round(best[key], 6), i)
                for i, key in enumerate(ranked, 1)]
        LOG.info(json.dumps([h.trace() for h in hits]))
        return hits
