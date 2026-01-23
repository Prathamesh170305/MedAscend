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
MODEL_ID = "gpt-4o"

def generate_flashcards(subject, topic, num_cards=5):
    print(f"   [Flashcards] Generating {num_cards} cards for {subject}: {topic}")

    # 1. Fetch Context from Database
    # Note: query_subject_db returns (docs, metas)
    docs, metas = query_subject_db(subject, topic, n_results=15)
    
    if not docs:
        return {"error": f"No data found in database for {subject} -> {topic}"}

    # Embed source info for citations
    formatted_context = []
    for d, m in zip(docs, metas):
        # Handle potential missing metadata keys safely
        book_name = m.get('source', 'Textbook').replace('.pdf', '').replace('_', ' ')
        page_num = m.get('page', '?')
        formatted_context.append(f"[SOURCE: {book_name} | PAGE: {page_num}]\nCONTENT: {d}")
    
    context_text = "\n".join(formatted_context)

    # 2. Prompt LLM
    system_prompt = f"""
    You are an expert Medical Flashcard Creator for NEET PG.
    Create {num_cards} flashcards based STRICTLY on the provided text.
    
    RULES:
    1. Output strictly valid JSON.
    2. Format: List of objects with keys: 'front' (The Question/Concept), 'back' (The Answer/Definition).
    3. The 'front' should be a direct question or a term to define.
    4. The 'back' must be concise and high-yield.
    5. CITATION: The 'back' MUST end with "(Ref: Book Name, Page X)".
    6. Focus on the topic: '{topic}'.
    """

    user_prompt = f"CONTEXT:\n{context_text}"

    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model=MODEL_ID,
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Normalize JSON structure (handling common LLM nesting variations)
        final_cards = []
        if isinstance(data, list):
            final_cards = data
        elif isinstance(data, dict):
            # Look for keys like "flashcards", "cards", "data"
            for key in ["flashcards", "cards", "data"]:
                if key in data and isinstance(data[key], list):
                    final_cards = data[key]
                    break
            # If no known key found, grab the first list value found
            if not final_cards:
                for val in data.values():
                    if isinstance(val, list):
                        final_cards = val
                        break
        
        if not final_cards:
            return {"error": "LLM returned format that could not be parsed into a list."}

        return {"cards": final_cards}

    except Exception as e:
        return {"error": str(e)}