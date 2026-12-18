
import logging
import configparser
import xml.etree.ElementTree as ET
from pathlib import Path
from sqlalchemy import create_engine, text


# 1. Configuration Setup
config = configparser.ConfigParser()
config.read("config/settings.ini")

db = config["database"]

DATABASE_URL = (
    f"postgresql+psycopg2://{db['user']}:{db['password']}"
    f"@{db['host']}:{db['port']}/{db['dbname']}"
)

engine = create_engine(DATABASE_URL)


# File paths
xml_file = Path(config["paths"]["xml_input_file"])
sql_file = Path(config["paths"]["sql_init_file"])
log_file = Path(config["paths"]["log_file"])

log_file.parent.mkdir(parents=True, exist_ok=True)


# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)


# 2. Schema Initialization
def initialize_tables():

    sql_script = sql_file.read_text(encoding="utf-8")

    with engine.begin() as conn:
        for statement in sql_script.split(";"):
            if statement.strip():
                conn.execute(text(statement))

    logger.info("Database tables initialized.")


# 3. XML Parsing and Ingestion
def parse_xml_asn():

    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()

    except ET.ParseError as err:
        logger.error("Invalid XML document: %s", err)
        return

    # 4. Extract XML header attributes
    asn_id = root.get("asn_id")
    supplier_name = root.get("supplier")

    shipment_header = root.find("ShipmentHeader")
    dispatch_date = shipment_header.get("dispatch_date")

    records = []

    # 5. Flatten XML line items
    for item in root.findall("./Items/Item"):

        drug_code = item.findtext("drug_code").strip()
        batch_no = item.findtext("batch_no").strip()
        shipped_vials = int(item.findtext("shipped_vials"))
        unit_cost_usd = float(item.findtext("unit_cost_usd"))

        line_total_usd = round(
            shipped_vials * unit_cost_usd, 2
        )

        records.append({
            "asn_id": asn_id,
            "supplier_name": supplier_name,
            "dispatch_date": dispatch_date,
            "drug_code": drug_code,
            "batch_no": batch_no,
            "shipped_vials": shipped_vials,
            "unit_cost_usd": unit_cost_usd,
            "line_total_usd": line_total_usd
        })

    # 6. Initialize database tables
    initialize_tables()

    # 7. Transactional Database Persistence
    with engine.begin() as conn:

        conn.execute(
            text("TRUNCATE TABLE stg_xml_supplier_asn RESTART IDENTITY")
        )

        if records:
            conn.execute(
                text("""
                    INSERT INTO stg_xml_supplier_asn (
                        asn_id,
                        supplier_name,
                        dispatch_date,
                        drug_code,
                        batch_no,
                        shipped_vials,
                        unit_cost_usd,
                        line_total_usd
                    )
                    VALUES (
                        :asn_id,
                        :supplier_name,
                        :dispatch_date,
                        :drug_code,
                        :batch_no,
                        :shipped_vials,
                        :unit_cost_usd,
                        :line_total_usd
                    )
                """),
                records
            )

    # 8. Operational Summary
    total_value = sum(
        record["line_total_usd"] for record in records
    )

    logger.info("Total XML records loaded: %d", len(records))
    logger.info(
        "Total ASN shipment valuation: $%s",
        f"{total_value:,.2f}"
    )


# Main execution
if __name__ == "__main__":
    try:
        parse_xml_asn()
    except Exception:
        logger.exception("XML ingestion failed.")
        raise
