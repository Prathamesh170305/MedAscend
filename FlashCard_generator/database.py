import chromadb
import os

# --- PATH CONFIGURATION ---
# Get the folder where THIS file lives
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Go up one level (..) to Project Root, then into Data_Extraction/chroma_db_storage
CHROMA_PATH = os.path.join(BASE_DIR, '..', 'Data_Extraction', 'chroma_db_storage')

# Initialize Client
try:
    client = chromadb.PersistentClient(path=CHROMA_PATH)
except Exception as e:
    print(f"CRITICAL ERROR: Could not connect to DB at {CHROMA_PATH}. Error: {e}")

def get_safe_name(subject_name):
    """
    Matches extraction logic: 'Forensic Medicine' -> 'Forensic_Medicine'
    """
    safe_name = "".join([c if c.isalnum() else "_" for c in subject_name])
    if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
    return safe_name[:63]

def query_subject_db(subject_name, query_text, n_results=15):
    """
    Searches the specific subject's collection.
    """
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
        print(f"Error querying {subject_name}: {e}")
        return [], []