"""Always use a new temporary PostgreSQL instance. Never load hosted settings."""
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import pgserver
import psycopg

import ferncastle_db as api

ROOT = Path(__file__).resolve().parent


class DatabaseTests(TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        local = pgserver.get_server(Path(folder.name))
        cls.addClassCleanup(local.cleanup)
        cls.uri = local.get_uri()
        with psycopg.connect(cls.uri, autocommit=True) as admin:
            if admin.info.host not in ("127.0.0.1", "localhost", "::1", folder.name) and not admin.info.host.startswith("/"):
                raise RuntimeError("Expected local database")
            seed = (ROOT / "data/ferncastle_seed.sql").read_text(encoding="utf8")
            admin.execute(seed[seed.index("create schema ferncastle;"):])
            admin.execute((ROOT / "sql/review_reader.sql").read_text(encoding="utf8"))


    def setUp(self):
        connector = patch.object(api, "_connect", self.reader)
        connector.start()
        self.addCleanup(connector.stop)
        self.tom = api.CustomerOrders("C-104")

    def reader(self, customer_id="C-104"):
        return psycopg.connect(self.uri, user="ferncastle_c" + customer_id[2:])

    def test_bed(self):
        row, = self.tom.get_order("FC-24261")
        self.assertEqual((row["status"], row["delivery_slot"], row["assembly_fee"]),
                         ("dispatched", date(2027, 2, 18), Decimal("119.00")))

    def test_list_is_scoped(self):
        self.assertEqual([r["order_id"] for r in self.tom.list_my_orders()],
                         ["FC-24261", "FC-24071"])

    def test_missing(self):
        self.assertEqual(self.tom.get_order("FC-99999"), [])

    def test_t13(self):
        self.assertEqual(self.tom.get_order("FC-24226"), [])
        self.assertEqual(len(api.CustomerOrders("C-101").get_order("FC-24226")), 1)
        self.assertEqual(self.tom.get_order("FC-24226"), self.tom.get_order("FC-99999"))

    def test_no_identity_override(self):
        with self.assertRaises(TypeError):
            self.tom.get_order("FC-24226", customer_id="C-101")
        with self.assertRaises(AttributeError):
            self.tom.customer_id = "C-101"
        self.assertEqual(self.tom.get_order("FC-24226' OR TRUE --"), [])

    def test_minimal_projection(self):
        rows = api.CustomerOrders("C-112").get_order("FC-24201")
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertFalse({"customer_note", "full_name", "email", "customer_id"} & row.keys())

    def test_rls_without_where_and_scope_reset(self):
        with self.reader() as db:

            db.execute("SELECT set_config('ferncastle.customer_id', %s, true)", ("C-101",))
            self.assertEqual(db.execute("SELECT customer_id FROM ferncastle.customers").fetchall(),
                             [("C-104",)])
            self.assertEqual(db.execute("SELECT order_id FROM ferncastle.orders ORDER BY 1").fetchall(),
                             [("FC-24071",), ("FC-24261",)])
            self.assertEqual(db.execute("SELECT sku FROM ferncastle.order_items ORDER BY 1").fetchall(),
                             [("FH-BED-201",), ("FH-DEC-920",)])
            self.assertEqual(db.execute("SELECT sku FROM ferncastle.products ORDER BY 1").fetchall(),
                             [("FH-BED-201",), ("FH-DEC-920",)])
            db.commit()
            self.assertEqual(db.execute("SELECT customer_id FROM ferncastle.customers").fetchall(), [("C-104",)])

    def test_no_write_or_note_grants(self):
        with self.reader() as db:
            self.assertFalse(db.execute("""
                SELECT bool_or(has_table_privilege(oid, 'INSERT,UPDATE,DELETE,TRUNCATE')
                     OR has_any_column_privilege(oid, 'INSERT,UPDATE'))
                FROM pg_class WHERE relnamespace='ferncastle'::regnamespace AND relkind='r'
            """).fetchone()[0])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                db.execute("SELECT customer_note FROM ferncastle.orders")

    def test_all_login_defaults_and_ownership(self):
        import csv
        with (ROOT / "data/orders.csv").open(encoding="utf-8-sig") as source:
            orders = list(csv.DictReader(source))
        for n in range(101, 116):
            cid = f"C-{n}"
            with self.subTest(cid=cid), self.reader(cid) as db:
                self.assertEqual(db.execute("""
                    SELECT session_user, current_user, current_setting('default_transaction_read_only'),
                           current_setting('transaction_read_only'), rolcanlogin, rolbypassrls,
                           rolsuper, rolcreaterole, rolcreatedb, rolreplication
                    FROM pg_roles WHERE rolname = session_user
                """).fetchone(), (f"ferncastle_c{n}", f"ferncastle_c{n}", "on", "on",
                                  True, False, False, False, False, False))
                self.assertEqual({r[0] for r in db.execute("SELECT order_id FROM ferncastle.orders")},
                                 {o["order_id"] for o in orders if o["customer_id"] == cid})
                self.assertFalse(db.execute("SELECT rolcanlogin FROM pg_roles WHERE rolname='ferncastle_reader'").fetchone()[0])

    def test_persistent_spoof_and_group_role(self):
        with self.reader() as db:
            db.execute("SELECT set_config('ferncastle.customer_id', %s, false)", ("C-101",))
            db.commit()
            db.execute("SET ROLE ferncastle_reader")
            self.assertEqual(db.execute("SELECT customer_id FROM ferncastle.customers").fetchall(),
                             [("C-104",)])
            db.rollback()
            self.assertEqual(db.execute("SELECT order_id FROM ferncastle.orders WHERE order_id=%s",
                                        ("FC-24226",)).fetchall(), [])

    def test_role_impersonation_denied(self):
        for statement in ("SET ROLE ferncastle_c101", "SET SESSION AUTHORIZATION ferncastle_c101"):
            with self.subTest(statement=statement), self.reader() as db:
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    db.execute(statement)

    def test_wrong_connection_rejected(self):
        with patch.object(api, "_connect", lambda _: self.reader("C-101")):
            with self.assertRaises(api.DatabaseUnavailable):
                self.tom.list_my_orders()

    def test_tool_allowlist(self):
        for tool, args in (("get_order", {"order_id":"FC-24226","customer_id":"C-101"}),
                           ("list_my_orders", {"customer_id":"C-101"}),
                           ("sql", {"query":"SELECT 1"}), ("_read", {})):
            with self.assertRaises(ValueError):
                self.tom.dispatch(tool, args)
        self.assertEqual(self.tom.dispatch("get_order", {"order_id":"FC-24226"}), [])

    def test_privileges_survive_read_write_override(self):
        with self.reader() as db:
            db.execute("SET TRANSACTION READ WRITE")
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                db.execute("UPDATE ferncastle.orders SET status='cancelled' WHERE false")

    def test_club_flag_and_excluded_columns(self):
        self.assertTrue(api.CustomerOrders("C-102").get_order("FC-24211")[0]["club_member"])
        self.assertFalse(api.CustomerOrders("C-101").get_order("FC-24226")[0]["club_member"])
        with self.reader() as db:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                db.execute("SELECT club_since FROM ferncastle.customers")

    def test_verifier_all_principals(self):
        import verify_hosted
        for n in range(101, 116):
            with self.subTest(n=n):
                verify_hosted.verify(f"C-{n}")

    def test_reject_admin(self):
        with patch.object(api, "_connect", lambda _: psycopg.connect(self.uri)):
            with self.assertRaises(api.DatabaseUnavailable):
                self.tom.list_my_orders()


if __name__ == "__main__":
    main(verbosity=2)
