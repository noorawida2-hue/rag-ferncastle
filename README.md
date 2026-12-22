# Ferncastle Support Bot

[Open in Google Colab](https://colab.research.google.com/github/noorawida2-hue/rag-ferncastle/blob/main/Ferncastle_Support_Bot.ipynb)

A read-only support assistant for the fictional Ferncastle Home store. It combines local semantic search over the policy with customer-scoped PostgreSQL reads.

**Results** · [15 official answers](tests.md) · [T12 screenshots](evidence/README.md) · [Reflection](reflection.md) · [Codex prompts](prompts/)

The local rerun passed 15/15 deterministic conversations and 29 component and regression checks. OpenAI generation and execution on Google infrastructure are unverified. The separate hosted C-104 check passed previously. All other hosted accounts are optional for the default evaluation.

## Google Colab · no secrets required for the default run

**Python 3.13 fix.** Reopen the GitHub notebook above instead of rerunning a saved copy of the old installer. In Colab select **Runtime → Disconnect and delete runtime**, reconnect and confirm the first heading includes **native PostgreSQL**. If the download fallback is needed, use the updated ZIP from this same revision.

Colab uses Ubuntu PostgreSQL binaries from /usr/lib/postgresql, installed via apt when missing. No pgserver wheel is installed or imported there. Each run uses initdb and pg_ctl as a non-root OS user, creates a fresh private Unix socket with TCP disabled and loads the original schema and fixture records without the reset statement. An administrator connection verifies the temporary cluster location before provisioning. Only customer login roles execute chatbot reads. The demo also runs the C-104 identity, read-only, RLS and T13 checks. The temporary cluster shuts down after each context. No hosted customer password is required.

1. Click **Open in Google Colab** above. For a manual fallback download [the notebook](Ferncastle_Support_Bot.ipynb) and [its input ZIP](Ferncastle_Colab_inputs.zip) using **Download raw file** in GitHub. Leave the ZIP intact and keep its name.
2. If opening manually, in [Google Colab](https://colab.research.google.com/) select **File → Upload notebook** and choose the notebook. Use a fresh CPU runtime. Leave **live** and **hosted_demo** unchecked.
3. Choose **Runtime → Run all**. The notebook automatically fetches its verified ZIP from this repository. Only if prompted, upload Ferncastle_Colab_inputs.zip. The notebook verifies each file, installs pinned dependencies, downloads MiniLM and creates a temporary isolated database. It runs the demo, all 15 questions and the T12 evidence cells without hosted writes.
4. Check the printed verdicts, generation mode and T12 evidence. Choose **File → Save a copy in Drive**, open the copy and save it. Select **Share → General access → Anyone with the link → Viewer → Copy link**. If institutional sharing is limited, grant the lecturer Viewer access directly. Check the link from another account. Never share access to an authenticated runtime.

### Optional live settings

Use the Colab key icon to grant access to this trusted notebook only. Do not put values in source, outputs or Git. The settings below are independent.

- **live** uses OPENAI_API_KEY for paid interpretation and constrained rendering. Re-run the notebook and inspect both the mode and any fallback diagnostic. A deterministic fallback is not a successful model validation.
- **hosted_demo** runs the existing restricted C-104 Supabase smoke test and demo only. Configure FERNCASTLE_HOST with the exact Session pooler hostname, FERNCASTLE_PROJECT_REF with the project reference, and FERNCASTLE_PASSWORD_C104 with the private restricted login password. Use FERNCASTLE_CA only for a trusted CA file path if needed. Port 5432, database postgres and verified TLS are enforced. No admin key or service role is used. See [database setup](database.md). Never rerun the seed on an existing project. The 15-case suite continues to use isolated PostgreSQL in either mode.
## Windows development suite · Python 3.12 only

The separate Windows development harness still uses pgserver 0.1.4, which has no CPython 3.13 release wheel. Do not run this installation in Colab. Use a private Python 3.12 environment with network access for package installation and the first MiniLM download. Tested on Windows with the pgserver wheel. Install the two sets of dependencies in a fresh environment.

```sh
python -m pip install -r requirements-db.txt -r requirements-rag.txt pgserver==0.1.4 nbformat==5.10.4
python -m unittest -v test_ferncastle_db test_ferncastle_rag test_chatbot
python run_local.py
```

Run on a private host that permits local loopback. [run_local.py](run_local.py) uses the isolated test harness. A new disposable PostgreSQL instance gets the original schema and rows plus the restricted roles. Only fixture setup has administrative privileges. Every chatbot read uses the actual per-customer login, the same psycopg queries and real RLS. The runner never connects to hosted Supabase. The test fixture does not need customer passwords. It regenerates tests.md and t12_evidence.json. Preserve previous artifacts separately before a rerun. Use python render_evidence.py after a local run to build the screenshot-ready HTML from JSON. Run python validate_submission.py to validate notebook schemas and Python syntax and scan text files for common secret patterns.

Run the retrieval tests first to populate the verified weight cache. The offline runner blocks non-loopback Python socket connections. For the integration unittest without report writes, use python test_integration.py. The default runner uses deterministic rendering. To exercise live interpretation and constrained generation use `python run_local.py --openai` only in a trusted environment with OPENAI_API_KEY injected privately. This sends questions and minimal verified reply clauses to OpenAI and may incur cost. Do not run with real customer information. Model outages and rejected generations are labeled separately from content grades. A privacy denial never calls the model.

## Linux verification

The [Python 3.13 check](https://github.com/noorawida2-hue/rag-ferncastle/actions/workflows/colab.yml) runs on Ubuntu with the native server tools, both requirements files and nbformat. Run python check_colab.py in the same environment to execute every notebook cell from the input ZIP in a fresh temporary folder. It checks all 15 deterministic answers and both T12 evidence sets. The Linux test does not emulate Google accounts or hosted Supabase.

## Design decisions

- **Retrieval.** [ferncastle_rag.py](ferncastle_rag.py) verifies the original seven-page PDF and builds 28 passages with section, page and digest metadata. Chroma uses 384-dimensional local MiniLM ONNX embeddings, cosine similarity, five neighbors per question or topical probe and up to nine reranked passages by default. No overlap. Definitions split between terms, with full tables retained. [rag.md](rag.md) explains ranking and limitations.
- **Control.** A single application pipeline binds a trusted principal, checks explicit order IDs first, then routes questions. Fixed intent patterns take precedence over the optional model classifier. The model receives no tools, connection or identity selector. Ambiguity prompts clarification. Only public policy evidence enters the vector index. Notes and contact data are excluded by grants and projection. An operator-selected Colab identity is a simulation, not production authentication.
- **Evidence and arithmetic.** [calculations.py](calculations.py) matches section-specific headings, table rows and text spans at query time. It reads the parameters from those passages, with a fail-closed response for unsupported evidence. The policy grammar is English and document specific. The fixed clock lives in ferncastle_rag.py. Dates use calendar offsets and inclusive deadlines. Money uses Decimal with half-up cent rounding per line. Prices come from paid line values and current product data. A shared pickup is counted once, and recorded original delivery charges are outside the refundable subtotal. Installment cash history is unknown.
- **Generation.** The sole model setting is MODEL in [ferncastle_bot.py](ferncastle_bot.py), initially gpt-4o-mini. It uses the OpenAI Chat Completions API over HTTPS with temperature zero. To prevent unsupported amounts or actions the renderer accepts only paragraph and whitespace changes to the verified clauses. This deliberately limits prose flexibility. No full PDF is sent. Original responses and rejected model renderings are distinguished in the test harness. Future free-form responses need stronger semantic validation.
- **Evaluation.** [acceptance.py](acceptance.py) reads the exact messages from test_plan.md in new conversations and grades the delivered text against test-only facts and retrieved citations. The bot does not import the evaluator. Inspect [tests.md](tests.md) and the same-run [T12 evidence](t12_evidence.json). The [offline screenshot view](T12_evidence.html) shows all retrieved passages and line records. The JSON is private course evidence from fictional fixtures. Review it and take screenshots before submission.

## Limits

The controller targets the homework question families. It lacks conversational memory, production authentication, broad paraphrase evaluation, partial cancellation allocation and historical membership or installment ledgers. A policy revision requires a new hash, extraction review and new tests. A local success does not establish that every live model or hosted account works. T12 screenshots document the isolated execution.
