import os
import json
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

# --- SETUP PATHS ---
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

def generate_integration_section(subject, subtopic):
    print(f"🔗 [Integration] Generating connections for: {subtopic}")
    
    # 1. RETRIEVE CONTEXT (To ensure relevant suggestions)
    try:
        if not chroma_client: raise Exception("DB Missing")
        safe_name = "".join([c if c.isalnum() else "_" for c in subject])
        if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
        
        collection = chroma_client.get_collection(name=safe_name[:63])
        results = collection.query(query_texts=[subtopic], n_results=3)
        context = results['documents'][0][0] if results['documents'] else "No data."
    except Exception as e:
        context = "General medical context."

    # 2. GENERATE JSON
    system_prompt = f"""
    You are a Medical Curriculum Designer.
    Create an 'Integration & Progression' map for the topic **{subtopic}** (Subject: {subject}).
    
    CONTEXT:
    {context[:2000]}
    
    TASK:
    Return a JSON object with two specific sections:
    
    1. "parallel_learning": Horizontal integration. List 3-4 topics from OTHER subjects that relate to this topic.
       - Example: If topic is 'Myocardial Infarction' (Medicine), parallel could be 'Coronary Circulation' (Anatomy) or 'Antiplatelets' (Pharmacology).
       
    2. "whats_next": Vertical integration. List the logical next 3 steps in studying this specific subject.
       - Example: If topic is 'Myocardial Infarction', next might be 'Post-MI Complications' -> 'Heart Failure' -> 'Arrhythmias'.
    
    OUTPUT JSON FORMAT:
    {{
        "parallel_learning": [
            {{
                "subject": "Subject Name",
                "topic": "Topic Name",
                "reason": "Brief explanation of the connection."
            }},
            ...
        ],
        "whats_next": [
            {{
                "order": 1,
                "topic": "Next Topic Name",
                "reason": "Why this should be studied next."
            }},
            ...
        ]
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