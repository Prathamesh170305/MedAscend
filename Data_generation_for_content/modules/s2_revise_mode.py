import os
import json
import anthropic
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import ANTHROPIC_API_KEY, MODEL_NAME, TEMPLATE_DIR

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's2_revise_mode.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a revision note generator."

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

def repair_truncated_json(raw_json):
    """
    Attempts to repair truncated JSON by closing open structures.
    """
    open_braces = raw_json.count('{')
    close_braces = raw_json.count('}')
    open_brackets = raw_json.count('[')
    close_brackets = raw_json.count(']')
    
    if open_braces == close_braces and open_brackets == close_brackets:
        return raw_json
    
    print(f"   🔧 Attempting JSON repair: {{ {open_braces}/{close_braces} }} [ {open_brackets}/{close_brackets} ]")
    
    repaired = raw_json.rstrip()
    
    # Remove trailing incomplete elements
    while repaired and repaired[-1] in ',: \n\t"':
        repaired = repaired[:-1]
    
    # If we're in the middle of a string, close it
    quote_count = repaired.count('"') - repaired.count('\\"')
    if quote_count % 2 == 1:
        repaired += '"'
    
    # Close arrays and objects
    missing_brackets = open_brackets - close_brackets
    missing_braces = open_braces - close_braces
    
    repaired += ']' * max(0, missing_brackets)
    repaired += '}' * max(0, missing_braces)
    
    return repaired

def run(deep_learn_data, topic_path):
    print(f"   ⚡ S2 ({MODEL_NAME}): Generating Revision Notes...")

    system_prompt = load_prompt()
    
    # ✅ FIX: Truncate deep_learn_data if too large
    context_str = json.dumps(deep_learn_data, indent=2)
    max_context_chars = 80000
    if len(context_str) > max_context_chars:
        print(f"   ⚠️ Deep Learn data too large ({len(context_str)} chars), truncating...")
        essential_data = {
            "header": deep_learn_data.get("header", {}),
            "modules": deep_learn_data.get("modules", [])[:6],
            "numbers_cheat_sheet": deep_learn_data.get("numbers_cheat_sheet", {}),
            "mnemonics_collection": deep_learn_data.get("mnemonics_collection", {}),
            "important_points": deep_learn_data.get("important_points", {}),
            # Backward compat: also check for old trap_alerts key
            "trap_alerts": deep_learn_data.get("trap_alerts", {}),
        }
        context_str = json.dumps(essential_data, indent=2)
    
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    # ✅ FIX: Correct topic name extraction
    topic_name = deep_learn_data.get('header', {}).get('topic_name', 'Unknown Topic')

    user_message = f"""
<topic_name>{topic_name}</topic_name>
<deep_learn_content>
{context_str}
</deep_learn_content>

CRITICAL JSON OUTPUT RULES:
- Output ONLY valid JSON. No markdown, no preamble.
- Start with {{ and end with }}
- COMPLETE THE ENTIRE JSON STRUCTURE - do not truncate!
- The JSON MUST end with proper closing braces }}
"""

    try:
        raw_output = ""
        print("   ⏳ Streaming response...")
        
        with client.messages.stream(
            model=MODEL_NAME, 
            max_tokens=64000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            temperature=0.1 
        ) as stream:
            for text in stream.text_stream:
                raw_output += text
        
        print(f"   📝 Raw output length: {len(raw_output)} chars")
        
        is_truncated = raw_output.count('{') > raw_output.count('}')
        if is_truncated:
            print("   ⚠️ WARNING: Output appears truncated")
        
        clean_json = clean_json_response(raw_output)
        
        # ✅ FIX: Attempt repair if truncated
        if is_truncated:
            clean_json = repair_truncated_json(clean_json)
        
        try:
            revise_data = json.loads(clean_json)
        except json.JSONDecodeError as e:
            print(f"   ⚠️ First parse failed: {e}")
            clean_json = repair_truncated_json(clean_json)
            revise_data = json.loads(clean_json)

    except json.JSONDecodeError as e:
        print(f"   ❌ JSON Error in S2: {e}")
        debug_file = os.path.join(topic_path, "debug_s2_fail.txt")
        with open(debug_file, "w", encoding="utf-8") as f:
            f.write(f"JSON Parse Error: {e}\n\nRaw output length: {len(raw_output)}\n")
            f.write(f"Open braces: {raw_output.count('{')}, Close braces: {raw_output.count('}')}\n")
            f.write(f"Open brackets: {raw_output.count('[')}, Close brackets: {raw_output.count(']')}\n\n")
            f.write("=" * 50 + "\nRAW OUTPUT:\n" + "=" * 50 + "\n")
            f.write(raw_output)
            f.write("\n\n" + "=" * 50 + "\nCLEANED JSON:\n" + "=" * 50 + "\n")
            f.write(clean_json)
        print(f"   💾 Debug saved to: {debug_file}")
        return None
    except Exception as e:
        print(f"   ❌ S2 Claude Error: {e}")
        import traceback
        traceback.print_exc()
        return None

    revise_data['base_dir'] = base_dir

    json_path = os.path.join(topic_path, "revise_data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(revise_data, f, indent=4)
    print(f"   💾 JSON saved: {json_path}")
        
    if 'qa_list' in revise_data:
        with open(os.path.join(topic_path, "revise_mcqs.json"), "w", encoding="utf-8") as f:
            json.dump(revise_data['qa_list'], f, indent=4)

    print("   📄 Rendering Revise Mode PDF...")
    try:
        env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        template = env.get_template("revise_mode_template.html")
        rendered_html = template.render(data=revise_data)
        
        pdf_path = os.path.join(topic_path, "Revise_Mode.pdf")
        HTML(string=rendered_html, base_url=topic_path).write_pdf(pdf_path)
        print(f"   ✅ PDF Created: {pdf_path}")
    except Exception as e:
        print(f"   ⚠️ PDF Generation Failed: {e}")
        import traceback
        traceback.print_exc()
    
    return revise_data