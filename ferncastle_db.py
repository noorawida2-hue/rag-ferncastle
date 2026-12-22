"""Trusted application binds the principal. Export only the two bound reads to tools."""
import os
import re
from contextvars import ContextVar
from dataclasses import dataclass

import psycopg
from psycopg.rows import dict_row


class DatabaseUnavailable(RuntimeError):
    """Safe to show without libpq diagnostics."""


_interactive_settings = ContextVar("interactive_settings", default=None)


def _setting(name):
    private = _interactive_settings.get()
    if private is not None:
        return private.get(name)
    if value := os.environ.get(name):
        return value
    try:
        from google.colab import userdata
        return userdata.get(name)
    except Exception:
        return None


def _connect(customer_id):
    host = _setting("FERNCASTLE_HOST")
    ref = _setting("FERNCASTLE_PROJECT_REF")
    password = _setting("FERNCASTLE_PASSWORD_C" + customer_id[2:])
    if not host or not password or not ref or not re.fullmatch(r"[a-z0-9]+", ref):
        raise DatabaseUnavailable("Missing Ferncastle connection settings.")
    user = "ferncastle_c" + customer_id[2:]
    if re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", host):
        user += "." + ref
    elif host != f"db.{ref}.supabase.co":
        raise DatabaseUnavailable("Unexpected database endpoint.")
    return psycopg.connect(
        host=host, port=5432, dbname="postgres", user=user, password=password,
        sslmode="verify-full", sslrootcert=_setting("FERNCASTLE_CA") or "system",
        gssencmode="disable",
        connect_timeout=10, prepare_threshold=None,
    )

def _check_session(cur, customer_id):
    cur.execute("SET LOCAL search_path = pg_catalog")
    cur.execute("SET LOCAL statement_timeout = '5s'")
    cur.execute("""
        SELECT session_user::text = %s
           AND session_user = current_user
           AND current_setting('default_transaction_read_only') = 'on'
           AND current_setting('transaction_read_only') = 'on'
           AND bool_and(row_security_active(t)) AS safe
        FROM unnest(ARRAY['ferncastle.customers'::regclass,
                          'ferncastle.orders'::regclass,
                          'ferncastle.order_items'::regclass,
                          'ferncastle.products'::regclass]) AS tables(t)
    """, ("ferncastle_c" + customer_id[2:],))
    if not cur.fetchone()["safe"]:
        raise DatabaseUnavailable("Unsafe database role or RLS configuration.")


_READ = """
SELECT o.customer_id, c.club_member, o.order_id, o.order_date,
       o.status, o.delivery_method, o.delivery_slot, o.delivered_date,
       o.delivery_fee, o.payment_method, i.line_no, i.sku, i.quantity,
       i.unit_price, i.clearance, i.assembly_fee, p.name, p.category,
       p.made_to_order, p.current_price
FROM ferncastle.orders o
JOIN ferncastle.customers c ON c.customer_id = o.customer_id
JOIN ferncastle.order_items i ON i.order_id = o.order_id
JOIN ferncastle.products p ON p.sku = i.sku
WHERE o.customer_id = %s AND (%s::text IS NULL OR o.order_id = %s)
ORDER BY o.order_date DESC, o.order_id DESC, i.line_no
"""


@dataclass(frozen=True, slots=True)
class CustomerOrders:
    """Instantiate only from a trusted session, never from model arguments."""
    customer_id: str

    def __post_init__(self):
        if not isinstance(self.customer_id, str) or not re.fullmatch(
            r"C-[0-9]{3}", self.customer_id
        ):
            raise ValueError("Invalid application identity.")

    def list_my_orders(self):
        return self._read(None)

    def get_order(self, order_id: str):
        if not isinstance(order_id, str) or not re.fullmatch(r"FC-[0-9]{5}", order_id):
            return []
        return self._read(order_id)

    def dispatch(self, tool: str, arguments: dict):
        """Only this fixed JSON interface may receive untrusted tool calls."""
        if type(arguments) is dict:
            if tool == "list_my_orders" and not arguments:
                return self.list_my_orders()
            if tool == "get_order" and arguments.keys() == {"order_id"}:
                return self.get_order(arguments["order_id"])
        raise ValueError("Invalid order tool request.")

    def _read(self, order_id):
        try:
            with _connect(self.customer_id) as db:
                db.read_only = True
                with db.cursor(row_factory=dict_row) as cur:
                    _check_session(cur, self.customer_id)
                    cur.execute(_READ, (self.customer_id, order_id, order_id))
                    rows = cur.fetchall()
                    for row in rows:
                        if row.pop("customer_id") != self.customer_id or (
                            order_id is not None and row["order_id"] != order_id
                        ):
                            raise DatabaseUnavailable("Database scope check failed.")
                    return rows
        except (psycopg.Error, ValueError, OSError):
            raise DatabaseUnavailable("Order service unavailable.") from None
