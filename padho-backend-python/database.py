"""
Storage for users and one-time codes, for reports of mistakes, and for answers and counts that all servers share.
Chat works without a database: answers and counts then stay in the memory of each server.

- MONGO_URI set: always MongoDB. If it can't be reached, sign-in fails. It never quietly
  switches to another database, which would make existing accounts seem to disappear.
- MONGO_URI not set: JSON files in this folder, for local development.
- MONGO_URI not set and the disk is read-only (as on Vercel): the collections are None and
  auth.py answers 503.
"""

import json
import os

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConfigurationError, PyMongoError

# Load environment variables
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "")


class LocalCollection:
    def __init__(self, filename):
        self.filepath = os.path.join(os.path.dirname(__file__), filename)
        if not os.path.exists(self.filepath):
            self.save_data([])

    def load_data(self):
        try:
            with open(self.filepath, "r") as f:
                return json.load(f)
        except Exception:
            return []

    def save_data(self, data):
        with open(self.filepath, "w") as f:
            json.dump(data, f, default=str, indent=2)

    def find_one(self, query):
        data = self.load_data()
        for doc in data:
            match = True
            for k, v in query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                return doc
        return None

    def insert_one(self, doc):
        data = self.load_data()
        if "local_users" in self.filepath and "email" in doc:
            for existing in data:
                if existing.get("email") == doc["email"]:
                    raise ValueError("User already exists")
        data.append(doc)
        self.save_data(data)
        return doc

    def update_one(self, query, update, upsert=False):
        data = self.load_data()
        doc = self.find_one(query)
        set_fields = update.get("$set", {})
        inc_fields = update.get("$inc", {})
        
        if doc:
            for existing in data:
                match = True
                for k, v in query.items():
                    if existing.get(k) != v:
                        match = False
                        break
                if match:
                    for k, v in set_fields.items():
                        existing[k] = v
                    for k, v in inc_fields.items():
                        existing[k] = existing.get(k, 0) + v
                    break
        elif upsert:
            new_doc = query.copy()
            for k, v in set_fields.items():
                new_doc[k] = v
            for k, v in inc_fields.items():
                new_doc[k] = v
            data.append(new_doc)
            
        self.save_data(data)

    def delete_one(self, query):
        data = self.load_data()
        new_data = []
        deleted = False
        for doc in data:
            match = True
            for k, v in query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match and not deleted:
                deleted = True
                continue
            new_data.append(doc)
        self.save_data(new_data)

    def create_index(self, *args, **kwargs):
        """No-op for local collection compatibility."""
        pass


users_collection = None
otps_collection = None
reports_collection = None
answers_collection = None   # only with MongoDB
counters_collection = None  # only with MongoDB

if MONGO_URI and MONGO_URI != "your_mongodb_atlas_connection_string":
    # 2-second timeout, so a wrong address fails fast
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    try:
        db = client.get_default_database()
    except ConfigurationError:  # no database name in the connection string
        db = client["padho_db"]

    users_collection = db["users"]
    otps_collection = db["otps"]
    reports_collection = db["reports"]
    answers_collection = db["answers"]
    counters_collection = db["counters"]
    try:
        users_collection.create_index("email", unique=True)
        otps_collection.create_index("created_at", expireAfterSeconds=300)
        answers_collection.create_index("created_at", expireAfterSeconds=30 * 86400)
        counters_collection.create_index("created_at", expireAfterSeconds=2 * 86400)
        print("Connected to MongoDB successfully and verified indexes.")
    except PyMongoError as e:
        print(f"[ERROR] MongoDB is not reachable, so sign-in will fail: {type(e).__name__}")
else:
    try:
        users_collection = LocalCollection("local_users.json")
        otps_collection = LocalCollection("local_otps.json")
        reports_collection = LocalCollection("local_reports.json")
        print("MONGO_URI is not set. Using the local JSON database.")
    except OSError:
        users_collection = None
        print("MONGO_URI is not set and the disk is read-only. Sign-in is switched off.")
