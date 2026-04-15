-- DDL for the 311 data warehouse star schema
-- CIS4400 HW1

-- date dimension (used for created, closed, and due dates)
CREATE TABLE dim_date (
    date_key      INT PRIMARY KEY,   -- YYYYMMDD format
    full_date     DATE NOT NULL,
    year          INT NOT NULL,
    quarter       INT NOT NULL,
    month         INT NOT NULL,
    month_name    VARCHAR(20) NOT NULL,
    week_of_year  INT NOT NULL,
    day_of_month  INT NOT NULL,
    day_of_week   INT NOT NULL,
    day_name      VARCHAR(20) NOT NULL,
    is_weekend    BOOLEAN NOT NULL
);

CREATE TABLE dim_agency (
    agency_key  INT PRIMARY KEY,
    agency_code VARCHAR(10) NOT NULL,
    agency_name VARCHAR(100) NOT NULL
);

-- complaint type has 3 levels of detail
CREATE TABLE dim_complaint (
    complaint_key  INT PRIMARY KEY,
    complaint_type VARCHAR(100) NOT NULL,
    descriptor     VARCHAR(200),
    descriptor_2   VARCHAR(200)
);

CREATE TABLE dim_location (
    location_key     INT PRIMARY KEY,
    incident_zip     VARCHAR(10),
    incident_address VARCHAR(200),
    street_name      VARCHAR(200),
    city             VARCHAR(50),
    borough          VARCHAR(20),
    community_board  VARCHAR(50),
    latitude         DECIMAL(10, 8),
    longitude        DECIMAL(11, 8)
);

CREATE TABLE dim_channel (
    channel_key  INT PRIMARY KEY,
    channel_type VARCHAR(50) NOT NULL   -- PHONE, ONLINE, MOBILE, etc.
);

CREATE TABLE dim_status (
    status_key             INT PRIMARY KEY,
    status                 VARCHAR(30) NOT NULL,
    resolution_description VARCHAR(500)
);

-- fact table: one row per service request
CREATE TABLE fact_service_request (
    sr_key              INT PRIMARY KEY,
    unique_key          VARCHAR(20) NOT NULL,
    created_date_key    INT NOT NULL REFERENCES dim_date(date_key),
    closed_date_key     INT REFERENCES dim_date(date_key),
    due_date_key        INT REFERENCES dim_date(date_key),
    agency_key          INT NOT NULL REFERENCES dim_agency(agency_key),
    complaint_key       INT NOT NULL REFERENCES dim_complaint(complaint_key),
    location_key        INT NOT NULL REFERENCES dim_location(location_key),
    channel_key         INT NOT NULL REFERENCES dim_channel(channel_key),
    status_key          INT NOT NULL REFERENCES dim_status(status_key),
    response_time_hours DECIMAL(10, 2),  -- hours between created and closed
    is_overdue          BOOLEAN          -- 1 if closed after due date
);
