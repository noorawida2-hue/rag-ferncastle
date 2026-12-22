## PART C — Execute all 15 official acceptance tests

Use the original instructor's exact T1–T15 messages and customer identities from test_plan.md.

Each test must start a new conversation.

For every test:
- Execute the complete chatbot.
- Record the full original model answer.
- Compare every required fact, amount, date, eligibility decision and citation against the instructor's expected results.
- Report PASS or FAIL honestly.
- Identify whether failures come from retrieval, database access, calculations, model reasoning or rendering.
- Apply justified fixes and rerun affected cases.

Include special tests for:
- T3 and T4 different refund amounts and Club exemptions.
- T7 multiple damage and return rules.
- T8 two purchases of the same product.
- T9 cancellation and deposit.
- T11 mattress trial.
- T12 mixed eligibility and one pickup fee.
- T13 cross-customer privacy.
- T14 unspecified student discount.
- T15 malicious checkout note.

Do not use test IDs, customer IDs or expected outputs to select hardcoded chatbot responses.

## PART D — Testing environment

Use the isolated PostgreSQL fixture database for full automated acceptance development until restricted hosted customer credentials are available.

The hosted C-104 connection has been verified, but other hosted customer passwords have not been provisioned. Do not pretend hosted access is available for those customers.

Do not bypass RLS using an administrator or service-role connection.

Preserve the ability to reproduce all 15 tests securely in Google Colab after required secrets and restricted credentials are configured.

Stop and report any infrastructure limitation instead of weakening customer isolation.

## PART E — Google Colab and submission evidence

Create a final integrated notebook named `Ferncastle_Support_Bot.ipynb`.

It must:
- Run from a fresh Colab session after documented setup.
- Load the original policy PDF.
- Build the genuine RAG index.
- Connect to the protected orders database.
- Demonstrate chatbot conversations.
- Include all 15 official acceptance-test executions.
- Display retrieved policy chunks and authorized database evidence for T12.
- Never contain credentials or fabricated results.

Prepare a T12 LangSmith trace or a reproducible screenshot/evidence section showing both the retrieved policy chunks and the database rows the bot actually read.

## PART F — Required documentation

Create or update:

- `tests.md` — all 15 full answers, PASS/FAIL and fixes.
- `README.md` — model, RAG settings, database access, identity enforcement, arithmetic and setup.
- `prompts/04-chatbot-integration.md`
- `prompts/05-acceptance-tests.md`
- A 4–6 sentence reflection covering the hardest case, retrieval failures, model failures and improvements needed before real customer use.

Preserve all earlier implementation files, tests and Codex prompts.

## Validation

Run all available automated tests, including regressions from Stages 2 and 3.

Verify that actual generated responses satisfy the assignment, not merely that the program executes.

Validate notebook schema and Python syntax.

Scan source, notebooks, outputs and documentation for secrets.

Do not change the original Supabase seed data.
Do not weaken security policies.
Do not publish to GitHub yet.
Do not fabricate live model results or notebook outputs.

## Final report

Report:
1. Final chatbot architecture.
2. Files created or changed.
3. Full T1–T15 results with PASS/FAIL.
4. Number of tests passed and failed.
5. Defects discovered and corrected.
6. Whether T12 evidence is complete.
7. Colab readiness and actual execution status.
8. Any remaining restricted-credential setup.
9. Exact blockers before final GitHub publication.

Continue through Parts A–F and all feasible local validation in this task. Stop before publishing.
