import os
import json
import anthropic
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import ANTHROPIC_API_KEY, MODEL_NAME, TEMPLATE_DIR

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's4_exam_intel.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are an exam intelligence analyst."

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
    print(f"   📊 S4 ({MODEL_NAME}): Running Exam Intelligence v8.0...")

    system_prompt = load_prompt()
    
    # ✅ FIX: Truncate deep_learn_data if too large
    context_str = json.dumps(deep_learn_data, indent=2)
    max_context_chars = 80000  # Limit input context
    if len(context_str) > max_context_chars:
        print(f"   ⚠️ Deep Learn data too large ({len(context_str)} chars), truncating...")
        # Keep essential sections only
        essential_data = {
            "header": deep_learn_data.get("header", {}),
            "modules": deep_learn_data.get("modules", [])[:6],  # First 6 modules
            "numbers_cheat_sheet": deep_learn_data.get("numbers_cheat_sheet", {}),
            "mnemonics_collection": deep_learn_data.get("mnemonics_collection", {}),
            "trap_alerts": deep_learn_data.get("trap_alerts", {}),
        }
        context_str = json.dumps(essential_data, indent=2)
    
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    topic_name = deep_learn_data.get('header', {}).get('topic_name', 'Unknown Topic')

    user_message = f"""
<topic_name>
{topic_name}
</topic_name>

<deep_learn_content>
{context_str}
</deep_learn_content>

INSTRUCTIONS:
Execute EXAM INTELLIGENCE v8.0.
Analyze the content above. Identify high-yield patterns, keywords, and traps.
Output valid JSON matching the schema provided in the system prompt.

CRITICAL JSON OUTPUT RULES:
- Output ONLY valid JSON. No markdown, no preamble.
- Start with {{ and end with }}
- COMPLETE THE ENTIRE JSON STRUCTURE - do not truncate!
- If approaching token limits, prioritize completing these sections IN ORDER:
  1. header, navigation
  2. intel_1 (yield analysis)
  3. intel_2 (question types)
  4. intel_3 (minimum 5 PYQs - complete each fully)
  5. intel_4 (minimum 15 keywords)
  6. intel_5 (minimum 5 traps)
  7. intel_6 (minimum 10 facts)
  8. intel_7, intel_8 (superlatives, numbers)
  9. intel_9 (minimum 2 patterns with 2 examples each)
  10. intel_15 (last minute recall)
  11. verification_checklist
- The JSON MUST end with proper closing braces }}
"""

    try:
        raw_output = ""
        print("   ⏳ Streaming response...")
        
        with client.messages.stream(
            model=MODEL_NAME, 
            max_tokens=64000,  # ✅ FIX: Increased from 16000 to 64000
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
            intel_data = json.loads(clean_json)
        except json.JSONDecodeError as e:
            print(f"   ⚠️ First parse failed: {e}")
            clean_json = repair_truncated_json(clean_json)
            intel_data = json.loads(clean_json)

    except json.JSONDecodeError as e:
        print(f"   ❌ JSON Error in S4: {e}")
        debug_file = os.path.join(topic_path, "debug_s4_fail.txt")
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
        print(f"   ❌ S4 Claude Error: {e}")
        import traceback
        traceback.print_exc()
        return None

    intel_data['base_dir'] = base_dir

    json_path = os.path.join(topic_path, "exam_intel.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(intel_data, f, indent=4)
    print(f"   💾 Saved Intel Data: {json_path}")

    print("   📄 Rendering Exam Intel PDF...")
    try:
        env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        template = env.get_template("exam_intel_template.html")
        rendered_html = template.render(data=intel_data)
        
        pdf_path = os.path.join(topic_path, "Exam_Intelligence.pdf")
        HTML(string=rendered_html, base_url=topic_path).write_pdf(pdf_path)
        print(f"   ✅ PDF Created: {pdf_path}")
    except Exception as e:
        print(f"   ⚠️ PDF Generation Failed: {e}")
        import traceback
        traceback.print_exc()
    
    return intel_data