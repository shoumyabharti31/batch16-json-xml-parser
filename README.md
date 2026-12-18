\# JSON and XML Feed Parser



\## Project Overview

This project parses semi-structured data feeds used in life sciences operations. It processes cold-chain telemetry data in JSON format and supplier Advance Shipping Notice (ASN) data in XML format, then loads the extracted records into PostgreSQL staging tables.



\## Technologies Used

\- Python

\- PostgreSQL

\- SQLAlchemy

\- psycopg2

\- JSON

\- XML (ElementTree)

\- Pandas



\## Project Structure

```text

batch16-json-xml-parser/

├── config/

│   ├── settings.example.ini

│   └── settings.ini

├── data/

│   └── incoming/

│       ├── cold\_chain\_telemetry.json

│       └── supplier\_asn.xml

├── logs/

├── sql/

│   └── create\_semi\_structured\_tables.sql

├── src/

│   ├── parse\_json\_telemetry.py

│   └── parse\_xml\_asn.py

├── .gitignore

├── requirements.txt

└── README.md

```



\## Setup

1\. Install Python 3.10 or later.

2\. Install dependencies:



```bash

pip install -r requirements.txt

```



3\. Create a PostgreSQL database.

4\. Configure database credentials and file paths in `config/settings.ini`, using `config/settings.example.ini` as a reference.



\## Running the Parsers



Run the JSON parser:



```bash

python src/parse\_json\_telemetry.py

```



Run the XML parser:



```bash

python src/parse\_xml\_asn.py

```



\## Database Tables

\- `stg\_json\_cold\_chain`: Stores flattened cold-chain telemetry readings and temperature compliance status.

\- `stg\_xml\_supplier\_asn`: Stores supplier ASN line items and calculated line totals.



\## Verification Results

\- JSON: 4 records loaded, including 2 temperature excursions.

\- XML: 3 records loaded.

\- Total ASN shipment valuation: $162,600.00.



\## Logging

Execution details and processing summaries are written to `logs/json\_xml\_parser.log` and displayed in the terminal.



\## Git Workflow

The project uses a feature branch workflow:

\- `main`

\- `feature/json-xml-parsing`



