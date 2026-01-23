import chromadb
import os

# --- PATH CORRECTION ---
# Assuming Agents_to_chat/database.py
# Database is in ../Data_Extraction/chroma_db_storage
current_dir = os.path.dirname(os.path.abspath(__file__))
CHROMA_PATH = os.path.abspath(os.path.join(current_dir, '..', 'Data_Extraction', 'chroma_db_storage'))

try:
    client = chromadb.PersistentClient(path=CHROMA_PATH)
except Exception as e:
    print(f"CRITICAL ERROR: Could not connect to DB at {CHROMA_PATH}. Error: {e}")

def get_safe_name(subject_name):
    safe_name = "".join([c if c.isalnum() else "_" for c in subject_name])
    if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
    return safe_name[:63]

def query_subject_db(subject_name, query_text, n_results=15):
    try:
        clean_name = get_safe_name(subject_name)
        collection = client.get_collection(name=clean_name)
        
        results = collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        
        if results['documents']:
            return results['documents'][0], results['metadatas'][0]
        return [], []
    
    except Exception as e:
        # Silent fail or print only if needed to keep logs clean
        # print(f"Error querying {subject_name}: {e}")
        return [], []