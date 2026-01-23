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

# Connect to DB
DB_PATH = os.path.abspath(os.path.join(current_dir, '..', '..', 'Data_Extraction', 'chroma_db_storage'))
if os.path.exists(DB_PATH):
    chroma_client = chromadb.PersistentClient(path=DB_PATH)
else:
    chroma_client = None

def generate_the_data_section(subject, subtopic):
    print(f"📊 [The Data] Generating JSON for: {subtopic}")
    
    # 1. RETRIEVE CONTEXT
    try:
        if not chroma_client: raise Exception("DB Missing")
        safe_name = "".join([c if c.isalnum() else "_" for c in subject])
        if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
        
        collection = chroma_client.get_collection(name=safe_name[:63])
        results = collection.query(query_texts=[subtopic], n_results=4)
        context = results['documents'][0][0] if results['documents'] else "No data."
    except Exception as e:
        context = "General knowledge."

    # 2. GENERATE STRUCTRED JSON
    system_prompt = f"""
    You are a Medical Data Architect.
    Convert the topic **{subtopic}** ({subject}) into a structured JSON dataset for a dashboard.
    
    CONTEXT:
    {context[:3000]}
    
    TASK:
    Return valid JSON with these specific keys:
    
    1. "master_table": {{
         "title": "Name of the most important table (e.g. Timeline of MI)",
         "headers": ["Column 1", "Column 2", "Column 3"],
         "rows": [
            ["Row 1 Col 1", "Row 1 Col 2", "Row 1 Col 3", "tag"], 
            ["Row 2 Col 1", "Row 2 Col 2", "Row 2 Col 3", "tag"]
         ]
       }}
       * Note: The last item in 'rows' must be a tag: "⭐" (High Yield), "⚠️" (Warning), or "" (None).
       
    2. "comparison": {{
         "exists": true/false,
         "title": "Entity A vs Entity B",
         "headers": ["Entity A", "Entity B"],
         "rows": [["Feature A1", "Feature B1"], ["Feature A2", "Feature B2"]]
       }}
       
    3. "key_lists": [
         {{
            "icon": "⚡", 
            "title": "Complications", 
            "items": [
                {{"name": "Sub-item 1", "detail": "Description", "tag": "⭐"}},
                {{"name": "Sub-item 2", "detail": "Description", "tag": ""}}
            ]
         }}
       ]
       
    4. "toolkit": [
         {{"desc": "See ECG changes", "link": "Cardiology Atlas"}},
         {{"desc": "Check Lab Values", "link": "Lab Reference"}}
       ]
    
    OUTPUT JSON ONLY.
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