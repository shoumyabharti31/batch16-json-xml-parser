
import json
import logging
import configparser
from pathlib import Path
from sqlalchemy import create_engine, text

# Configuration
config = configparser.ConfigParser()
config.read("config/settings.ini")

# Database connection
db = config["database"]

DATABASE_URL = (
    f"postgresql+psycopg2://{db['user']}:{db['password']}"
    f"@{db['host']}:{db['port']}/{db['dbname']}"
)

engine = create_engine(DATABASE_URL)

# File paths
json_file = Path(config["paths"]["json_input_file"])
sql_file = Path(config["paths"]["sql_init_file"])
log_file = Path(config["paths"]["log_file"])

log_file.parent.mkdir(parents=True, exist_ok=True)

# Logging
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


def initialize_tables():
    """Create staging tables."""
    sql_script = sql_file.read_text(encoding="utf-8")

    with engine.begin() as conn:
        for statement in sql_script.split(";"):
            if statement.strip():
                conn.execute(text(statement))

    logger.info("Database tables initialized.")


def parse_json_telemetry():
    """Parse JSON telemetry and load flattened records."""

    min_temp = config.getfloat("compliance", "min_safe_temp_c")
    max_temp = config.getfloat("compliance", "max_safe_temp_c")

    try:
        with json_file.open("r", encoding="utf-8") as file:
            shipments = json.load(file)

    except json.JSONDecodeError as err:
        logger.error("Invalid JSON file: %s", err)
        return

    records = []
    excursions = 0

    for item in shipments:

        shipment_id = item.get("shipment_id", "")
        carrier_name = (item.get("carrier") or {}).get("name", "")
        origin_hub = (item.get("route") or {}).get("origin_hub", "")
        destination_site = (
            (item.get("route") or {}).get("destination_site", "")
        )

        for reading in item.get("readings") or []:

            timestamp = reading.get("timestamp")
            temperature = float(reading.get("temp_celsius"))

            if temperature < min_temp or temperature > max_temp:
                status = "EXCURSION_BREACH"
                excursions += 1
            else:
                status = "SAFE"

            records.append({
                "shipment_id": shipment_id,
                "carrier_name": carrier_name,
                "origin_hub": origin_hub,
                "destination_site": destination_site,
                "sensor_timestamp": timestamp,
                "temp_celsius": temperature,
                "compliance_status": status
            })

    initialize_tables()

    with engine.begin() as conn:

        conn.execute(text("TRUNCATE TABLE stg_json_cold_chain RESTART IDENTITY"))

        if records:
            conn.execute(
                text("""
                    INSERT INTO stg_json_cold_chain (
                        shipment_id, carrier_name, origin_hub,
                        destination_site, sensor_timestamp,
                        temp_celsius, compliance_status
                    )
                    VALUES (
                        :shipment_id, :carrier_name, :origin_hub,
                        :destination_site, :sensor_timestamp,
                        :temp_celsius, :compliance_status
                    )
                """),
                records
            )

    logger.info("Total JSON records loaded: %d", len(records))
    logger.info("Total temperature excursions: %d", excursions)


if __name__ == "__main__":
    try:
        parse_json_telemetry()
    except Exception:
        logger.exception("JSON ingestion failed.")
        raise
