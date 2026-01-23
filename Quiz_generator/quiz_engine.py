import os
import json
import random
import math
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

# Fallback check
if not api_key:
    agent_env_path = os.path.join(agents_path, '.env')
    load_dotenv(agent_env_path)
    api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    # For now, print error but don't crash import until called
    print("❌ CRITICAL ERROR: OPENAI_API_KEY not found.")

client = OpenAI(api_key=api_key)
MODEL_ID = "gpt-4o" 

def get_random_topic(subject):
    """Fetches a high-yield topic for a subject."""
    prompt = f"Give me ONE specific, high-yield medical topic for '{subject}'. Return ONLY the topic name."
    try:
        response = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_ID,
            temperature=1.2
        )
        return response.choices[0].message.content.strip()
    except:
        return f"General {subject}"

def fetch_questions_batch(subject, topic, num_questions):
    """
    Generates a small batch of questions (e.g., 5) for a specific topic.
    """
    docs, metas = query_subject_db(subject, topic, n_results=15)
    if not docs: return []

    # Embed Source Info
    formatted_context = []
    for d, m in zip(docs, metas):
        # Handle potential missing metadata keys safely
        book_name = m.get('source', 'Textbook').replace('.pdf', '').replace('_', ' ')
        page_num = m.get('page', '?')
        formatted_context.append(f"[SOURCE: {book_name} | PAGE: {page_num}]\nCONTENT: {d}")
    
    context_text = "\n".join(formatted_context)

    system_prompt = f"""
    You are a NEET PG Exam Setter. Create {num_questions} MCQs strictly based on the text.
    RULES:
    1. Valid JSON Output.
    2. Format: List of objects: 'question', 'options' (4 strings), 'correct_answer', 'explanation'.
    3. CITATION RULE: Explanation MUST end with "(Ref: Book Name, Page X)".
    4. Focus on '{topic}'.
    """
    
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"CONTEXT:\n{context_text}"}
            ],
            model=MODEL_ID,
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Normalize JSON structure
        final_list = []
        if isinstance(data, list):
            final_list = data
        elif isinstance(data, dict):
            # Try to find list inside known keys
            for key in ["questions", "quiz", "mcqs", "data"]:
                if key in data and isinstance(data[key], list):
                    final_list = data[key]
                    break
            # If still not found, check values
            if not final_list:
                for val in data.values():
                    if isinstance(val, list):
                        final_list = val; break
                        
        # Add metadata to questions for the UI
        for q in final_list:
            q['subject'] = subject
            q['topic'] = topic
            # Ensure options is a dict if it came back as list (optional robustness)
            if isinstance(q.get('options'), list) and len(q['options']) >= 4:
                 # Convert list options ["A", "B", "C", "D"] to dict if needed by frontend
                 # Or keep as is depending on your frontend logic. 
                 # Assuming your frontend handles lists or dicts, leaving as is.
                 pass
            
        return final_list
    except Exception as e:
        print(f"Error fetching batch: {e}")
        return []

def generate_major_test(selected_subjects, total_questions=180, progress_callback=None):
    """
    Orchestrates the generation of a full Major Test.
    """
    if not selected_subjects: return {"error": "No subjects selected."}
    
    questions_per_sub = math.ceil(total_questions / len(selected_subjects))
    master_question_list = []
    
    print(f"   [Major Test] Starting generation of {total_questions} questions across {len(selected_subjects)} subjects.")

    for idx, subject in enumerate(selected_subjects):
        # Update UI Progress if callback provided (Not used in API directly, but good to keep)
        if progress_callback:
            progress_callback(idx / len(selected_subjects), f"Generating questions for {subject}...")

        # We generate in batches of 5 to keep LLM stable
        needed = questions_per_sub
        while needed > 0:
            batch_size = min(needed, 5) # Max 5 at a time
            topic = get_random_topic(subject)
            
            new_qs = fetch_questions_batch(subject, topic, batch_size)
            if new_qs:
                master_question_list.extend(new_qs)
                needed -= len(new_qs)
            else:
                # If fail, skip to next subject to avoid infinite loop
                break
                
        # Stop if we hit the total limit (approximate check)
        if len(master_question_list) >= total_questions + 10: 
            break
    
    # Trim to exact number
    master_question_list = master_question_list[:total_questions]
    
    # Shuffle the final paper so subjects are mixed (Standard NEET Pattern)
    random.shuffle(master_question_list)
    
    # Assign Question IDs
    for i, q in enumerate(master_question_list):
        q['id'] = i + 1

    return {
        "test_type": "Major Mock Test",
        "total_questions": len(master_question_list),
        "questions": master_question_list
    }

# Keep the old function for the Mini-Quiz mode
def generate_quiz_data(subject, topic, num_questions):
    qs = fetch_questions_batch(subject, topic, num_questions)
    if not qs: return {"error": "Could not generate questions."}
    return {"topic": topic, "questions": qs}