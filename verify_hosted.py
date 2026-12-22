"""Read-only operator check. Outputs no database rows or connection diagnostics."""
import argparse
import csv
import sys
import warnings
from getpass import getpass, GetPassWarning
from pathlib import Path

import ferncastle_db as api


def verify(customer_id):
    service = api.CustomerOrders(customer_id)
    with (Path(__file__).parent / "data/orders.csv").open(encoding="utf-8-sig") as f:
        expected = sorted(row["order_id"] for row in csv.DictReader(f)
                          if row["customer_id"] == customer_id)
    if not expected:
        raise RuntimeError("Unknown fixture principal")
    with api._connect(customer_id) as db:
        db.read_only = True
        with db.cursor(row_factory=api.dict_row) as cur:
            api._check_session(cur, customer_id)
            cur.execute("""
                SELECT NOT has_schema_privilege('ferncastle', 'CREATE')
                    AND NOT EXISTS (
                        SELECT FROM pg_class
                        WHERE relnamespace = 'ferncastle'::regnamespace AND relkind = 'r'
                          AND (has_table_privilege(oid, 'INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES')
                               OR has_any_column_privilege(oid, 'INSERT,UPDATE,REFERENCES')))
                    AND NOT has_column_privilege('ferncastle.orders', 'customer_note', 'SELECT')
                    AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication)
                    AND NOT EXISTS (
                        SELECT FROM pg_roles r WHERE r.rolname <> session_user
                          AND r.rolname <> 'ferncastle_reader'
                          AND pg_has_role(r.oid, 'MEMBER')) AS safe
                FROM pg_roles WHERE rolname = session_user
            """)
            if not cur.fetchone()["safe"]:
                raise RuntimeError("Unexpected grants")
            # No application WHERE filter: check RLS itself, returning only a boolean.
            cur.execute("""
                SELECT (SELECT array_agg(order_id ORDER BY order_id) FROM ferncastle.orders)
                         = %s::text[]
                   AND (SELECT array_agg(customer_id) FROM ferncastle.customers) = ARRAY[%s::text]
                   AND NOT EXISTS (SELECT FROM ferncastle.order_items
                                   WHERE NOT (order_id = ANY(%s::text[]))) AS scoped
            """, (expected, customer_id, expected))
            if not cur.fetchone()["scoped"]:
                raise RuntimeError("Scope mismatch")
    if customer_id == "C-104":
        rows = service.dispatch("list_my_orders", {})
        if sorted({row["order_id"] for row in rows}) != expected:
            raise RuntimeError("Order listing failed")
        if len(service.get_order("FC-24261")) != 1:
            raise RuntimeError("Owned lookup failed")
        if service.get_order("FC-24226") != [] or service.get_order("FC-99999") != []:
            raise RuntimeError("T13 failed")
    if customer_id == "C-101" and len(service.get_order("FC-24226")) != 1:
        raise RuntimeError("Owner control failed")


def interactive_c104():
    """Use only a private local terminal. Never fall back to echoed input."""
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        print("C-104 STOP: use an interactive terminal.")
        return 2
    print("Ferncastle C-104 verification only. All entries hidden. Ctrl+C cancels.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        settings = {
            "FERNCASTLE_HOST": getpass("Session pooler host only: ").strip(),
            "FERNCASTLE_PROJECT_REF": getpass("Project reference only: ").strip(),
            "FERNCASTLE_CA": getpass("Trusted CA file path (Enter for system trust): ").strip().strip('"'),
        }
        if not api.re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", settings["FERNCASTLE_HOST"]):
            print("C-104 STOP: invalid pooler host.")
            return 2
        settings["FERNCASTLE_PASSWORD_C104"] = getpass("Restricted C-104 password: ")
    token = api._interactive_settings.set(settings)
    try:
        verify("C-104")
    finally:
        api._interactive_settings.reset(token)
        settings.clear()
    print("C-104 PASS")
    return 0


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--all", action="store_true", help="Check all 15 fixture logins")
    mode.add_argument("--interactive", action="store_true", help="Private C-104 prompts")
    args = parser.parse_args()
    if args.interactive:
        try:
            return interactive_c104()
        except (KeyboardInterrupt, EOFError, GetPassWarning):
            print("C-104 cancelled or no secure terminal.")
            return 2
        except Exception:
            print("C-104 STOP: check endpoint, TLS, login and permissions privately.")
            return 1
    for n in range(101, 116) if args.all else [104]:
        try:
            verify(f"C-{n}")
        except api.DatabaseUnavailable as exc:
            print(f"C-{n} STOP: {exc}")
            return 1
        except Exception:
            print(f"C-{n} STOP: check connection, TLS, role grants and fixture isolation privately.")
            return 1
        print(f"C-{n} PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
