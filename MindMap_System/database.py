import chromadb
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_PATH = os.path.join(BASE_DIR, '..', 'Data_Extraction', 'chroma_db_storage')

try:
    client = chromadb.PersistentClient(path=CHROMA_PATH)
except Exception as e:
    print(f"Error: {e}")

def query_subject_db(subject_name, query_text, n_results=10):
    try:
        # Simple name cleaner
        safe_name = "".join([c if c.isalnum() else "_" for c in subject_name])
        if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
        safe_name = safe_name[:63]
        
        collection = client.get_collection(name=safe_name)
        results = collection.query(query_texts=[query_text], n_results=n_results)
        if results['documents']:
            return results['documents'][0], results['metadatas'][0]
        return [], []
    except:
        return [], []