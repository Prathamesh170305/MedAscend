import os
import json
import anthropic
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import ANTHROPIC_API_KEY, MODEL_NAME, TEMPLATE_DIR

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's3_memory_forge.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a worksheet generator."

def clean_json_response(raw_output):
    """Robustly extracts JSON from model output."""
    if "```json" in raw_output:
        start = raw_output.find("```json") + 7
        end = raw_output.rfind("```")
        if end > start:
            raw_output = raw_output[start:end].strip()
    elif "```" in raw_output:
        start = raw_output.find("```") + 3
        end = raw_output.rfind("```")
        if end > start:
            raw_output = raw_output[start:end].strip()
    
    start_idx = raw_output.find('{')
    end_idx = raw_output.rfind('}')
    
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        return raw_output[start_idx:end_idx + 1]
    
    return raw_output

def run(deep_learn_data, topic_path):
    print(f"   🔥 S3 ({MODEL_NAME}): Forging Memory Worksheet...")

    system_prompt = load_prompt()
    context_str = json.dumps(deep_learn_data, indent=2)
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

    user_message = f"""
<topic_name>{deep_learn_data.get('topic_name')}</topic_name>
<deep_learn_content>
{context_str}
</deep_learn_content>

CRITICAL: Output ONLY valid JSON. No markdown, no preamble. Start with {{ and end with }}
IMPORTANT: Always complete the JSON structure with all closing braces.
"""

    try:
        # ========== STREAMING API CALL ==========
        raw_output = ""
        print("   ⏳ Streaming response...")
        
        with client.messages.stream(
            model=MODEL_NAME, 
            max_tokens=48000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            temperature=0.2 
        ) as stream:
            for text in stream.text_stream:
                raw_output += text
        # ========================================
        
        print(f"   📝 Raw output length: {len(raw_output)} chars")
        
        if raw_output.count('{') > raw_output.count('}'):
            print("   ⚠️ WARNING: Output appears truncated")
        
        clean_json = clean_json_response(raw_output)
        forge_data = json.loads(clean_json)

    except json.JSONDecodeError as e:
        print(f"   ❌ JSON Error in S3: {e}")
        debug_file = os.path.join(topic_path, "debug_s3_fail.txt")
        with open(debug_file, "w", encoding="utf-8") as f:
            f.write(f"JSON Parse Error: {e}\n\nRaw output length: {len(raw_output)}\n")
            f.write(f"Open braces: {raw_output.count('{')}, Close braces: {raw_output.count('}')}\n\n")
            f.write("=" * 50 + "\nRAW OUTPUT:\n" + "=" * 50 + "\n")
            f.write(raw_output)
        print(f"   💾 Debug saved to: {debug_file}")
        return None
    except Exception as e:
        print(f"   ❌ S3 Claude Error: {e}")
        return None

    forge_data['base_dir'] = base_dir

    json_path = os.path.join(topic_path, "memory_forge.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(forge_data, f, indent=4)
    print(f"   💾 JSON saved: {json_path}")

    print("   📄 Rendering Memory Forge PDF...")
    try:
        env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        template = env.get_template("memory_forge_template.html")
        rendered_html = template.render(data=forge_data)
        
        pdf_path = os.path.join(topic_path, "Memory_Forge.pdf")
        HTML(string=rendered_html, base_url=topic_path).write_pdf(pdf_path)
        print(f"   ✅ PDF Created: {pdf_path}")
    except Exception as e:
        print(f"   ⚠️ PDF Generation Failed: {e}")
    
    return forge_data