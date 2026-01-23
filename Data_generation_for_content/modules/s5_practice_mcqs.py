import os
import json
from openai import OpenAI
from config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's5_mcq_mode.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f: return f.read()
    return "You are an MCQ generator."

def run(deep_learn_data, topic_path):
    print(f"   🎯 S5 (GPT-4o): Creating 40-60 MCQs...")

    system_prompt = load_prompt()
    context_str = json.dumps(deep_learn_data, indent=2)

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Generate MCQs from this content:\n{context_str}"}
            ],
            response_format={"type": "json_object"},
            temperature=0.4 # Slightly higher for creative distractors
        )
        mcq_data = json.loads(response.choices[0].message.content)

    except Exception as e:
        print(f"   ❌ S5 Error: {e}")
        return None

    # Save JSON
    output_file = os.path.join(topic_path, "practice_mcqs.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(mcq_data, f, indent=4)
        
    return mcq_data