import os
import json
import sys
from openai import OpenAI  # <--- CHANGED FROM GROQ
from dotenv import load_dotenv

# --- SETUP PATHS TO FIND DATABASE ---
current_dir = os.path.dirname(os.path.abspath(__file__))
agents_path = os.path.join(current_dir, '..', 'Agents_to_chat')
sys.path.append(agents_path)

# --- IMPORT DATABASE ---
try:
    from database import query_subject_db
except ImportError:
    # Fallback if running from root
    from Agents_to_chat.database import query_subject_db

# --- LOAD API KEY ---
load_dotenv() 
api_key = os.getenv("OPENAI_API_KEY")

# Fallback path logic
if not api_key:
    agent_env_path = os.path.join(agents_path, '.env')
    load_dotenv(agent_env_path)
    api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)
MODEL_ID = "gpt-4o"  # Using Smart Model for complex logic

def json_to_mermaid(data, map_type):
    """
    Converts a structured JSON object into valid Mermaid.js syntax.
    """
    # 1. Select Orientation
    if map_type == "Overview (Spider Map)":
        orientation = "graph LR" # Left to Right
    else:
        orientation = "graph TD" # Top Down (Algorithm/Tree)

    mermaid_lines = [orientation]
    
    # 2. Add Nodes
    # Syntax: NodeID[Label Text]
    for node in data.get("nodes", []):
        n_id = node['id'].replace(" ", "_") # Safety: No spaces in IDs
        label = node['label'].replace("(", "").replace(")", "").replace('"', '') # Safety
        mermaid_lines.append(f'    {n_id}["{label}"]')

    # 3. Add Edges
    # Syntax: NodeA --> NodeB
    for edge in data.get("edges", []):
        src = edge['from'].replace(" ", "_")
        dst = edge['to'].replace(" ", "_")
        mermaid_lines.append(f'    {src} --> {dst}')

    return "\n".join(mermaid_lines)

def generate_mindmap_code(subject, topic, map_type="Algorithm"):
    print(f"   [MindMap] Generating JSON for {subject}: {topic}")

    # 1. Retrieve Context
    docs, metas = query_subject_db(subject, topic, n_results=10)
    if not docs: 
        return {"error": f"No data found for {topic}"}
    
    context_text = "\n".join(docs[:5])

    # 2. Prompt for JSON
    system_prompt = f"""
    You are a Medical Visualizer. Analyze the text and structure a diagram.
    
    RULES:
    1. Return strictly valid JSON.
    2. Structure: 
       {{
         "nodes": [{{"id": "unique_id", "label": "Short Text"}}],
         "edges": [{{"from": "id_1", "to": "id_2"}}]
       }}
    3. Keep labels concise (2-5 words).
    4. "id" must be a single word (e.g., "Diagnosis", "Step1").
    5. Ensure the logic flows correctly for a '{map_type}'.
    
    IMPORTANT: Return ONLY valid JSON.
    """

    user_prompt = f"CONTEXT:\n{context_text}"

    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model=MODEL_ID,
            temperature=0.2,
            response_format={"type": "json_object"} # Forces valid JSON
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Handle cases where LLM wraps data in a key like "diagram"
        if "diagram" in data: data = data["diagram"]
        
        # Convert JSON -> Mermaid String
        final_code = json_to_mermaid(data, map_type)
        return {"mermaid_code": final_code}

    except Exception as e:
        return {"error": str(e)}