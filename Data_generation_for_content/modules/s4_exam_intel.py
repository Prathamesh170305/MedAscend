import os
import json
from openai import OpenAI
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import OPENAI_API_KEY, TEMPLATE_DIR

client = OpenAI(api_key=OPENAI_API_KEY)

# Path to your massive v8.0 prompt file
PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's4_exam_intel.txt')

def load_prompt():
    """Loads the Exam Intel v8.0 prompt from text file."""
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are an exam intelligence analyst."

def run(deep_learn_data, topic_path):
    """
    Generates the Exam Intelligence Report (Intel 1-15).
    """
    print(f"   📊 S4 (GPT-4o): Running Exam Intelligence v8.0...")

    system_prompt = load_prompt()
    
    # Context comes strictly from Step 1 to prevent hallucinations
    context_str = json.dumps(deep_learn_data, indent=2)

    user_message = f"""
    <topic_name>{deep_learn_data.get('topic_name', 'Unknown')}</topic_name>
    <deep_learn_content>
    {context_str}
    </deep_learn_content>

    INSTRUCTIONS:
    Execute EXAM INTELLIGENCE v8.0.
    Analyze the content above. Identify high-yield patterns, keywords, and traps.
    Output valid JSON matching the schema provided in the system prompt.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            response_format={"type": "json_object"},
            temperature=0.2 # Keep low for factual accuracy
        )
        
        intel_data = json.loads(response.choices[0].message.content)

    except Exception as e:
        print(f"   ❌ S4 Error: {e}")
        return None

    # 1. Save JSON Data (Verified Data for App)
    json_path = os.path.join(topic_path, "exam_intel.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(intel_data, f, indent=4)
    print(f"   💾 Saved Intel Data: {json_path}")

    # 2. Generate PDF
    print("   📄 Rendering Exam Intel PDF...")
    try:
        env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        template = env.get_template("exam_intel_template.html")
        
        rendered_html = template.render(data=intel_data)
        
        pdf_path = os.path.join(topic_path, "Exam_Intelligence.pdf")
        HTML(string=rendered_html).write_pdf(pdf_path)
        print(f"   ✅ PDF Created: {pdf_path}")
        
    except Exception as e:
        print(f"   ⚠️ PDF Generation Failed: {e}")
    
    return intel_data