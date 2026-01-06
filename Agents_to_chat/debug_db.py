import chromadb
import os

# 1. Check if the folder exists
expected_path = "../Data_Extraction/chroma_db_storage"
if os.path.exists(expected_path):
    print(f"✅ Folder found at: {expected_path}")
else:
    print(f"❌ ERROR: Folder NOT found at: {expected_path}")
    print("   Please check where 'chroma_db_storage' actually is.")
    exit()

# 2. Try to connect and list subjects
try:
    client = chromadb.PersistentClient(path=expected_path)
    collections = client.list_collections()
    
    print(f"\n✅ Connected to Database! Found {len(collections)} subjects:")
    for col in collections:
        print(f"   - {col.name} (Contains {col.count()} chunks)")
        
        # Test a quick read from the first one found
        if col.count() > 0:
            sample = col.peek(limit=1)
            print(f"     -> Sample content: {str(sample['documents'][0])[:100]}...")

except Exception as e:
    print(f"❌ Database Error: {e}")