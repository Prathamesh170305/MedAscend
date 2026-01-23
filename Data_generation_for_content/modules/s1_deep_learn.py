import os
import json
import subprocess
import markdown
from openai import OpenAI
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import OPENAI_API_KEY, TEMPLATE_DIR

client = OpenAI(api_key=OPENAI_API_KEY)

# Path to your massive prompt file
PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's1_deep_learn.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a medical content generator."

def generate_diagram(mermaid_code, diagram_name, output_folder):
    """Generates PNG from Mermaid code using local CLI."""
    if not mermaid_code: return None
    temp_mmd = os.path.join(output_folder, f"{diagram_name}.mmd")
    output_png = os.path.join(output_folder, f"{diagram_name}.png")
    
    with open(temp_mmd, "w", encoding="utf-8") as f:
        f.write(mermaid_code)
    
    try:
        # Requires: npm install -g @mermaid-js/mermaid-cli
        subprocess.run(["mmdc", "-i", temp_mmd, "-o", output_png, "-b", "transparent"], check=True, shell=True)
        return output_png
    except Exception as e:
        print(f"   ⚠️ Diagram Error: {e}")
        return None

def run(topic_name, raw_text, topic_path, diagrams_path):
    # --- STRICT SAFETY TRUNCATION (TIER 1 FIX) ---
    # Your Limit: 30,000 Tokens.
    # 15,000 Chars ~= 3,750 Tokens.
    # System Prompt ~= 4,000 Tokens.
    # Output Reserve ~= 4,000 Tokens.
    # Total ~= 11,750 Tokens (Safe Zone < 30,000)
    MAX_CHARS = 15000 
    
    if len(raw_text) > MAX_CHARS:
        print(f"   ⚠️ Input too large ({len(raw_text)} chars). Truncating to {MAX_CHARS} chars to fit strict API limits.")
        raw_text = raw_text[:MAX_CHARS] + "\n...[TEXT TRUNCATED]..."
    
    print(f"   🧠 S1 (GPT-4o): Analyzing {len(raw_text)} chars...")

    system_prompt = load_prompt()
    
    # CRITICAL: Add base_dir for font loading
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

    user_message = f"""
    TOPIC: {topic_name}
    TEXTBOOK CONTENT:
    {raw_text}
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
        
        raw_json = response.choices[0].message.content
        data = json.loads(raw_json)
        
    except Exception as e:
        print(f"   ❌ S1 API Error: {e}")
        return None

    # Processing Visuals
    print("   ⚙️ Processing Visuals...")
    for section in data.get('sections', []):
        if 'content' in section:
            section['content'] = markdown.markdown(section['content'])
        
        if section.get('diagram_mermaid_code'):
            path = generate_diagram(section['diagram_mermaid_code'], section.get('diagram_id', 'diag'), diagrams_path)
            section['diagram_path'] = path

    # Add Base Dir for Templates
    data['base_dir'] = base_dir

    # Save Data
    with open(os.path.join(topic_path, "deep_learn_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    # Render PDF
    print("   📄 Rendering Deep Learn PDF...")
    try:
        env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        template = env.get_template("deep_learn_template.html")
        rendered_html = template.render(data=data)
        
        pdf_path = os.path.join(topic_path, "Deep_Learn.pdf")
        HTML(string=rendered_html, base_url=topic_path).write_pdf(pdf_path)
        print(f"   ✅ PDF Created: {pdf_path}")
    except Exception as e:
        print(f"   ⚠️ PDF Generation Failed: {e}")
    
    return data