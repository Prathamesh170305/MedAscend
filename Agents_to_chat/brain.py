import os
import json
import time
import random
from groq import Groq
from dotenv import load_dotenv
from database import query_subject_db

# Load API Key
load_dotenv()

# Initialize Groq
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Models
ROUTER_MODEL = "llama-3.1-8b-instant"
DOCTOR_MODEL = "llama-3.3-70b-versatile"

VALID_SUBJECTS = [
    "Surgery", "Radiology", "Psychiatry", "PSM", "Physiology", 
    "Pharmacology", "Pediatrics", "Pathology", "Orthopaedics", 
    "Ophthalmology", "OBG", "Microbiology", "Medicine", 
    "Forensic_Medicine", "ENT", "Dermatology", "Biochemistry", 
    "Anesthesia", "Anatomy"
]

def retry_with_backoff(func, *args, retries=3, **kwargs):
    for attempt in range(retries):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if "429" in str(e).lower():
                time.sleep(2 + attempt)
            else:
                raise e
    raise Exception("API Rate Limit Exceeded")

def detect_subjects(query):
    # (Same Router Logic as before)
    prompt = f"""
    You are a medical intent classifier. 
    Pick relevant databases from: {VALID_SUBJECTS}.
    Output JSON list ONLY. Example: ["Anatomy"]
    """
    try:
        response = retry_with_backoff(
            client.chat.completions.create,
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": query}],
            model=ROUTER_MODEL,
            temperature=0,
            response_format={"type": "json_object"}
        )
        data = json.loads(response.choices[0].message.content)
        if isinstance(data, dict): return list(data.values())[0]
        return data
    except:
        return ["Medicine"] 

def generate_answer(context_text, user_query):
    """
    The SYNTHESIZER Agent (Uses Smart Llama 3.3-70b).
    """
    system_prompt = """
    You are an expert NEET PG Medical Tutor.
    Answer the question STRICTLY based on the provided Context.
    
    CRITICAL CITATION RULES:
    1. When you mention a diagram or a specific fact, YOU MUST mention both the **BOOK NAME** and **PAGE NUMBER**.
       - BAD: "See diagram on Page 325."
       - GOOD: "See diagram in 'BD Chaurasia Human Anatomy' (Page 325)."
    
    2. If the context contains the answer, explain it clearly using medical terminology.
    3. Ignore junk text like "mebooksfree.com" or "UnitedVRG".
    4. Do NOT hallucinate.
    """
    
    user_message = f"""
    CONTEXT:
    {context_text}
    
    QUESTION: 
    {user_query}
    """
    
    response = retry_with_backoff(
        client.chat.completions.create,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        model=DOCTOR_MODEL,
        temperature=0.3
    )
    return response.choices[0].message.content

def master_agent(query, subject_context=None):
    # 1. Router
    target_subjects = [subject_context] if subject_context else detect_subjects(query)
    print(f"DEBUG: Selected Subjects -> {target_subjects}")

    # 2. Retrieval with NOISE FILTERING
    aggregated_context = ""
    sources = []
    
    for sub in target_subjects:
        if sub in VALID_SUBJECTS:
            docs, metas = query_subject_db(sub, query)
            
            if docs:
                for d, m in zip(docs, metas):
                    # --- FILTER JUNK ---
                    # 1. Skip if text is too short (likely just a header)
                    if len(d) < 50: continue 
                    # 2. Skip if it's just a URL spam
                    if "mebooksfree" in d.lower() and len(d) < 100: continue
                    
                    snippet = f"--- Source: {m['subject']} | Book: {m['source']} | Page: {m['page']} ---\n{d}\n"
                    aggregated_context += snippet
                    sources.append(m)

    # 3. Answer
    if not aggregated_context:
        return {
            "answer": "I searched the database but couldn't find enough high-quality content. Try refining your query.",
            "sources": [],
            "subjects_searched": target_subjects
        }
        
    final_answer = generate_answer(aggregated_context, query)
    
    return {
        "answer": final_answer,
        "subjects_searched": target_subjects,
        "sources": sources[:5] # Show top 5 valid sources
    }