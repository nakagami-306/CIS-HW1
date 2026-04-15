# CIS4400 HW1 — NYC 311 Service Requests

## Business requirements

1. Measure how long city agencies take to close 311 requests and compare across boroughs and agencies. There is currently no visibility into where delays are happening.

2. Break down complaint volume by neighborhood, complaint type, and season to support resource allocation decisions.

3. Compare agency performance despite different workloads. This gives management a basis for setting targets and identifying agencies that need support.

## Functional requirements

1. Pull 311 data from the NYC Open Data API and store it as CSV.

2. Load into a star schema with a fact table and dimension tables for querying.

3. Compute hours-to-close per request from the created and closed timestamps.

4. Support filtering by date range, borough, agency, and complaint type.

5. The database must be accessible through DataGrip or DbSchema so the team can query without running Python.

## Data source

Dataset: "NYC 311 Service Requests from 2010 to Present" from the NYC open data portal.

* https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9

* API endpoint: https://data.cityofnewyork.us/resource/erm2-nwe9.json

* Accessed via the Socrata/SODA API. No authentication required.

* 150,000 records pulled from 2024 onward, 28 columns

* The full dataset has over 20 million rows.

NYC 311 allows residents to report issues such as noise complaints, potholes, and graffiti by phone or online. Each request is logged with the problem description, location, responsible agency, and resolution status.

## Data dictionary

In [`data/data_dictionary.xlsx`](data/data_dictionary.xlsx). Covers field name, description, data type, constraints, and example values for each column.

## Information architecture

![Information Architecture Diagram](diagrams/information_architecture.png)

Data comes from the NYC Open Data API, which is public and requires no key.

`fetch_data.py` pulls records in 50k batches and writes them to a CSV in `data/`. This CSV serves as the staging layer.

The load step reads the CSV, cleans it, and splits it into fact and dimension tables with surrogate keys and computed measures. Output goes to `warehouse.db`, a SQLite file.

Team members connect to it through DataGrip or DbSchema. The admin runs ETL and manages the database. Analysts get read-only access.

## Data architecture

![Data Architecture Diagram](diagrams/data_architecture.png)

The Python script calls the SODA API, receives JSON, converts it to CSV, and saves it in `data/`. The CSV is kept so the load step can be rerun independently of the fetch.

From the CSV, empty fields are normalized to NULL and rows with unparseable created dates are skipped. The remaining data is split into dimensions and a fact table. Each dimension gets a surrogate key. `response_time_hours` and `is_overdue` are computed in the fact table.

The final output is a SQLite star schema. `fact_service_request` links to `dim_date`, `dim_agency`, `dim_complaint`, `dim_location`, `dim_channel`, and `dim_status`. The pipeline is one-directional — rerun from the top for fresh data.

## Dimensional model

![Dimensional Model Diagram](diagrams/dimensional_model.png)

DDL in [`models/dimensional_model.sql`](models/dimensional_model.sql).

`fact_service_request` has one row per request with a surrogate key, foreign keys to all six dimensions, and two measures: `response_time_hours` and `is_overdue`.

Dimensions:

* `dim_date` — year, quarter, month, day of week, weekend flag. Reused for created, closed, and due dates.

* `dim_agency` — agency code and full name.

* `dim_complaint` — complaint type, descriptor, descriptor_2.

* `dim_location` — zip, city, borough, community board, lat/long.

* `dim_channel` — how the request was submitted (phone, online, app, etc.).

* `dim_status` — current status of the request (open, closed, pending, etc.).

## Deliverables

* Data source: [NYC 311 Service Requests](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9)
* Data dictionary: [`data/data_dictionary.xlsx`](data/data_dictionary.xlsx)
* Dimensional model DDL: [`models/dimensional_model.sql`](models/dimensional_model.sql)
* ETL scripts: [`src/fetch_data.py`](src/fetch_data.py), [`src/load_warehouse.py`](src/load_warehouse.py)
* Data warehouse: `data/warehouse.db` (SQLite, accessible via DataGrip or DbSchema)
