"""Evidence recall and provenance, never end-to-end answer grading."""
import hashlib
import json
import re
import unittest
from pathlib import Path

from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import ONNXMiniLM_L6_V2
from pypdf import PdfReader

from ferncastle_rag import PDF, SOURCE_SHA, PolicyIndex

# Test oracle only. No messages, IDs or expected citations enter the index.
NEEDED = {
    1: "7.1 7.2", 2: "3.2 4.1 4.2",
    3: "1.3 5.1 5.4 9", 4: "1.3 5.1 5.4 9",
    5: "1.3 5.1", 6: "5.2 7.1",
    7: "1.3 5.1 5.3 5.4 6.1 6.2 7.2",
    8: "1.3 2.2", 9: "1.3 2.1 8.1 8.2", 10: "3.3 9",
    11: "1.3 5.4 5.5", 12: "1.3 5.1 5.2 5.3 5.4 9",
    14: "3.1 11", 15: "5.2",
}


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = PolicyIndex()
        plan = Path(__file__).with_name("test_plan.md").read_text(encoding="utf-8-sig")
        cls.questions = {int(n): q for n, q in re.findall(
            r"^## T(\d+) [^\n]+\n\x60([^\n]+)\x60", plan, re.M)}

    def test_official_policy_recall(self):
        self.assertEqual(set(self.questions), set(range(1, 16)))
        for n, required in NEEDED.items():
            with self.subTest(case=n):
                hits = self.index.search(self.questions[n])
                found = [h.passage.section for h in hits]
                print(f"T{n}: " + " ".join(found))
                self.assertFalse(set(required.split()) - set(found), found)

    def test_t13_public_corpus_only(self):
        # The actual denial is tested in test_ferncastle_db. No policy answers it.
        self.assertIn("FC-24226", self.questions[13])
        for p in self.index.passages:
            self.assertNotRegex(p.text, r"\b(?:FC-\d+|C-\d+)\b")

    def test_no_student_discount_claim_in_source(self):
        text = " ".join(p.text for p in self.index.passages)
        self.assertNotIn("student", text.casefold())

    def test_sections_and_page_grounding(self):
        pages = [p.extract_text() for p in PdfReader(PDF).pages]
        self.assertEqual(hashlib.sha256(PDF.read_bytes()).hexdigest(), SOURCE_SHA)
        expected = set(re.findall(r"^(\d+\.\d+) ", "\n".join(pages), re.M))
        self.assertEqual(expected | {"1", "9", "10", "11"},
                         {p.section for p in self.index.passages})
        self.assertEqual({int(p.section.split(".")[0]) for p in self.index.passages},
                         set(range(1, 12)))
        for p in self.index.passages:
            source = "\n".join(pages[p.first_page-1:p.last_page])
            for line in p.text.splitlines():
                self.assertIn(line, source)
        for page in pages[1:]:
            for line in page.splitlines()[1:]:
                if not re.match(r"^\d+(\.\d+|\.) ", line):
                    self.assertTrue(any(line.strip() in p.text for p in self.index.passages), line)

    def test_vectors_and_token_budget(self):
        vectors = self.index.collection.get(include=["embeddings"])["embeddings"]
        self.assertEqual(vectors.shape, (28, 384))
        tokenizer = ONNXMiniLM_L6_V2().tokenizer
        tokenizer.no_truncation()
        tokenizer.no_padding()
        for p in self.index.passages:
            self.assertLessEqual(len(tokenizer.encode(f"{p.parent} | {p.heading}\n{p.text}").ids), 256)

    def test_definitions_and_trace(self):
        with self.assertLogs("ferncastle.retrieval", level="INFO") as logs:
            hits = self.index.search("What does white-glove mean? Definitions", limit=4)
        self.assertTrue(any(h.passage.section == "1.2" and "White-glove" in h.passage.text
                            for h in hits))
        self.assertEqual(json.loads(logs.records[0].getMessage()), [h.trace() for h in hits])
        self.assertNotIn("What does", logs.output[0])

    def test_semantic_without_topic_hint(self):
        hits = self.index.search("How should I clean my leather couch?")
        self.assertIn("10", [h.passage.section for h in hits])

    def test_reject_unbounded_or_empty(self):
        with self.assertRaises(ValueError):
            self.index.search(" ")
        with self.assertRaises(ValueError):
            self.index.search("test", limit=28)


if __name__ == "__main__":
    unittest.main(verbosity=2)
