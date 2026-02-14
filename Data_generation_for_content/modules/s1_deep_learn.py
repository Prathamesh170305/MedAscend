import os
import json
import subprocess
import markdown
import anthropic
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import ANTHROPIC_API_KEY, MODEL_NAME, TEMPLATE_DIR

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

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
        subprocess.run(["mmdc", "-i", temp_mmd, "-o", output_png, "-b", "transparent"], check=True, shell=True)
        return output_png
    except Exception as e:
        print(f"   ⚠️ Diagram Error: {e}")
        return None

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
    # Count brackets
    open_braces = raw_json.count('{')
    close_braces = raw_json.count('}')
    open_brackets = raw_json.count('[')
    close_brackets = raw_json.count(']')
    
    if open_braces == close_braces and open_brackets == close_brackets:
        return raw_json  # Already balanced
    
    print(f"   🔧 Attempting JSON repair: {{ {open_braces}/{close_braces} }} [ {open_brackets}/{close_brackets} ]")
    
    # Find the last valid position
    repaired = raw_json.rstrip()
    
    # Remove trailing incomplete elements
    while repaired and repaired[-1] in ',: \n\t"':
        repaired = repaired[:-1]
    
    # If we're in the middle of a string, close it
    quote_count = repaired.count('"') - repaired.count('\\"')
    if quote_count % 2 == 1:
        repaired += '"'
    
    # Close arrays and objects in reverse order they were opened
    # Simple heuristic: close all open structures
    missing_brackets = open_brackets - close_brackets
    missing_braces = open_braces - close_braces
    
    # Add closing brackets first (usually inner), then braces (usually outer)
    repaired += ']' * max(0, missing_brackets)
    repaired += '}' * max(0, missing_braces)
    
    return repaired

def run(topic_name, raw_textbook, raw_marrow, topic_path, diagrams_path):
    
    print(f"   🧠 S1 ({MODEL_NAME}): Processing Textbook ({len(raw_textbook)} chars) + Marrow ({len(raw_marrow)} chars)...")

    system_prompt = load_prompt()
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

    # ✅ FIX #1: Reduce input size more aggressively
    max_input_chars = 90000  # Changed from 120000
    if len(raw_textbook) > max_input_chars:
        print(f"   ⚠️ Textbook too large ({len(raw_textbook)} chars), truncating to {max_input_chars}...")
        raw_textbook = raw_textbook[:max_input_chars] + "\n\n[CONTENT TRUNCATED - Focus on key exam-relevant facts from above]"

    user_message = f"""
TOPIC: {topic_name}

---------------------------------------------------------------
🔴 INPUT 1: TEXTBOOK CONTENT (PRIMARY SOURCE - ABSOLUTE TRUTH)
---------------------------------------------------------------
{raw_textbook}

---------------------------------------------------------------
🔵 INPUT 2: MARROW/COACHING NOTES (SECONDARY - STYLE REFERENCE ONLY)
---------------------------------------------------------------
{raw_marrow}

INSTRUCTIONS:
1. Extract ALL facts, numbers, and definitions from INPUT 1 (Textbook).
2. Use INPUT 2 (Marrow) ONLY to understand which points are high-yield and how to structure tables/mnemonics.
3. If there is a factual conflict, INPUT 1 WINS.

CRITICAL JSON OUTPUT RULES:
- Output ONLY valid JSON. No markdown, no preamble.
- Start with {{ and end with }}
- COMPLETE THE ENTIRE JSON STRUCTURE - do not truncate!
- If approaching limits, prioritize: header → modules (core content) → numbers_cheat_sheet → mnemonics_collection → trap_alerts → completeness_checklist
- The JSON MUST end with a properly closed }} bracket.
"""

    try:
        # ========== STREAMING API CALL ==========
        raw_output = ""
        print("   ⏳ Streaming response...")
        
        with client.messages.stream(
            model=MODEL_NAME, 
            max_tokens=64000,  # ✅ FIX #2: Increased from 16000 to 48000
            system=system_prompt, 
            messages=[{"role": "user", "content": user_message}],
            temperature=0.1 
        ) as stream:
            for text in stream.text_stream:
                raw_output += text
        # ========================================
        
        print(f"   📝 Raw output length: {len(raw_output)} chars")
        
        # Check for truncation
        is_truncated = raw_output.count('{') > raw_output.count('}')
        if is_truncated:
            print("   ⚠️ WARNING: Output appears truncated")
        
        clean_json = clean_json_response(raw_output)
        
        # ✅ FIX #3: Attempt repair if truncated
        if is_truncated:
            clean_json = repair_truncated_json(clean_json)
        
        try:
            data = json.loads(clean_json)
        except json.JSONDecodeError as e:
            print(f"   ⚠️ First parse failed: {e}")
            # Try more aggressive repair
            clean_json = repair_truncated_json(clean_json)
            data = json.loads(clean_json)
        
    except json.JSONDecodeError as e:
        print(f"   ❌ JSON Error: {e}")
        debug_file = os.path.join(topic_path, "debug_s1_fail.txt")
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
        print(f"   ❌ Claude API Error: {e}")
        return None

    print("   ⚙️ Processing Visuals...")
    if 'modules' in data:
        for mod_idx, module in enumerate(data.get('modules', [])):
            for sec_idx, section in enumerate(module.get('sections', [])):
                if section.get('type') == 'mechanism_flowchart':
                    content = section.get('content', {})
                    if content.get('mermaid_code'):
                        diag_id = content.get('flowchart_id', f"mech_{mod_idx}_{sec_idx}")
                        path = generate_diagram(content['mermaid_code'], diag_id, diagrams_path)
                        if path:
                            content['image_path'] = path
                elif section.get('type') == 'timeline':
                    content = section.get('content', {})
                    if content.get('mermaid_code'):
                        diag_id = content.get('timeline_id', f"timeline_{mod_idx}_{sec_idx}")
                        path = generate_diagram(content['mermaid_code'], diag_id, diagrams_path)
                        if path:
                            content['image_path'] = path

    data['base_dir'] = base_dir

    json_path = os.path.join(topic_path, "deep_learn_data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    print(f"   💾 JSON saved: {json_path}")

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
        import traceback
        traceback.print_exc()
    
    return data