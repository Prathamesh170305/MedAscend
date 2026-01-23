import os
import json
import time
import base64
import io
from openai import OpenAI  # <--- CHANGED FROM GROQ
from dotenv import load_dotenv
from database import query_subject_db
from gtts import gTTS

# --- LOAD API KEY ---
load_dotenv()
# Ensure OPENAI_API_KEY is in your .env file
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# --- MODELS CONFIGURATION ---
ROUTER_MODEL = "gpt-4o-mini"       # Fast router
DOCTOR_MODEL = "gpt-4o"            # Smart doctor
VISION_MODEL = "gpt-4o"            # Vision capability
AUDIO_MODEL = "whisper-1"          # Audio transcription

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
            if "rate_limit" in str(e).lower() or "429" in str(e):
                time.sleep(2 + attempt)
            else:
                raise e
    raise Exception("API Rate Limit Exceeded")

# ==========================================
#  PART 1: AUDIO SYSTEM
# ==========================================

def transcribe_audio(audio_bytes):
    try:
        # OpenAI requires a named file-like object
        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = "input_audio.wav"  # Important for OpenAI API

        transcription = client.audio.transcriptions.create(
            model=AUDIO_MODEL,
            file=audio_file,
            response_format="text"
        )
        return transcription
    except Exception as e:
        return f"Error transcribing audio: {str(e)}"

def generate_audio_response(text):
    try:
        mp3_fp = io.BytesIO()
        # Clean text slightly to avoid reading markdown symbols
        clean_text = text.replace("*", "").replace("#", "").replace("`", "")
        tts = gTTS(text=clean_text, lang='en', slow=False)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return mp3_fp
    except Exception as e:
        print(f"TTS Error: {e}")
        return None

# ==========================================
#  PART 2: VISION SYSTEM
# ==========================================

def encode_image(image_bytes):
    return base64.b64encode(image_bytes).decode('utf-8')

def analyze_medical_image(image_bytes, user_query):
    base64_image = encode_image(image_bytes)
    system_prompt = "You are an expert Medical Imaging Consultant. Analyze the provided medical image."
    
    try:
        response = client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_query if user_query else "Describe this image medically."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.2,
            max_tokens=1000
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error analyzing image: {str(e)}"

# ==========================================
#  PART 3: TEXT RAG SYSTEM
# ==========================================

def detect_subjects(query):
    """
    Determines which subject to search. 
    NOTE: OpenAI 'json_object' mode REQUIRES the word 'JSON' in the prompt.
    """
    prompt = f"Pick relevant databases from: {VALID_SUBJECTS}. Output valid JSON list ONLY."
    try:
        response = retry_with_backoff(
            client.chat.completions.create,
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": query}],
            model=ROUTER_MODEL,
            temperature=0,
            response_format={"type": "json_object"}
        )
        data = json.loads(response.choices[0].message.content)
        
        # --- ROBUST PARSING ---
        subjects_found = []
        if isinstance(data, dict):
            for value in data.values():
                if isinstance(value, list):
                    subjects_found = value
                    break
        elif isinstance(data, list):
            subjects_found = data
        
        if not subjects_found:
            print("   [Router Warning] No subject detected. Defaulting to 'Medicine'.")
            return ["Medicine"]
            
        return subjects_found
        
    except Exception as e:
        print(f"   [Router Error] {e}. Defaulting to 'Medicine'.")
        return ["Medicine"] 

def generate_answer(context_text, user_query):
    system_prompt = """
    You are an expert NEET PG Medical Tutor.
    Answer the question STRICTLY based on the provided Context.
    CRITICAL: Cite **BOOK NAME** and **PAGE NUMBER** for every fact.
    """
    user_message = f"CONTEXT:\n{context_text}\n\nQUESTION:\n{user_query}"
    
    response = retry_with_backoff(
        client.chat.completions.create,
        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}],
        model=DOCTOR_MODEL,
        temperature=0.3
    )
    return response.choices[0].message.content

def master_agent(query, subject_context=None):
    # 1. Router
    target_subjects = [subject_context] if subject_context else detect_subjects(query)
    print(f"DEBUG: Selected Subjects -> {target_subjects}")

    aggregated_context = ""
    sources = []
    
    # 2. Retrieval
    for sub in target_subjects:
        if sub in VALID_SUBJECTS:
            docs, metas = query_subject_db(sub, query)
            if docs:
                for d, m in zip(docs, metas):
                    snippet = f"--- Source: {m.get('subject', 'Unknown')} | Book: {m.get('source', 'Text')} | Page: {m.get('page', '?')} ---\n{d}\n"
                    aggregated_context += snippet
                    sources.append(m)

    # 3. Answer
    if not aggregated_context:
        if "Medicine" not in target_subjects:
             print("   [Fallback] Retrying search in Medicine...")
             return master_agent(query, subject_context="Medicine")
             
        return {
            "answer": "I searched the database but couldn't find enough content. Please try rephrasing.",
            "sources": [],
            "subjects_searched": target_subjects
        }
        
    final_answer = generate_answer(aggregated_context, query)
    
    return {
        "answer": final_answer,
        "subjects_searched": target_subjects,
        "sources": sources[:5] 
    }