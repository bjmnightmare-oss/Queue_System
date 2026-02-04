import pymongo
from pymongo import MongoClient
import os

print("=== Debug MongoDB Connection ===")

# Test connection
mongo_uri = os.getenv('MONGO_URI', 'mongodb://admin:password123@mongodb:27017/')
print(f"1. Mongo URI: {mongo_uri}")

try:
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    print("2. Client created successfully")
    
    # Test connection
    info = client.admin.command('ping')
    print(f"3. Ping response: {info}")
    
    # List databases
    databases = client.list_database_names()
    print(f"4. Databases: {databases}")
    
    # Use specific database
    db = client['antrian_db']
    print(f"5. Using database: {db.name}")
    
    # List collections
    collections = db.list_collection_names()
    print(f"6. Collections: {collections}")
    
    # Test insert
    test_data = {
        "nomor": 1,
        "nama": "Test",
        "layanan": "Test",
        "status": "menunggu",
        "waktu_daftar": "2024-01-15T10:30:00"
    }
    
    result = db.antrian.insert_one(test_data)
    print(f"7. Test insert successful: {result.inserted_id}")
    
    # Count documents
    count = db.antrian.count_documents({})
    print(f"8. Total documents: {count}")
    
    print("\n✅ All tests passed!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()