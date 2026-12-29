-- Raw tables: one per CSV file, with types, keys and the rules the data must obey.
DROP SCHEMA IF EXISTS mart CASCADE;
DROP SCHEMA IF EXISTS raw CASCADE;
CREATE SCHEMA raw;

CREATE TABLE raw.customers (
    customer_id        text PRIMARY KEY,      -- a new id for every order
    customer_unique_id text NOT NULL,         -- the actual person
    zip_prefix         text NOT NULL,
    city               text NOT NULL,
    state              char(2) NOT NULL
);

CREATE TABLE raw.sellers (
    seller_id  text PRIMARY KEY,
    zip_prefix text NOT NULL,
    city       text NOT NULL,
    state      char(2) NOT NULL
);

CREATE TABLE raw.products (
    product_id         text PRIMARY KEY,
    category_pt        text,
    name_length        int,
    description_length int,
    photos_qty         int,
    weight_g           int,
    length_cm          int,
    height_cm          int,
    width_cm           int
);

CREATE TABLE raw.category_translation (
    category_pt text PRIMARY KEY,
    category_en text NOT NULL
);

CREATE TABLE raw.orders (
    order_id              text PRIMARY KEY,
    customer_id           text NOT NULL UNIQUE REFERENCES raw.customers,
    status                text NOT NULL,
    purchased_at          timestamp NOT NULL,
    approved_at           timestamp,
    handed_to_carrier_at  timestamp,
    delivered_at          timestamp,
    promised_at           timestamp NOT NULL
);

CREATE TABLE raw.order_items (
    order_id          text NOT NULL REFERENCES raw.orders,
    item_no           int  NOT NULL,
    product_id        text NOT NULL REFERENCES raw.products,
    seller_id         text NOT NULL REFERENCES raw.sellers,
    shipping_limit_at timestamp NOT NULL,
    price             numeric(10,2) NOT NULL CHECK (price >= 0),
    freight           numeric(10,2) NOT NULL CHECK (freight >= 0),
    PRIMARY KEY (order_id, item_no)
);

CREATE TABLE raw.order_payments (
    order_id     text NOT NULL REFERENCES raw.orders,
    payment_no   int  NOT NULL,
    payment_type text NOT NULL,
    installments int  NOT NULL,
    amount       numeric(10,2) NOT NULL CHECK (amount >= 0),
    PRIMARY KEY (order_id, payment_no)
);

-- review_id is not unique in the source: one review can cover several orders.
CREATE TABLE raw.order_reviews (
    review_id   text NOT NULL,
    order_id    text NOT NULL REFERENCES raw.orders,
    score       int  NOT NULL CHECK (score BETWEEN 1 AND 5),
    title       text,
    message     text,
    created_at  timestamp NOT NULL,
    answered_at timestamp NOT NULL,
    PRIMARY KEY (review_id, order_id)
);

CREATE TABLE raw.geolocation (
    zip_prefix text NOT NULL,
    lat        double precision NOT NULL,
    lng        double precision NOT NULL,
    city       text,
    state      char(2)
);
