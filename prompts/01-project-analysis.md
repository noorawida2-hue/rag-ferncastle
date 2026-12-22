# 01 — Project analysis

User prompts in order, with blank lines normalized. Keep these outside the bot and index.

## Initial request

We are starting a new AI Agents homework project: Ferncastle Support Bot – RAG Meets the Orders Database.

The workspace contains the original homework materials:

- Ferncastle_Home_Policy.pdf
- data/ferncastle_seed.sql
- data/customers.csv
- data/products.csv
- data/orders.csv
- data/order_items.csv

This project is independent of all previous AI Agents assignments.

Our goal is a complete, professional, correct, reproducible academic submission that satisfies every instructor requirement.

STAGE 1 ONLY: Requirements analysis and implementation planning.

1. Inspect every provided source file carefully, including all numbered sections in the policy PDF, the full SQL schema, and all four CSV files.
2. Create a comprehensive requirements checklist based strictly on the instructor's original homework.
3. Map all 15 mandatory acceptance tests (T1–T15), including:
   - The exact customer ID.
   - The exact user message.
   - The expected facts, dates, fees, amounts, and policy citations.
   - The database rows and policy sections needed to answer.
   - Important privacy and security conditions.
4. Design an architecture that combines:
   - Genuine RAG retrieval over the policy PDF.
   - Vector embeddings stored in a vector database.
   - Database-backed, read-only order lookup.
   - Application-controlled customer identity.
   - Deterministic arithmetic for dates, fees, refunds, and totals.
   - Protection against prompt injection from customer notes.
   - A configurable, low-cost model.
   - A Google Colab notebook runnable from a fresh session.
5. Preserve the mandatory simulated current date: February 15, 2027. Store it in exactly one configuration location.
6. Treat expected answers from the homework as acceptance-test assertions, not as facts to hardcode into the chatbot.
7. Review the Supabase seed and its RLS implications. Propose a secure design that prevents cross-customer disclosure even if the model attempts to request another customer's order.
8. Create:
   - requirements.md
   - architecture.md
   - test_plan.md
   - roadmap.md
   - prompts/01-project-analysis.md
9. Document all design decisions that will later need to be explained in README.md.
10. Identify any mismatches, missing files, ambiguous rules, or data issues before implementation.

Do not implement the chatbot yet.\
Do not run SQL migrations yet.\
Do not request, print, or store API keys.\
Do not modify the original policy, SQL seed, or CSV fixtures.\
Do not publish anything to GitHub yet.

At the end, report:

- The complete file inventory.
- Verified database table and row counts.
- The proposed architecture.
- The 15-test coverage plan.
- Any unresolved problems.
- Whether the project is ready for Stage 2.

Stop after Stage 1.

## Follow-up

I have now added the instructor's original assignment document, `AI_Agents_Homework_RAG_Ferncastle.pdf`, to the project workspace.

Please read all six pages carefully, including:

- All requirements and technical constraints.
- All 15 acceptance tests (T1–T15), with exact expected results.
- The Supabase and RAG requirements.
- Security and customer privacy requirements.
- The complete submission checklist and grading expectations stated in the document.

Then continue Stage 1 exactly as previously requested.

Use the original PDF as the authoritative source of requirements, and the supplied policy, SQL, and CSV files as the authoritative implementation data.

Create the five planning deliverables, identify any inconsistencies, and report whether the project is ready for Stage 2.

Do not implement code or change the original data yet.
