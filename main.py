import json
import logging
import os
import re
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, String
from sqlalchemy.engine import URL


# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

load_dotenv()


def normalize_email(email):
    username = email.split("@")[0]
    return f"{username}@gmail.com"


def clean_postal_zip(value):
    digits = re.sub(r"\D", "", str(value))
    return int(digits) if digits else 0


def encode_phone(phone):
    numbers = re.sub(r"\D", "", str(phone))
    encoded = []

    # Process two digits at a time
    for i in range(0, len(numbers) - 1, 2):
        pair = numbers[i:i + 2]
        value = int(pair)

        if value < 65:
            encoded.append("O")
        else:
            encoded.append(chr(value))

    return "".join(encoded)


def main():

    # Load JSON file
    file_path = "sample_data_for_assignment.json"

    with open(file_path, "r") as file:
        sample_data = json.load(file)

    # Create DataFrame from JSON data
    df = pd.DataFrame(
        sample_data["data"],
        columns=sample_data["cols"]
    )

    logger.info("JSON data loaded successfully")

    # Database configuration
    db_url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME")
    )

    engine = create_engine(db_url)

    try:
        # Load data into MySQL table
        df.to_sql(
            "json_to_sql_table",
            engine,
            if_exists="replace",
            index=False,
            dtype={
                "postalZip": String(20),
                "phone": String(30)
            }
        )

        logger.info("Data loaded into MySQL successfully")

        # Read data back from MySQL
        df = pd.read_sql(
            "SELECT * FROM json_to_sql_table",
            engine
        )

        logger.info("Data retrieved from MySQL successfully")

        # Display original DataFrame
        print("\nOriginal DataFrame:")
        print(df)

        # Normalize email addresses
        df["email"] = df["email"].apply(normalize_email)

        # Convert postalZip to integer
        df["postalZip"] = df["postalZip"].apply(clean_postal_zip)

        # Encode phone numbers
        df["coded_phone_number"] = df["phone"].apply(encode_phone)

        # Rename and remove original phone column
        df.drop(columns=["phone"], inplace=True)

        # Display final DataFrame
        print("\nFinal DataFrame:")
        print(df)

        logger.info("Data manipulation completed successfully")

    except Exception as e:
        logger.error(f"Process failed: {e}")

    finally:
        engine.dispose()
        logger.info("Database connection closed")


if __name__ == "__main__":
    main()
