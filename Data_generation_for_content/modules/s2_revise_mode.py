import os
import json
from openai import OpenAI
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import OPENAI_API_KEY, TEMPLATE_DIR

client = OpenAI(api_key=OPENAI_API_KEY)

# Load your 1000-line prompt from file
PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's2_revise_mode.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a revision note generator."

def run(deep_learn_data, topic_path):
    print(f"   ⚡ S2 (GPT-4o): Generating Revision Notes...")

    system_prompt = load_prompt()
    context_str = json.dumps(deep_learn_data, indent=2)

    user_message = f"""
    <topic_name>{deep_learn_data.get('topic_name')}</topic_name>
    <deep_learn_content>{context_str}</deep_learn_content>
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            response_format={"type": "json_object"},
            temperature=0.2
        )
        
        revise_data = json.loads(response.choices[0].message.content)

    except Exception as e:
        print(f"   ❌ S2 Error: {e}")
        return None

    # Save Output
    with open(os.path.join(topic_path, "revise_mcqs.json"), "w", encoding="utf-8") as f:
        json.dump(revise_data.get('qa_list', []), f, indent=4)

    # Render PDF
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template("revise_mode_template.html")
    rendered_html = template.render(data=revise_data)
    HTML(string=rendered_html).write_pdf(os.path.join(topic_path, "Revise_Mode.pdf"))
    
    return revise_data