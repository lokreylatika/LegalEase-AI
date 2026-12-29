import os
import certifi

from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

try:
    client = MongoClient(
        os.environ["MONGODB_URI"],
        tls=True,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=30000,
        connectTimeoutMS=30000
    )

    client.admin.command("ping")

    print("MongoDB Atlas connection successful!")

    db = client[os.getenv("MONGODB_DB", "legalease")]

    print("Database:", db.name)
    print("Collections:", db.list_collection_names())

except Exception as e:
    print("Connection failed:")
    print(e)

finally:
    if "client" in locals():
        client.close()