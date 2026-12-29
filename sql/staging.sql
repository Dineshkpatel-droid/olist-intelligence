-- Definitions recovered from your PostgreSQL schema export.
CREATE SCHEMA staging;

CREATE TABLE staging.order_reviews (
    review_id text,
    order_id text,
    review_score bigint,
    review_comment_title text,
    review_comment_message text,
    review_creation_date text,
    review_answer_timestamp text
);



CREATE TABLE staging.customers (
    customer_id text,
    customer_unique_id text,
    customer_zip_code_prefix text,
    customer_city text,
    customer_state text
);



CREATE TABLE staging.geolocation (
    geolocation_zip_code_prefix text,
    geolocation_lat double precision,
    geolocation_lng double precision,
    geolocation_city text,
    geolocation_state text
);



CREATE TABLE staging.order_items (
    order_id text,
    order_item_id bigint,
    product_id text,
    seller_id text,
    shipping_limit_date text,
    price double precision,
    freight_value double precision
);



CREATE TABLE staging.order_payments (
    order_id text,
    payment_sequential bigint,
    payment_type text,
    payment_installments bigint,
    payment_value double precision
);



CREATE TABLE staging.orders (
    order_id text,
    customer_id text,
    order_status text,
    order_purchase_timestamp text,
    order_approved_at text,
    order_delivered_carrier_date text,
    order_delivered_customer_date text,
    order_estimated_delivery_date text,
    missing_approval_flag boolean,
    missing_carrier_flag boolean,
    missing_delivery_flag boolean,
    missing_timestamp_flag boolean,
    approval_before_purchase_flag boolean,
    carrier_before_purchase_flag boolean,
    carrier_before_approval_flag boolean,
    delivery_before_carrier_flag boolean,
    delivery_before_purchase_flag boolean
);



CREATE TABLE staging.product_category_name_translation (
    product_category_name text,
    product_category_name_english text
);



CREATE TABLE staging.products (
    product_id text,
    product_category_name text,
    product_name_length double precision,
    product_description_length double precision,
    product_photos_qty double precision,
    product_weight_g double precision,
    product_length_cm double precision,
    product_height_cm double precision,
    product_width_cm double precision
);



CREATE TABLE staging.sellers (
    seller_id text,
    seller_zip_code_prefix text,
    seller_city text,
    seller_state text
);


