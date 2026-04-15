# CIS4400 HW1. NYC 311 Service Requests

## Business requirements

1. We want to see how long it takes for city agencies to close out 311 requests. Now there's no easy way to tell which boroughs or agencies are slow. This would help us find out where things are falling behind.

2. It would be helpful to break down how many complaints are coming in by neighborhood, type and time of year. That way the city can figure out where to put resources.

3. Different agencies handle kinds of requests. We should still be able to compare how they're doing overall. This would help management set goals and spot agencies that might need support.

## Functional requirements

1. The system pulls 311 data from the NYC Open Data API. Stores it locally as CSV files.

2. Data gets loaded into a star schema with one fact table and several dimension tables. This makes it easy to query.

3. For each service request we calculate how hours it took to close. We find the difference between the created and closed dates.

4. Users should be able to filter by things like date range, borough, agency and complaint type.

5. The database needs to be accessible through a client tool like DataGrip or DbSchema. This way the whole team can run queries.

## Data source

The dataset is "NYC 311 Service Requests from 2010 to Present" from the citys open data portal.

* https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9

* API endpoint: https://data.cityofnewyork.us/resource/erm2-nwe9.json

* We used the Socrata/SODA API to pull data with Python. No authentication is needed.

* Pulled 150,000 records from 2024 onward 28 columns

* The full dataset has over 20 million rows

NYC has a 311 system. Residents can call in. Go online to report things like noise complaints, potholes, graffiti, etc. Every time someone makes a request it gets logged with details about the problem, where it happened which agency is handling it and whether it got resolved.

## Data dictionary

The data dictionary is in [`data/data_dictionary.xlsx`](data/data_dictionary.xlsx). It has the field name, a description of what it's the data type, any constraints and an example value for each column.

## Information architecture

The way information moves through this system is straightforward. At the top we have the NYC Open Data platform. It gives us the 311 data through their API. We don't need any API key or authentication. We just hit the endpoint with query parameters.

From there a Python script (`fetch_data.py`) pulls down the data in batches of 50k records. It saves it as a CSV file. That CSV sits in the `data/` folder as our staging area.

Next comes the transformation step. We clean up the data and reshape it into our star schema. This means splitting the CSV into a fact table and dimension tables. We generate keys and compute measures like response time.

Everything ends up in a SQLite database (`warehouse.db`). Team members can open it with DataGrip or DbSchema.

For permissions the admin runs the ETL scripts. Manages the database. Analysts have read-only access. They connect through DataGrip or DbSchema. Run queries to find patterns.

## Data architecture

Our Python script hits the SODA API. Gets back JSON. Then we convert that to CSV. Save it in the `data/` folder. That CSV is our staging area. We keep the file around so if something goes wrong later we can just rerun the transform without re-downloading.

From there we read the CSV clean it up and split it into dimension tables and a fact table. Each dimension gets a key. We also calculate response_time_hours. Is_overdue as measures.

The final destination is a SQLite database with a star schema. `Fact_service_request` is in the middle. Its linked to `dim_date` `dim_agency` `dim_complaint` `dim_location` `dim_channel` and `dim_status`. Data only goes one way through the pipeline. We can rerun it whenever we need data.

## Dimensional model

The DDL is in `models/dimensional_model.sql`.

The fact table (`fact_service_request`) has one row per service request. It has a key foreign keys, to all six dimensions and two measures: response_time_hours and is_overdue.

For dimensions we have:

* `dim_date`. Year, quarter, month, day of week weekend flag. We reuse it for created date closed date and due date.

* `dim_agency`. Agency code and full name

* `dim_complaint`. Complaint_type, descriptor, descriptor_2

* `dim_location`. Zip, city, borough, community board, lat/long

* `dim_channel`. How the request came in

* `dim_status`. Open, closed, pending, etc.
