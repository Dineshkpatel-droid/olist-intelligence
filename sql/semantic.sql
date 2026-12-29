-- Definitions recovered from your PostgreSQL schema export.
CREATE SCHEMA semantic;

CREATE VIEW semantic.orders AS
 SELECT f.order_id,
    f.customer_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    f.date_id,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    f.order_status,
    f.purchase_timestamp,
    f.delivery_date,
    f.estimated_delivery_date,
    f.delivery_days,
    f.is_on_time,
    f.missing_timestamp_flag,
        CASE
            WHEN (f.order_status = 'delivered'::text) THEN 1
            ELSE 0
        END AS is_delivered,
        CASE
            WHEN (f.order_status = 'canceled'::text) THEN 1
            ELSE 0
        END AS is_cancelled
   FROM ((warehouse.fact_orders f
     JOIN warehouse.dim_customer c ON ((f.customer_id = c.customer_id)))
     JOIN warehouse.dim_date d ON ((f.date_id = d.date_id)));



CREATE VIEW semantic.reviews AS
 SELECT r.review_id,
    r.order_id,
    r.review_score,
    r.review_comment_title,
    r.review_comment_message,
    f.date_id,
    f.order_status,
    f.delivery_days,
    f.is_on_time,
    c.customer_unique_id,
    c.customer_state
   FROM ((staging.order_reviews r
     JOIN warehouse.fact_orders f ON ((r.order_id = f.order_id)))
     JOIN warehouse.dim_customer c ON ((f.customer_id = c.customer_id)))
  WHERE ((r.review_score >= 1) AND (r.review_score <= 5));



CREATE VIEW semantic.sales AS
 SELECT f.order_id,
    f.order_item_id,
    f.date_id,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    f.product_id,
    p.product_category_english AS product_category,
    f.customer_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    f.seller_id,
    s.seller_city,
    s.seller_state,
    f.price AS sales_amount,
    f.freight_value AS freight_amount,
    f.total_item_value
   FROM ((((warehouse.fact_order_items f
     JOIN warehouse.dim_product p ON ((f.product_id = p.product_id)))
     JOIN warehouse.dim_customer c ON ((f.customer_id = c.customer_id)))
     JOIN warehouse.dim_seller s ON ((f.seller_id = s.seller_id)))
     JOIN warehouse.dim_date d ON ((f.date_id = d.date_id)))
  WHERE (f.order_status = 'delivered'::text);



CREATE VIEW semantic.business_kpis AS
 WITH sales_metrics AS (
         SELECT sum(sales.sales_amount) AS total_sales,
            sum(sales.freight_amount) AS total_freight,
            count(*) AS total_items_sold
           FROM semantic.sales
        ), order_metrics AS (
         SELECT count(*) AS total_orders,
            sum(orders.is_delivered) AS delivered_orders,
            sum(orders.is_cancelled) AS cancelled_orders,
            count(DISTINCT orders.customer_unique_id) AS total_customers,
            round(avg(orders.delivery_days), 2) AS avg_delivery_days,
            round(((100.0 * (sum(orders.is_cancelled))::numeric) / (NULLIF(count(*), 0))::numeric), 2) AS cancellation_rate,
            round(((100.0 * (count(*) FILTER (WHERE (orders.is_on_time = true)))::numeric) / (NULLIF(count(orders.is_on_time), 0))::numeric), 2) AS on_time_delivery_rate
           FROM semantic.orders
        ), review_metrics AS (
         SELECT round(avg(reviews.review_score), 2) AS avg_review_score
           FROM semantic.reviews
        )
 SELECT s.total_sales,
    s.total_freight,
    s.total_items_sold,
    o.total_orders,
    o.delivered_orders,
    o.cancelled_orders,
    o.total_customers,
    o.avg_delivery_days,
    o.cancellation_rate,
    o.on_time_delivery_rate,
    r.avg_review_score,
    round((s.total_sales / (NULLIF(o.delivered_orders, 0))::numeric), 2) AS average_order_value
   FROM ((sales_metrics s
     CROSS JOIN order_metrics o)
     CROSS JOIN review_metrics r);



CREATE VIEW semantic.payments AS
 SELECT f.order_id,
    f.payment_sequential,
    f.date_id,
    d.year,
    d.month,
    d.month_name,
    c.customer_unique_id,
    c.customer_state,
    f.order_status,
    f.payment_type,
    f.payment_installments,
    f.payment_value
   FROM ((warehouse.fact_payments f
     JOIN warehouse.dim_customer c ON ((f.customer_id = c.customer_id)))
     JOIN warehouse.dim_date d ON ((f.date_id = d.date_id)));


