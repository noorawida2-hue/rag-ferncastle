Stage 2 – Ferncastle Supabase Database Integration.

The instructor's original `ferncastle_seed.sql` has been successfully executed in my dedicated Supabase project named `ferncastle-support-bot`.

The verified database counts are:

- customers: 15
- products: 30
- orders: 42
- order_items: 64

Continue from the completed Stage 1 planning files.

Your task:

1. Inspect the existing database schema and security requirements.
2. Implement a secure, read-only Python database access layer using psycopg.
3. Ensure customer identity is supplied by the application, never selected or changed by the AI model.
4. Enforce customer-specific access in the database layer.
5. Use parameterized queries only.
6. Do not expose arbitrary SQL execution to the model.
7. Prepare a least-privilege database access setup. Do not apply new permissions or SQL changes to hosted Supabase without review.
8. Add tests for order retrieval, customer isolation, nonexistent orders and the T13 cross-customer privacy case.
9. Store all connection credentials only in environment variables or Google Colab Secrets.
10. Save this instruction in `prompts/02-database-integration.md`.
11. Document the implementation and test results.

Do not implement RAG yet.\
Do not modify or reset the existing Supabase seed data.\
Do not publish to GitHub yet.

Report the files created, tests passed, and the exact next step required from me to connect to Supabase securely.

## Security review follow-up

Review and correct the Stage 2 Ferncastle database security implementation before applying anything to hosted Supabase.

I reviewed `sql/review_reader.sql` and identified three concerns:

1. The RLS policies rely on the mutable session setting `ferncastle.customer_id`. This setting alone is not a trustworthy authentication mechanism if the database connection can execute arbitrary SQL.
2. The `ferncastle_reader` role has NOLOGIN. Ensure the proposed connection-role design is correct, including explicit read-only settings for the actual login role.
3. Review whether `customers.club_since` is required for accurate Ferncastle Club eligibility calculations.

Please:

- Inspect `review_reader.sql`, `ferncastle_db.py`, the original schema, and database.md.
- Design a secure application-controlled customer identity mechanism.
- Keep the model completely unable to choose another customer's identity or execute arbitrary SQL.
- Do not claim that RLS alone prevents impersonation if the reader can change the customer session variable.
- Ensure customer context cannot leak across reused connections or transactions.
- Preserve strict least-privilege database permissions.
- Add adversarial tests for cross-customer access and customer identity manipulation.
- Verify the actual login role receives read-only protections.
- Review the column permissions against all 15 acceptance tests.
- Update the proposed SQL, Python implementation, documentation, and tests where necessary.
- Run the isolated PostgreSQL integration tests.

IMPORTANT:\
Do not execute any SQL against hosted Supabase yet.\
Do not modify or reset the original Ferncastle data.\
Do not request or expose credentials.\
Do not begin Stage 3 RAG implementation.

Report the exact corrections, security test results, and whether the revised SQL is safe to apply to the dedicated Supabase project.

## Hosted connection preparation

Continue Stage 2 of the Ferncastle Support Bot project.

The revised `sql/review_reader.sql` was successfully applied to my dedicated hosted Supabase project.

Verified results:

- reader_role = 1
- customer_roles = 15
- security_policies = 4

Now prepare the secure hosted database connection.

1. Inspect the existing ferncastle_db.py and database.md.
2. Determine the correct Supabase connection method for the restricted PostgreSQL customer login roles.
3. Prepare secure credential configuration instructions without putting passwords or connection strings in SQL files, prompts, notebooks, logs, or Git.
4. Ensure the actual PostgreSQL authenticated session_user is preserved and matches the application-selected customer.
5. Prepare a safe connection test for C-104 and the T13 cross-customer isolation case.
6. Verify read-only access and confirm that no customer can retrieve another customer's orders.
7. Do not alter the original seed data or weaken the RLS policies.
8. Do not display or request secret values in chat.
9. Do not start full RAG implementation yet.

If hosted access cannot be verified without additional configuration, report exactly what I must do in the Supabase interface, one step at a time.

Report the current readiness and the next safe action.

## Restricted C-104 verification

Continue Stage 2 of the Ferncastle Support Bot project.

The hosted Supabase connection using the restricted C-104 PostgreSQL role has now been verified successfully.

Actual hosted results:

- session_user: ferncastle_c104
- current_user: ferncastle_c104
- read_only: on
- FC-24261 (authorized): 1
- FC-24226 (another customer's order): 0
- FC-99999 (nonexistent): 0

TLS 1.3 connection succeeded through the Session pooler.

Next:

1. Prepare and run the existing verify_hosted.py integration test for C-104.
2. Use secure interactive password input through Python getpass or a protected secret store. Never write credentials in source files, commands or logs.
3. Keep SSL certificate verification enabled.
4. Confirm authenticated identity and RLS enforcement.
5. Confirm the Python tools return only authorized orders.
6. Preserve the existing database and policies.
7. Run all local regression tests.
8. Record the hosted verification results in database.md.
9. Do not attempt tests for other customer logins that have not been provisioned.
10. Do not begin Stage 3 yet.

Report the actual test results and whether Stage 2 is ready for completion. Never print credentials or connection strings.
