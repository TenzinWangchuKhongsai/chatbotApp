import os
import json
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
USE_LOCAL_DB = False
users_collection = None
otps_collection = None
rate_limits_collection = None
db = None

# Check if MONGO_URI is a placeholder or unconfigured
if not MONGO_URI or "example.mongodb.net" in MONGO_URI or MONGO_URI == "your_mongodb_atlas_connection_string":
    print("MONGO_URI is unconfigured or a placeholder. Falling back to local JSON database.")
    USE_LOCAL_DB = True
else:
    try:
        # Connect with a 2-second timeout to fail fast if connection or credentials are wrong
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        client.server_info()  # Trigger connection check
        try:
            db = client.get_default_database()
        except Exception:
            db = client["padho_db"]
            
        users_collection = db["users"]
        otps_collection = db["otps"]
        rate_limits_collection = db["rate_limits"]
        
        users_collection.create_index("email", unique=True)
        otps_collection.create_index("created_at", expireAfterSeconds=300)
        print("Connected to MongoDB successfully and verified indexes.")
    except Exception as e:
        print(f"MongoDB connection failed. Falling back to local JSON database simulation.")
        USE_LOCAL_DB = True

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

if USE_LOCAL_DB:
    users_collection = LocalCollection("local_users.json")
    otps_collection = LocalCollection("local_otps.json")
    rate_limits_collection = LocalCollection("local_rate_limits.json")
