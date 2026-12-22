# Stage 2 | Read-only order access

The operator reports 15 customers, 30 products, 42 orders and 64 items on ferncastle-support-bot. The source schema was reviewed locally. The operator applied review_reader.sql and reports one reader group, 15 customer roles and four policies. The operator verified the restricted C-104 login in psql. See the verification record below.

## Revised trust boundary

Install with `python -m pip install -r requirements-db.txt`. The trusted application constructs CustomerOrders once per authenticated session. In Colab the operator simulates authentication outside chat. Never derive that parameter from user text, model output or tool arguments. Only forward parsed JSON tool names and arguments to the already bound dispatch method. It allows list_my_orders with no arguments and get_order with only order_id. Never expose Python execution, dynamic method lookup, the constructor, credentials or database handles.

Each fixture customer has an independent PostgreSQL login. The server privately selects FERNCASTLE_PASSWORD_C104 for C-104, for example. A wrong login, elevated account, changed active role, missing read-only defaults or inactive RLS causes a service error before the order query. The NOLOGIN group ferncastle_reader carries column grants and SELECT policies only. Every login inherits the grants and has its own read-only default. A role default can be overridden, so database privileges deny writes independently and psycopg starts read-only transactions.

A mutable customer setting is never authentication. RLS compares customer and order ownership to the authenticated session_user suffix. Items and products must link to visible orders. Switching to the reader group leaves session_user unchanged. The application also filters by validated customer and checks every returned owner. Each call closes its connection on success or error. There is no customer variable to reset or inherit after commit or rollback. Avoid shared-backend identity pooling. Any future pool must partition connections by database login, reset state and verify session identity on each checkout. A compromised application with all secrets can use all accounts. Isolate secrets in a trusted backend for production. This 15-login design trades operational overhead for independent fixture isolation.

See PostgreSQL on [session identity](https://www.postgresql.org/docs/current/functions-info.html), [role settings](https://www.postgresql.org/docs/current/sql-alterrole.html) and [role membership](https://www.postgresql.org/docs/current/role-membership.html).

Return one dictionary per line, newest orders first. Count delivery_fee once per order. Invalid, absent and foreign IDs return the same empty list. Use the same neutral response for each, without existence hints. DatabaseUnavailable means service failure. Suppress internal errors and keep traces scoped.

## Acceptance column review

All owned reads join customer_id, order_id and sku. line_no identifies each item. Product name and category disambiguate references. This is one shared projection across order questions. Only forward needed facts to generation.

| Cases | Required evidence |
|---|---|
| T1, T14 | Public policy only, no database call |
| T2 | Bed name/category, status, delivery_slot, assembly_fee |
| T3, T4, T5 | delivered_date, club_member, made_to_order, clearance, delivery_method, delivery_fee, quantity, unit_price |
| T6 | Sectional name, category and made_to_order |
| T7 | Both items, delivered_date, return fields as T3 |
| T8 | Both order dates, SKU, current_price, unit_price, quantity, clearance |
| T9 | status, order_date, made_to_order, quantity, unit_price, delivery_fee, payment_method for installment caveat |
| T10 | status, delivery_slot, club_member |
| T11 | delivered_date, mattress category, unit_price and delivery_method |
| T12 | order_date for latest, delivered_date, all lines, return fields as T3 |
| T13 | Bound order ID and customer predicate, zero foreign rows |
| T15 | Mirror name and clearance, never checkout text |

Policy §9 requires active membership at request. club_member is the current flag in this frozen exercise. club_since records joining, not renewal or lapse. C-102 joined in 2025 and remains flagged active for T4. Do not infer expiry at the first anniversary. Historical eligibility would require membership history. Exclude club_since, delivery_zone (actual delivery fee is stored), full_name, email, city, customer_note and list_price.

## Selected endpoint and password provisioning plan

Session pooler, port 5432, database postgres. In Connect, expand the individual parameters and copy the exact host privately. The suffix after postgres. in the displayed username is the project reference. Save these two fields separately as FERNCASTLE_HOST and FERNCASTLE_PROJECT_REF. Never enter a full URI. C-104 is already provisioned on the original project. Do not reset existing logins.

The [shared pooler custom role format](https://supabase.com/kb/troubleshooting/tenant-or-user-not-found) is ROLE.PROJECT_REF. For C-104 the client builds ferncastle_c104.PROJECT_REF. PostgreSQL must report both session_user and current_user as ferncastle_c104. The verifier calls the same guard as the application before reading any fixture rows.

For a later approved password change use a trusted local terminal with recent psql (libpq 16+ for system roots). Disable recording, debug tracing and SQL echo. Use -X to bypass startup scripts, -W to prompt privately, and TLS verify-full. Use the dashboard admin username including its pooler suffix only for the administrative session. Inside psql the password command targets the unsuffixed restricted role. It sends a verifier instead of plaintext. Privileged statement logging may still capture verifier material. Check log redaction and access controls first, and stop if protection cannot be established. Do not use the dashboard password reset, SQL Editor, shell variables containing passwords in command lines or generated SQL files. Test C-104 first before provisioning others. Never grant the application administrator access.

## Hosted connection checklist (optional for Colab)

Do not rerun the seed or role setup. The SQL created LOGIN roles without passwords. A role count does not establish a usable password, correct backend identity or working TLS.

1. Open ferncastle-support-bot in Supabase. Click **Connect** at the top. Choose **Direct connection** on an IPv6-capable network or with direct IPv4 enabled. Otherwise choose **Session pooler** for IPv4. Use port 5432 and database postgres. Avoid transaction mode. View the individual parameters without copying a URI. Use the project reference from the dashboard project URL and the exact hostname for that mode.
2. For direct TLS, in **Database settings** download the server root certificate under SSL configuration. Store the public certificate in a private runtime-accessible path and configure FERNCASTLE_CA with its file path. For a publicly trusted pooler certificate use system trust (unset FERNCASTLE_CA). Keep verify-full enabled. See [Supabase connection guidance](https://supabase.com/docs/guides/database/connecting-to-postgres).
3. If the login has no password yet, use an administrator's private psql session outside the SQL Editor. Use a trusted psql client with PGSSLMODE set to verify-full and PGSSLROOTCERT set to the CA path or system with recent libpq. Specify the dashboard host, port, database and administrator username via psql flags -h, -p, -d and -U and use -W for hidden password entry. Never put a password on the command line. In that session enter only the meta-command `\password ferncastle_c104` and privately enter a unique generated password twice. Exit with `\q`. This changes authentication for that login only. Do not reset the project database password, change the reader group or use plaintext ALTER ROLE statements. See [psql password handling](https://www.postgresql.org/docs/current/app-psql.html). If administration is unavailable, stop here.
4. Set FERNCASTLE_HOST (hostname only), FERNCASTLE_PROJECT_REF (reference only), FERNCASTLE_PASSWORD_C104 (raw role password) and the optional CA path via a private process environment or Colab Secrets key panel. Grant access only to trusted code. Do not use command history, .env files, notebooks, logs or Git for values. The old DSN setting is retired. The client builds the username from the trusted ID and adds the project suffix for session pooling. It always requires the unsuffixed backend session_user and current_user to equal the selected login. If the endpoint substitutes another identity, stop and use direct connectivity. Never bypass the checks.
5. From the project root with requirements-db.txt installed run `python verify_hosted.py` (in a trusted Colab kernel use `%run verify_hosted.py` with the files uploaded). C-104 PASS requires the owned bed, empty T13 and nonexistent results, active RLS, expected role and read-only settings, no unexpected memberships or write grants, and only expected customer/order visibility. No attempted writes. Only status is emitted.
6. Repeat the private login setup for each remaining fixture role and the corresponding FERNCASTLE_PASSWORD_C101 through FERNCASTLE_PASSWORD_C115 settings. Run `python verify_hosted.py --all`. Require all 15 PASS lines, including the C-101 owner control. This checks all 42 order IDs against CSV ownership, independent of application predicates. It does not audit unrelated database functions or guarantee future configuration. Only C-104 has been verified on the original hosted project. Full hosted verification is optional.
## Isolated PostgreSQL verification

Install test-only pgserver==0.1.4 alongside requirements-db.txt and run `python test_ferncastle_db.py` on a private development machine. The suite uses temporary local authentication, schema and inserts from the seed excluding DROP, and the proposed SQL unchanged. It replaces the connection factory, never loads hosted settings and does not test TLS or passwords.

Windows, Python 3.12, psycopg 3.2.13. **17 tests passed, 0 failed in 17.338 seconds, including the new verifier for all 15 principals.** Each of 15 authenticated logins had the correct default, transaction mode and exact owned order set. The group could not log in. Checks covered retrieval, missing IDs, T13, minimal projection, Club flags, rejected identity and tool overrides, wrong login, admin rejection, transaction-local and persistent setting spoofing, role and session authorization changes, group role switching, commit and rollback, unfiltered reads on all four tables, write denial even with transaction read-only disabled, and protected columns. Conversational acceptance tests remain separate.

## C-104 hosted verification record

Operator-reported psql run through Session pooler on port 5432 with TLS 1.3. Both session_user and current_user were ferncastle_c104. Read-only was on. The authorized FC-24261 lookup returned one row. FC-24226 (T13) and FC-99999 (absent) each returned zero. This corroborates the privacy behavior for these probes. It does not independently test the Python tool path or all policies.

Run only `python -B verify_hosted.py --interactive` from the project root in a private Windows console with requirements-db.txt installed. Use the exact pooler host, project reference, path to the trusted CA used for psql and the restricted customer password in the hidden prompts. The interactive run keeps inputs in process memory only, clears the context on exit and refuses echoed fallback. It never uses the operator's admin login. Do not run --all against the hosted database until other logins are provisioned.

Python requires verified TLS, both identity checks, read-only default and transaction, active RLS on four tables, restricted grants, exact order ownership with no application predicate, no foreign item references, and matching list and detail tool results. The expected C-104 listing contains FC-24071 and FC-24261 only. The server TLS version above belongs to the operator's psql run. Local regression fixtures use isolated PostgreSQL and no hosted accounts.


Hosted Python status — the prior interactive C-104 verification process completed with exit code 0. This confirms its identity, read-only, scope, listing and T13 assertions. No additional hosted login was attempted during Stage 3.
