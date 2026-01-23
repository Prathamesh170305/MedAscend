import os
import json
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

# --- SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
# Navigate to Agents_to_chat .env
env_path = os.path.abspath(os.path.join(current_dir, '..', '..', 'Agents_to_chat', '.env'))
load_dotenv(env_path)

api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

# DB Connection
DB_PATH = os.path.abspath(os.path.join(current_dir, '..', '..', 'Data_Extraction', 'chroma_db_storage'))
if os.path.exists(DB_PATH):
    chroma_client = chromadb.PersistentClient(path=DB_PATH)
else:
    chroma_client = None

def generate_one_page_revision(subject, subtopic):
    print(f"🔄 [Revise] Generating Study Map for: {subtopic}")
    
    # 1. RETRIEVE CONTEXT
    try:
        if not chroma_client: raise Exception("DB Missing")
        safe_name = "".join([c if c.isalnum() else "_" for c in subject])
        if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
        
        collection = chroma_client.get_collection(name=safe_name[:63])
        results = collection.query(query_texts=[subtopic], n_results=5)
        context = results['documents'][0][0] if results['documents'] else "No data."
    except Exception as e:
        context = "General medical context."

    # 2. GENERATE MERMAID
    # CRITICAL: We tell AI to use QUOTES for all node text to prevent syntax errors
    system_prompt = f"""
    You are a Medical Illustrator. Create a "High-Yield Study Map" for **{subtopic}**.
    
    CONTEXT:
    {context[:3500]}
    
    TASK:
    Generate a **Mermaid.js** flowchart (`graph TD`) for a revision sheet.
    
    RULES TO PREVENT SYNTAX ERRORS:
    1. **Use Quotes:** Every node label MUST be in quotes. Example: A["<b>Title</b>"]
    2. **HTML:** Use `<br/>` for line breaks. Use `<b>` for bold.
    3. **Icons:** You may use `fa:fa-icon` inside the label text if needed.
    4. **Structure:** Use `subgraph` to group Diagnosis, Treatment, etc.
    
    STYLING (Paste at end):
    classDef title fill:#2c3e50,color:#fff,stroke:#34495e,stroke-width:2px;
    classDef path fill:#ffebee,stroke:#ef5350,stroke-width:2px;
    classDef clin fill:#fff3e0,stroke:#ff9800,stroke-width:2px;
    classDef dx fill:#e3f2fd,stroke:#2196f3,stroke-width:2px;
    classDef rx fill:#e8f5e9,stroke:#4caf50,stroke-width:2px;
    
    OUTPUT JSON:
    {{
        "title": "Study Map Title",
        "mermaid_code": "graph TD\\n  A[\\"Start\\"] --> B[\\"End\\"]..."
    }}
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": system_prompt}],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e)}