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
    agent_env_path = os.path.join(current_dir, '..', 'Agents_to_chat', '.env') # Adjusted path to match your structure
    load_dotenv(agent_env_path)
    api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)
MODEL_ID = "gpt-4o" # High intelligence required for realistic roleplay

# List of potential cases
CASES = [
    "Acute Appendicitis", "Migraine", "Panic Attack", "Gastroenteritis", 
    "COVID-19", "Angina", "Hypothyroidism", "PCOS", "Dengue Fever"
]

def generate_patient_profile():
    """
    Creates a new patient persona with a secret diagnosis.
    """
    diagnosis = random.choice(CASES)
    print(f"   [Simulator] Spawning patient with: {diagnosis}")

    system_prompt = f"""
    You are a Senior Medical Simulator. Create a realistic patient profile for a case of **{diagnosis}**.
    
    OUTPUT JSON FORMAT:
    {{
        "name": "Full Name",
        "age": "XX",
        "gender": "M/F",
        "weight": "XX kg",
        "height": "X ft Y in",
        "occupation": "Job Title",
        "chief_complaint": "The main symptom in patient's own words",
        "vitals": {{
            "BP": "120/80 mmHg",
            "HR": "72 bpm",
            "Temp": "98.6 F",
            "SpO2": "99%"
        }},
        "history": "Brief past medical history (Allergies, Meds)",
        "secret_diagnosis": "{diagnosis}",
        "personality": "e.g., Anxious, Stoic, Chatty, or Irritable"
    }}
    """
    
    try:
        response = client.chat.completions.create(
            messages=[{"role": "system", "content": system_prompt}],
            model=MODEL_ID,
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e)}

def chat_as_patient(history, patient_profile, user_input):
    """
    The AI roleplays as the patient.
    """
    # 1. Abuse Filter
    abuse_keywords = ["stupid", "idiot", "fuck", "shut up", "useless"]
    if any(word in user_input.lower() for word in abuse_keywords):
        return "⚠️ [SYSTEM WARNING]: Abusive language detected. Please maintain professional decorum with the patient."

    # 2. Roleplay Prompt
    system_prompt = f"""
    You are {patient_profile['name']}, a {patient_profile['age']} year old patient.
    
    CONTEXT:
    - You are visiting the doctor for: {patient_profile['chief_complaint']}.
    - Your secret condition is: {patient_profile['secret_diagnosis']}.
    - Personality: {patient_profile['personality']}.
    
    RULES:
    1. Speak ONLY as the patient. Do not be an AI.
    2. Use simple, non-medical language (e.g., say "bellyache", not "abdominal pain").
    3. If the doctor asks relevant questions, give clues.
    4. If the doctor gives good advice, thank them.
    5. Keep responses concise (1-2 sentences) like a real conversation.
    """

    # Build message chain
    messages = [{"role": "system", "content": system_prompt}]
    
    # Add conversation history (Last 6 turns to save context window)
    for msg in history[-6:]:
        # Ensure proper format for history items
        if isinstance(msg, dict) and 'role' in msg and 'content' in msg:
            messages.append(msg)
    
    messages.append({"role": "user", "content": user_input})

    response = client.chat.completions.create(
        messages=messages,
        model=MODEL_ID,
        temperature=0.7 # Higher temp for more natural/emotional speech
    )
    return response.choices[0].message.content

def evaluate_doctor(history, patient_profile):
    """
    Breaks character and grades the user.
    """
    # Robust string formatting for history
    conversation_text = "\n".join([f"{m.get('role', 'Unknown')}: {m.get('content', '')}" for m in history if isinstance(m, dict)])
    
    system_prompt = f"""
    You are a Medical Examiner grading a student doctor.
    
    Patient Case: {patient_profile['secret_diagnosis']}
    Conversation Log:
    {conversation_text}
    
    TASK:
    Evaluate the doctor's performance.
    1. Did they ask about the history of presenting illness?
    2. Did they ask about allergies/medications?
    3. Did they show empathy?
    4. Did they reach the correct diagnosis?
    
    Output a short, constructive feedback report.
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "system", "content": system_prompt}],
        model=MODEL_ID,
        temperature=0.3
    )
    return response.choices[0].message.content