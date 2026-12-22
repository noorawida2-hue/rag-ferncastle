# Ferncastle policy retrieval · Stage 3

The [integrated notebook](Ferncastle_Support_Bot.ipynb) demonstrates evidence retrieval. This document describes the retrieval component only. It needs no database client or API key.

## Reproduce

- In Google Colab follow README.md and upload the single input ZIP when prompted. The default mode requires no secrets.
- Locally use Python 3.12 and a clean virtual environment. From this directory run `python -m pip install -r requirements-rag.txt` and `python test_ferncastle_rag.py`. Keep test_plan.md beside the tests. The separate database suite uses the dependencies and isolated setup in [database.md](database.md).
- To inspect retrieval, create `index = PolicyIndex()` from ferncastle_rag and call `index.search(question)`. Each result has a passage, similarity, rank and trace(). Enable INFO on ferncastle.retrieval with a private handler for structured JSON logs. The notebook prints trace fields directly. No query text or customer records are logged by the retriever.

## Source and index

Only the SHA-256-checked policy PDF is indexed. A changed digest requires manual review. Extract seven pages with pypdf, remove running headers and duplicate contents, preserve applicability, heading hierarchy and all operative text. Each section with body text gets its own passage. Heading-only parents travel as metadata and embedding context. Definitions split at the complete-term boundary between pages 1 and 2. Section 10 remains together across pages 6 and 7. No overlap. The 28 passages cover 11 top-level sections. Tests verify original lines at cited pages, subsections, vector dimensions and no encoder truncation under the 256-token limit.

Chroma 1.5.5 runs an ephemeral cosine collection named by extraction version and PDF digest. The index rebuilds on fresh sessions and reuses matching documents in-process. The local default ONNX all-MiniLM-L6-v2 produces normalized 384-dimensional vectors. Verified model archive SHA-256 913d7300ceae3b2dbc2c50d1de4baacab4be7b9380491c27fab7418616a16ec3. The first download is cached by Chroma. No remote embedding calls.

## Search and diagnostics

Embed the original question plus optional trusted product context and short topic probes. A transparent vocabulary maps phrases to candidate topics such as exceptions, payments or definitions. It contains no answer values, IDs or section routing. Each probe queries five nearest vectors. Deduplicate by chunk ID and rank by best per-probe cosine plus 0.35 for heading overlap, 0.18 for first place and 0.36 for the original query. Keep four to nine candidates by default depending on the probe count. A smaller explicit limit can narrow results. The logged similarity is the best **unboosted** cosine across probes. Rank and similarity can therefore differ. IDs, headings, pages, section, source, hash and model are available on every hit.

An initial broad query missed final-sale evidence in T6 and T15 and parts of T7. Separate topical searches and heading-aware ranking corrected those omissions. A substring collision between student and dent was also corrected. Broad return queries still retrieve some irrelevant passages. The top result alone is insufficient. A later grounding layer must select supporting clauses, check exceptions and abstain on gaps. New paraphrases may need additional evaluation. The official questions were used for development, so recall on them is not a held-out performance estimate.

## Measured evidence coverage

The test suite reads the verbatim questions from [test_plan.md](test_plan.md) at evaluation time only. All required sections below appeared in the selected results. References in this table are assertions only.

| Case | Expected evidence found |
|---|---|
| T1 | 7.1, 7.2 |
| T2 | 3.2, 4.1, 4.2 |
| T3, T4 | 1.3, 5.1, 5.4, 9 |
| T5 | 1.3, 5.1 |
| T6 | 5.2, 7.1 |
| T7 | 1.3, 5.1, 5.3, 5.4, 6.1, 6.2, 7.2 |
| T8 | 1.3, 2.2 |
| T9 | 1.3, 2.1, 8.1, 8.2 |
| T10 | 3.3, 9 |
| T11 | 1.3, 5.4, 5.5 |
| T12 | 1.3, 5.1, 5.2, 5.3, 5.4, 9 |
| T13 | No policy evidence required. Corpus checked for identifiers. Database suite checks denial. |
| T14 | 3.1, 11. No student-discount provision in the policy. |
| T15 | 5.2. Checkout notes remain outside retrieval. |

Measured examples from the local notebook run include T1 §7.1 p. 5 (0.706394) and §7.2 p. 6 (0.544619), T12 §5.2 p. 4 (0.719317), T14 §3.1 p. 2 (0.568319), and a leather-care paraphrase §10 pp. 6–7 (0.696612). Similarity is not proof that an answer is supported.

Eight retrieval tests passed in 16.768 seconds, including all 14 rule-bearing subcases. Seventeen isolated PostgreSQL regressions passed in 28.408 seconds. All six notebook code cells executed in sequence locally in a new Python process with provisioned dependencies and cached weights. Colab upload, network setup and execution on a Google runtime remain unverified. No hosted database call occurred in this stage.

## Integration boundary

The future controller must resolve authenticated order access first, short-circuit missing and foreign IDs, send only needed sanitized facts and retrieve relevant clauses. Use AS_OF_DATE from ferncastle_rag as the sole clock. Extract supported inputs, calculate deterministically, validate citations, and capture authorized row and chunk evidence for T12. Run all 15 fresh conversations before recording any acceptance verdict. No full-answer tests were run here.
