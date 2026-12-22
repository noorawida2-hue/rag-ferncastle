Continue the Ferncastle Support Bot homework in the existing `rag-ferncastle` project.

Stages 1 and 2 have been implemented. The hosted Supabase C-104 PostgreSQL connection and customer isolation were tested.

We are now implementing Stage 3: Genuine RAG over the Ferncastle customer policy.

Read the instructor's original homework, requirements.md, architecture.md, test_plan.md, and the complete Ferncastle_Home_Policy.pdf.

## Goal

Build a fully functional, reproducible RAG system that retrieves relevant policy passages at question time.

The system must support all 15 official acceptance cases and must not hardcode policy answers.

## Requirements

1. Load and extract the entire Ferncastle_Home_Policy.pdf.
2. Preserve all 11 numbered policy sections and their subsections.
3. Split the document into meaningful, section-aware chunks, retaining section identifiers and page metadata.
4. Generate real embeddings using a low-cost or local embedding model.
5. Store the embeddings in a genuine vector store such as Chroma.
6. Implement semantic retrieval that returns relevant chunks and their section references.
7. Support questions requiring multiple sections, exceptions and definitions.
8. Ensure retrieved passages are grounded in the original PDF.
9. Do not paste the entire policy into the system prompt.
10. Do not copy policy rules, fees, percentages or return windows into the chatbot code.
11. Keep the simulated date February 15, 2027 in one configuration location.
12. Keep API credentials outside source files and notebook outputs.
13. Log retrieved chunk IDs, section numbers, similarity scores when available, and source metadata.
14. Preserve all existing PostgreSQL security protections and customer-isolation logic.

## Validation

Create automated retrieval tests covering the policy evidence needed for all 15 acceptance cases, including:

- Warranty and manufacturing defects.
- Delivery status and rescheduling.
- Standard returns and Club exemptions.
- Made-to-order and clearance exceptions.
- Damage-report deadlines.
- Price matching.
- Order cancellation.
- Mattress trials.
- Multi-item refunds.
- International delivery and unspecified discounts.

Do not claim that a full customer-support acceptance test passed merely because retrieval found a relevant passage.

Use the original PDF as the only authoritative source for policy rules.

## Colab

Create or extend a professional Google Colab notebook that:

- Runs from a fresh session after required setup.
- Loads the policy PDF.
- Builds or loads the vector index.
- Demonstrates real retrieval for representative customer questions.
- Displays retrieved passages and section references.
- Requires no hardcoded secrets.

## Documentation

Create:

- `ferncastle_rag.py`
- `test_ferncastle_rag.py`
- `rag.md`
- `prompts/03-rag-implementation.md`

Update requirements and architecture documentation if necessary.

Run all available tests and report actual results.

Do not:

- Reset or modify hosted Supabase.
- Weaken customer security.
- Fabricate retrieved passages.
- Hardcode expected T1–T15 responses.
- Publish to GitHub yet.

## Final report

Provide:

1. Files created or changed.
2. Chunking and embedding strategy.
3. Vector store configuration.
4. Actual retrieval examples with section identifiers.
5. Test results and any missing policy coverage.
6. Colab notebook validation.
7. Remaining work for integrating the RAG system with the secure orders database.

After finishing Stage 3, stop and report the results.
