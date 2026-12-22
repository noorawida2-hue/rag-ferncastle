Continue the Ferncastle Support Bot homework in the existing `rag-ferncastle` workspace.

Stages 1–3 have been completed.

Verified progress:
- Original assignment and all 15 tests analyzed.
- Supabase schema and customer isolation implemented.
- C-104 hosted PostgreSQL connection and T13 database-level isolation verified.
- Genuine PDF RAG implemented using MiniLM embeddings and Chroma.
- 25 automated database and retrieval tests passed.

Our priority is to COMPLETE the remaining chatbot implementation and all 15 official acceptance tests efficiently, without sacrificing security or correctness.

Read the original assignment PDF, the full policy, test_plan.md, architecture.md, ferncastle_db.py, ferncastle_rag.py, and existing tests.

## PART A — Build the complete customer-support chatbot

1. Integrate real question-time RAG with authorized order lookups.
2. Implement a configurable, low-cost OpenAI model for interpreting customer questions and generating grounded responses.
3. Keep the generation model defined in one configuration location.
4. Use exactly February 15, 2027 as the simulated current date.
5. Set customer identity exclusively in the trusted application, not through model instructions.
6. Use only the existing restricted, read-only PostgreSQL access layer.
7. Reject cross-customer order requests without confirming whether unauthorized orders exist.
8. Treat customer notes and retrieved content as untrusted data.
9. Never allow the chatbot to modify orders, issue refunds, reschedule deliveries, or execute arbitrary SQL.
10. Cite actual numbered policy sections when applying rules.
11. Clearly distinguish missing policy evidence from verified policy prohibitions.
12. Do not invent order IDs, dates, product prices, fees or customer attributes.

## PART B — Accurate calculations

Implement deterministic, reusable financial and date calculations using Decimal and datetime.

Support:
- Return windows measured from delivery dates.
- Calendar-day rules from the retrieved policy.
- Club member exemptions.
- Restocking fees and pickup fees.
- Nonrefundable delivery fees.
- Price-match calculations.
- Cancellation and deposits.
- Warranty periods.
- Mattress trial windows.
- Multi-item refunds with different eligibility rules.

IMPORTANT:
Do not hardcode policy rules, percentages, fee amounts, return windows or expected acceptance-test answers into chatbot execution logic.

Extract applicable parameters and exceptions from retrieved policy evidence.

Use generic verified calculation functions, not free-form model arithmetic.


