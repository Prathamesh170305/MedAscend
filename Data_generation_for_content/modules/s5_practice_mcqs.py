import os
import json
import anthropic
from config import ANTHROPIC_API_KEY, MODEL_NAME

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', 'prompts', 's5_mcq_mode.txt')

def load_prompt():
    if os.path.exists(PROMPT_PATH):
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a medical MCQ generator."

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
    print(f"   🎯 S5 ({MODEL_NAME}): Creating 40-50 MCQs...")

    system_prompt = load_prompt()
    
    # ✅ FIX: Truncate deep_learn_data if too large
    context_str = json.dumps(deep_learn_data, indent=2)
    max_context_chars = 70000  # Limit input context
    if len(context_str) > max_context_chars:
        print(f"   ⚠️ Deep Learn data too large ({len(context_str)} chars), truncating...")
        # Keep essential sections only
        essential_data = {
            "header": deep_learn_data.get("header", {}),
            "modules": deep_learn_data.get("modules", [])[:5],  # First 5 modules
            "numbers_cheat_sheet": deep_learn_data.get("numbers_cheat_sheet", {}),
            "mnemonics_collection": deep_learn_data.get("mnemonics_collection", {}),
            "trap_alerts": deep_learn_data.get("trap_alerts", {}),
        }
        context_str = json.dumps(essential_data, indent=2)
    
    # ✅ FIX: Correct topic name extraction
    topic_name = deep_learn_data.get('header', {}).get('topic_name', 'Unknown Topic')

    user_message = f"""
<topic_name>{topic_name}</topic_name>
<deep_learn_content>
{context_str}
</deep_learn_content>

INSTRUCTIONS:
Generate 40-50 high-quality MCQs based STRICTLY on the content provided above.

CRITICAL JSON OUTPUT RULES:
- Output ONLY valid JSON. No markdown, no preamble.
- Start with {{ and end with }}
- COMPLETE THE ENTIRE JSON STRUCTURE - do not truncate!
- If approaching token limits, prioritize:
  1. header + distribution_summary
  2. questions array (minimum 30 complete MCQs - each with stem, options, correct_answer)
  3. answer_key
  4. explanations array (minimum 30 complete explanations)
  5. concept_coverage_verification
  6. coverage_summary
  7. verification_checklist
- Each MCQ MUST have complete options array with A, B, C, D
- Each explanation MUST have why_correct and why_wrong for all options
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
            temperature=0.3  # ✅ FIX: Slightly lower for more consistent output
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
            mcq_data = json.loads(clean_json)
        except json.JSONDecodeError as e:
            print(f"   ⚠️ First parse failed: {e}")
            clean_json = repair_truncated_json(clean_json)
            mcq_data = json.loads(clean_json)

    except json.JSONDecodeError as e:
        print(f"   ❌ JSON Error in S5: {e}")
        debug_file = os.path.join(topic_path, "debug_s5_fail.txt")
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
        print(f"   ❌ S5 Claude Error: {e}")
        import traceback
        traceback.print_exc()
        return None

    # ✅ Validate MCQ count
    questions = mcq_data.get('questions', [])
    print(f"   📊 Generated {len(questions)} MCQs")
    
    if len(questions) < 30:
        print(f"   ⚠️ WARNING: Only {len(questions)} MCQs generated (target: 40-50)")

    output_file = os.path.join(topic_path, "mcqs.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(mcq_data, f, indent=4)
        
    print(f"   ✅ MCQs Saved: {output_file}")
        
    return mcq_data