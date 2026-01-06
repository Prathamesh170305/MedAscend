import os
import json
from groq import Groq
from dotenv import load_dotenv

# --- IMPORT LOCAL DATABASE ---
# No more sys.path hacks. We import directly from the neighbor file.
from database import query_subject_db

# --- LOAD API KEY (LOCAL ONLY) ---
# This looks for .env strictly in the current 'Flashcard_System' folder
load_dotenv() 

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("❌ CRITICAL ERROR: GROQ_API_KEY not found. Please create a .env file inside the 'Flashcard_System' folder.")

client = Groq(api_key=api_key)
MODEL_ID ="llama-3.1-8b-instant"

def generate_flashcards(subject, topic, num_cards):
    print(f"   [Flashcards] Generating {num_cards} cards for {subject}: {topic}")

    # 1. Fetch Context from Database
    docs, metas = query_subject_db(subject, topic, n_results=15)
    
    if not docs:
        return {"error": f"No data found in database for {subject} -> {topic}"}

    # Embed source info for citations
    formatted_context = []
    for d, m in zip(docs, metas):
        book_name = m['source'].replace('.pdf', '').replace('_', ' ')
        formatted_context.append(f"[SOURCE: {book_name} | PAGE: {m['page']}]\nCONTENT: {d}")
    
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
        
        # Normalize JSON
        if isinstance(data, dict):
            for key in ["flashcards", "cards", "data"]:
                if key in data and isinstance(data[key], list):
                    data = data[key]
                    break
            if isinstance(data, dict):
                 for val in data.values():
                    if isinstance(val, list):
                        data = val; break
        
        if not isinstance(data, list):
            return {"error": "LLM returned invalid format. Try again."}

        return data

    except Exception as e:
        return {"error": str(e)}