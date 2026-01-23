import os
import json
import random
from openai import OpenAI  # <--- CHANGED FROM GROQ
from dotenv import load_dotenv

# --- LOAD API KEY ---
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

# Fallback path logic
if not api_key:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    agent_env_path = os.path.join(current_dir, '..', 'Agents_to_chat', '.env') # Adjusted path slightly
    load_dotenv(agent_env_path)
    api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)
MODEL_ID = "gpt-4o"  # Using Smart Model for high-quality clinical vignettes

SUBJECTS = [
    "Medicine", "Surgery", "Pediatrics", "OBG", "Dermatology", 
    "Psychiatry", "Orthopaedics", "Pharmacology", "Microbiology"
]

QUESTION_TYPES = [
    "Diagnosis", "Next Step in Management", "Investigation of Choice", 
    "Definitive Treatment", "Drug of Choice", "Side Effect / Complication"
]

def generate_case():
    """
    Generates a clinical case with a specific question type and MCQs.
    """
    selected_subject = random.choice(SUBJECTS)
    q_type = random.choice(QUESTION_TYPES)
    
    print(f"   [Case Generator] Creating '{q_type}' case for {selected_subject}...")

    # Note: OpenAI REQUIRES the word 'JSON' in the prompt for json_object mode.
    system_prompt = f"""
    You are a Senior Exam Setter for NEET PG / USMLE.
    
    TASK:
    Create a high-quality clinical case MCQ for the subject **{selected_subject}**.
    The question must be about: **{q_type}**.
    
    JSON OUTPUT FORMAT (Strictly follow this):
    {{
        "title": "Short Medical Title",
        "patient_story": "A 3-5 sentence detailed clinical vignette. Include vitals and key findings.",
        "question": "The specific question text",
        "options": {{
            "a": "Option A",
            "b": "Option B",
            "c": "Option C",
            "d": "Option D"
        }},
        "correct_option": "a", 
        "correct_answer_text": "Option A text",
        "hints": {{
            "hint_1": "Basic: A general clue about the pathology.",
            "hint_2": "Moderate: A specific clinical association or rule out.",
            "hint_3": "Giveaway: A major buzzword or pathognomonic sign."
        }},
        "explanation": "Detailed reasoning why the correct option is right and why others are wrong."
    }}
    
    RULES:
    1. The 'patient_story' should NOT reveal the answer directly.
    2. Options must be confusing/close distractors (not obvious).
    3. Ensure 'correct_option' matches 'correct_answer_text'.
    4. Return ONLY valid JSON.
    """

    try:
        response = client.chat.completions.create(
            messages=[{"role": "system", "content": system_prompt}],
            model=MODEL_ID,
            temperature=0.7, # Slightly creative for scenarios
            response_format={"type": "json_object"}
        )
        
        case_data = json.loads(response.choices[0].message.content)
        # Inject metadata for the frontend
        case_data["subject"] = selected_subject
        case_data["type"] = q_type
        
        return case_data

    except Exception as e:
        return {"error": str(e)}