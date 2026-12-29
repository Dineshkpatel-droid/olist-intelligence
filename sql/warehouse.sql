-- Definitions recovered from your PostgreSQL schema export.
CREATE SCHEMA warehouse;

CREATE TABLE warehouse.dim_customer (
    customer_id text NOT NULL,
    customer_unique_id text,
    customer_zip_code_prefix text,
    customer_city text,
    customer_state text
);



CREATE TABLE warehouse.dim_date (
    date_id date NOT NULL,
    year integer,
    quarter integer,
    month integer,
    month_name text,
    day integer,
    day_name text,
    day_of_week integer,
    is_weekend boolean
);



CREATE TABLE warehouse.fact_orders (
    order_id text NOT NULL,
    customer_id text,
    order_status text,
    purchase_timestamp timestamp without time zone,
    date_id date,
    approved_at timestamp without time zone,
    carrier_date timestamp without time zone,
    delivery_date timestamp without time zone,
    estimated_delivery_date timestamp without time zone,
    delivery_days integer,
    is_on_time boolean,
    missing_timestamp_flag boolean
);



CREATE TABLE warehouse.dim_product (
    product_id text NOT NULL,
    product_category_name text,
    product_category_english text,
    product_name_length double precision,
    product_description_length double precision,
    product_photos_qty double precision,
    product_weight_g double precision,
    product_length_cm double precision,
    product_height_cm double precision,
    product_width_cm double precision
);



CREATE TABLE warehouse.dim_seller (
    seller_id text NOT NULL,
    seller_zip_code_prefix text,
    seller_city text,
    seller_state text
);



CREATE TABLE warehouse.fact_order_items (
    order_id text NOT NULL,
    order_item_id bigint NOT NULL,
    product_id text,
    seller_id text,
    customer_id text,
    date_id date,
    order_status text,
    shipping_limit_date timestamp without time zone,
    price numeric(12,2),
    freight_value numeric(12,2),
    total_item_value numeric
);



CREATE TABLE warehouse.fact_payments (
    order_id text NOT NULL,
    payment_sequential bigint NOT NULL,
    customer_id text,
    date_id date,
    order_status text,
    payment_type text,
    payment_installments bigint,
    payment_value numeric(12,2)
);



ALTER TABLE ONLY warehouse.dim_customer
    ADD CONSTRAINT dim_customer_pkey PRIMARY KEY (customer_id);



ALTER TABLE ONLY warehouse.dim_date
    ADD CONSTRAINT dim_date_pkey PRIMARY KEY (date_id);



ALTER TABLE ONLY warehouse.dim_product
    ADD CONSTRAINT dim_product_pkey PRIMARY KEY (product_id);



ALTER TABLE ONLY warehouse.dim_seller
    ADD CONSTRAINT dim_seller_pkey PRIMARY KEY (seller_id);



ALTER TABLE ONLY warehouse.fact_order_items
    ADD CONSTRAINT fact_order_items_pkey PRIMARY KEY (order_id, order_item_id);



ALTER TABLE ONLY warehouse.fact_orders
    ADD CONSTRAINT fact_orders_pkey PRIMARY KEY (order_id);



ALTER TABLE ONLY warehouse.fact_payments
    ADD CONSTRAINT fact_payments_pkey PRIMARY KEY (order_id, payment_sequential);



ALTER TABLE ONLY warehouse.fact_order_items
    ADD CONSTRAINT fact_order_items_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES warehouse.dim_customer(customer_id);



ALTER TABLE ONLY warehouse.fact_order_items
    ADD CONSTRAINT fact_order_items_date_id_fkey FOREIGN KEY (date_id) REFERENCES warehouse.dim_date(date_id);



ALTER TABLE ONLY warehouse.fact_order_items
    ADD CONSTRAINT fact_order_items_order_id_fkey FOREIGN KEY (order_id) REFERENCES warehouse.fact_orders(order_id);



ALTER TABLE ONLY warehouse.fact_order_items
    ADD CONSTRAINT fact_order_items_product_id_fkey FOREIGN KEY (product_id) REFERENCES warehouse.dim_product(product_id);



ALTER TABLE ONLY warehouse.fact_order_items
    ADD CONSTRAINT fact_order_items_seller_id_fkey FOREIGN KEY (seller_id) REFERENCES warehouse.dim_seller(seller_id);



ALTER TABLE ONLY warehouse.fact_orders
    ADD CONSTRAINT fact_orders_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES warehouse.dim_customer(customer_id);



ALTER TABLE ONLY warehouse.fact_orders
    ADD CONSTRAINT fact_orders_date_id_fkey FOREIGN KEY (date_id) REFERENCES warehouse.dim_date(date_id);



ALTER TABLE ONLY warehouse.fact_payments
    ADD CONSTRAINT fact_payments_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES warehouse.dim_customer(customer_id);



ALTER TABLE ONLY warehouse.fact_payments
    ADD CONSTRAINT fact_payments_date_id_fkey FOREIGN KEY (date_id) REFERENCES warehouse.dim_date(date_id);



ALTER TABLE ONLY warehouse.fact_payments
    ADD CONSTRAINT fact_payments_order_id_fkey FOREIGN KEY (order_id) REFERENCES warehouse.fact_orders(order_id);



-- Reconstructed population logic. Reference comparison verifies these assumptions.
INSERT INTO warehouse.dim_customer
SELECT customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state
FROM staging.customers;

INSERT INTO warehouse.dim_seller
SELECT seller_id, seller_zip_code_prefix, seller_city, seller_state FROM staging.sellers;

INSERT INTO warehouse.dim_product
SELECT p.product_id, p.product_category_name,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown'),
       p.product_name_length, p.product_description_length, p.product_photos_qty,
       p.product_weight_g, p.product_length_cm, p.product_height_cm, p.product_width_cm
FROM staging.products p LEFT JOIN staging.product_category_name_translation t
ON p.product_category_name = t.product_category_name;

INSERT INTO warehouse.dim_date
SELECT d::date, EXTRACT(YEAR FROM d)::integer, EXTRACT(QUARTER FROM d)::integer,
       EXTRACT(MONTH FROM d)::integer, TO_CHAR(d, 'FMMonth'), EXTRACT(DAY FROM d)::integer,
       TO_CHAR(d, 'FMDay'), EXTRACT(ISODOW FROM d)::integer, EXTRACT(ISODOW FROM d) IN (6,7)
FROM generate_series(
    (SELECT MIN(order_purchase_timestamp::date) FROM staging.orders)::timestamp,
    (SELECT MAX(order_purchase_timestamp::date) FROM staging.orders)::timestamp,
    INTERVAL '1 day'
) d;

INSERT INTO warehouse.fact_orders
SELECT order_id, customer_id, order_status,
       order_purchase_timestamp::timestamp, order_purchase_timestamp::date,
       order_approved_at::timestamp, order_delivered_carrier_date::timestamp,
       order_delivered_customer_date::timestamp, order_estimated_delivery_date::timestamp,
       CASE WHEN order_status = 'delivered'
             AND order_delivered_customer_date::timestamp >= order_purchase_timestamp::timestamp
            THEN order_delivered_customer_date::date - order_purchase_timestamp::date END,
       CASE WHEN order_status = 'delivered'
             AND order_delivered_customer_date::timestamp >= order_purchase_timestamp::timestamp
             AND order_estimated_delivery_date IS NOT NULL
            THEN order_delivered_customer_date::date <= order_estimated_delivery_date::date END,
       missing_timestamp_flag
FROM staging.orders;

INSERT INTO warehouse.fact_order_items
SELECT i.order_id, i.order_item_id, i.product_id, i.seller_id, o.customer_id,
       o.date_id, o.order_status, i.shipping_limit_date::timestamp,
       i.price::numeric(12,2), i.freight_value::numeric(12,2),
       i.price::numeric(12,2) + i.freight_value::numeric(12,2)
FROM staging.order_items i JOIN warehouse.fact_orders o USING (order_id);

INSERT INTO warehouse.fact_payments
SELECT p.order_id,p.payment_sequential,o.customer_id,o.date_id,o.order_status,
       p.payment_type,p.payment_installments,p.payment_value::numeric(12,2)
FROM staging.order_payments p JOIN warehouse.fact_orders o USING (order_id);
