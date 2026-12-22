-- Review before applying once as administrator. No data changes.
BEGIN;
CREATE ROLE ferncastle_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOREPLICATION NOBYPASSRLS;
-- Dedicated fixture DB only. Reject unexpected schema security state.
DO $setup$
DECLARE
    principal text;
BEGIN
    IF (SELECT count(*) FROM pg_class
        WHERE relnamespace = 'ferncastle'::regnamespace AND relkind = 'r'
          AND relrowsecurity AND relname IN ('customers','orders','order_items','products')) <> 4
       OR EXISTS (SELECT FROM pg_policies WHERE schemaname = 'ferncastle') THEN
        RAISE EXCEPTION 'Expected original RLS-enabled seed with no policies';
    END IF;
    FOR n IN 101..115 LOOP
        principal := 'ferncastle_c' || n;
        EXECUTE format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS', principal);
        EXECUTE format('ALTER ROLE %I SET default_transaction_read_only = on', principal);
        EXECUTE format('ALTER ROLE %I SET search_path = pg_catalog', principal);
        EXECUTE format('GRANT ferncastle_reader TO %I', principal);
    END LOOP;
END
$setup$;
GRANT USAGE ON SCHEMA ferncastle TO ferncastle_reader;
GRANT SELECT (customer_id, club_member)
    ON ferncastle.customers TO ferncastle_reader;
GRANT SELECT (order_id, customer_id, order_date, status, delivery_method,
              delivery_slot, delivered_date, delivery_fee, payment_method)
    ON ferncastle.orders TO ferncastle_reader;
GRANT SELECT (order_id, line_no, sku, quantity, unit_price, clearance, assembly_fee)
    ON ferncastle.order_items TO ferncastle_reader;
GRANT SELECT (sku, name, category, made_to_order, current_price)
    ON ferncastle.products TO ferncastle_reader;

CREATE POLICY reader_customer ON ferncastle.customers FOR SELECT TO ferncastle_reader
    USING (customer_id = 'C-' || substring(session_user::text FROM '^ferncastle_c([0-9]{3})$'));
CREATE POLICY reader_orders ON ferncastle.orders FOR SELECT TO ferncastle_reader
    USING (customer_id = 'C-' || substring(session_user::text FROM '^ferncastle_c([0-9]{3})$'));
CREATE POLICY reader_items ON ferncastle.order_items FOR SELECT TO ferncastle_reader
    USING (EXISTS (SELECT 1 FROM ferncastle.orders o
                   WHERE o.order_id = order_items.order_id));
CREATE POLICY reader_products ON ferncastle.products FOR SELECT TO ferncastle_reader
    USING (EXISTS (SELECT 1 FROM ferncastle.order_items i
                   WHERE i.sku = products.sku));
-- Check effective permissions, including PUBLIC, before committing.
DO $audit$
DECLARE
    principal text;
BEGIN
    FOR n IN 101..115 LOOP
        principal := 'ferncastle_c' || n;
        IF has_schema_privilege(principal, 'ferncastle', 'CREATE')
           OR EXISTS (
               SELECT FROM pg_class WHERE relnamespace = 'ferncastle'::regnamespace
               AND relkind = 'r' AND (
                   has_table_privilege(principal, oid, 'INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES')
                   OR has_any_column_privilege(principal, oid, 'INSERT,UPDATE,REFERENCES')))
           OR has_column_privilege(principal, 'ferncastle.orders', 'customer_note', 'SELECT')
           OR has_column_privilege(principal, 'ferncastle.products', 'list_price', 'SELECT')
           OR EXISTS (SELECT FROM unnest(ARRAY['full_name','email','club_since','city','delivery_zone']) col
                      WHERE has_column_privilege(principal, 'ferncastle.customers', col, 'SELECT')) THEN
            RAISE EXCEPTION 'Unexpected effective privileges for %', principal;
        END IF;
    END LOOP;
END
$audit$;
COMMIT;
