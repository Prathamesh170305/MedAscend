import os
import json
from openai import OpenAI
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import OPENAI_API_KEY, TEMPLATE_DIR

client = OpenAI(api_key=OPENAI_API_KEY)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's3_memory_forge.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f: return f.read()
    return "You are a worksheet generator."

def run(deep_learn_data, topic_path):
    print(f"   🔥 S3 (GPT-4o): Forging Memory Worksheet...")

    system_prompt = load_prompt()
    context_str = json.dumps(deep_learn_data, indent=2)

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"DATA:\n{context_str}"}
            ],
            response_format={"type": "json_object"},
            temperature=0.2
        )
        forge_data = json.loads(response.choices[0].message.content)

    except Exception as e:
        print(f"   ❌ S3 Error: {e}")
        return None

    # Save JSON & PDF
    with open(os.path.join(topic_path, "memory_forge.json"), "w", encoding="utf-8") as f:
        json.dump(forge_data, f, indent=4)

    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template("memory_forge_template.html")
    rendered_html = template.render(data=forge_data)
    HTML(string=rendered_html).write_pdf(os.path.join(topic_path, "Memory_Forge.pdf"))
    
    return forge_data