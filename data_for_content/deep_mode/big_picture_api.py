import os
import json
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

# --- 1. SETUP PATHS & CREDENTIALS ---
# We are deep inside: AI_PART/data_for_content/deep_mode/
current_dir = os.path.dirname(os.path.abspath(__file__))

# Navigate to .env in Agents_to_chat
# Path: deep_mode (start) -> data_for_content (up 1) -> AI_PART (up 2) -> Agents_to_chat -> .env
env_path = os.path.join(current_dir, '..', '..', 'Agents_to_chat', '.env')
load_dotenv(env_path)

api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

# Navigate to Database in Data_Extraction
# Path: deep_mode (start) -> data_for_content (up 1) -> AI_PART (up 2) -> Data_Extraction -> chroma_db_storage
DB_PATH = os.path.join(current_dir, '..', '..', 'Data_Extraction', 'chroma_db_storage')
chroma_client = chromadb.PersistentClient(path=DB_PATH)

def get_roadmap_logic(subject, subtopic):
    """
    1. Searches the Vector DB for textbook context.
    2. Generates a Mermaid.js flowchart via OpenAI.
    """
    print(f"🎨 [Big Picture] Logic Triggered for: {subtopic} ({subject})")
    
    # --- STEP A: RETRIEVE CONTEXT ---
    try:
        # Normalize subject name to match collection naming convention
        safe_name = "".join([c if c.isalnum() else "_" for c in subject])
        if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
        
        # Query the specific subject collection
        collection = chroma_client.get_collection(name=safe_name[:63])
        results = collection.query(query_texts=[subtopic], n_results=3)
        
        # Extract text if found
        if results['documents']:
            context = results['documents'][0][0]
        else:
            context = "No specific textbook data found in database."
            
    except Exception as e:
        print(f"   [DB Warning] Could not fetch context: {e}")
        context = "General Medical Knowledge."

    # --- STEP B: GENERATE FLOWCHART ---
    system_prompt = f"""
    You are a Medical Visualizer. Create a 'Big Picture' flowchart for **{subtopic}**.
    
    CONTEXT FROM TEXTBOOKS:
    {context[:2500]}
    
    TASK:
    1. Create a **Mermaid.js** graph (`graph TD`).
    2. Structure: {subtopic} -> Major Concepts -> Details.
    3. Use simple, short node names (Max 3-4 words).
    4. ADD STYLING: 
       - Define `classDef main fill:#2c3e50,color:#fff,stroke:#fff,stroke-width:2px;`
       - Define `classDef sub fill:#3498db,color:#fff,stroke:#fff;`
       - Apply `:::main` to the central node.
       - Apply `:::sub` to branch nodes.
    
    OUTPUT JSON ONLY:
    {{
        "mermaid_code": "graph TD...",
        "summary": "One sentence summary of what this topic covers."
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
        return {"error": f"Generation failed: {str(e)}"}