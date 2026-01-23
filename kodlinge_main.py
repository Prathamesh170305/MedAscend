import json
import re
from fastapi import FastAPI
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- INITIALIZE MODEL (UPDATED) ---
# We use ChatOpenAI which supports 'json_object' mode natively.
# This guarantees the output is always valid JSON and doesn't get cut off.
model = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    max_retries=2,
    model_kwargs={"response_format": {"type": "json_object"}}
)

app = FastAPI()

# --- ROBUST PARSER FUNCTION ---
def parse_response(response):
    """
    Cleans and parses the LLM response.
    Handles AIMessage objects and ensures clean JSON extraction.
    """
    # 1. Extract text content from LangChain AIMessage object
    if hasattr(response, 'content'):
        text = response.content.strip()
    else:
        text = str(response).strip()

    # 2. Attempt Direct Parsing (Strict Mode usually works perfectly)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass # If strict mode failed (rare), fall back to cleanup logic

    # 3. Cleanup: Remove Markdown Code Blocks (```json ... ```)
    match = re.search(r"```json\s*(.*?)```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    
    # 4. Fallback: Find the first { and last }
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            text = text[start : end + 1]

    # 5. Final Parse Attempt
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "error": "Failed to parse JSON", 
            "raw_text": text 
        }

# --- ENDPOINTS ---

@app.get("/")
def index():
    return {"message": "Mediasceld FastAPI"}

@app.get("/deep/hook")
def hook(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert teaching a PG student. 
    Topic: {sub_topic}.
    Task: Provide points to create interest, show clinical relevance, and state learning outcomes.
    
    OUTPUT JSON FORMAT:
    {{
        "create_interest": ["point 1", "point 2"],
        "clinical_relevance": ["point 1", "point 2"],
        "learning_outcomes": ["point 1", "point 2"]
    }}
    
    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)

@app.get("/deep/core")
def core(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert teaching a PG student.
    Topic: {sub_topic}.
    Task: Explain the topic in detailed blocks.
    
    OUTPUT JSON FORMAT:
    {{
        "blocks": [
            {{
                "block_title": "Title Here",
                "block_content": "Detailed markdown explanation..."
            }}
        ]
    }}
    
    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)

@app.get("/deep/memory-lock")
def memory_lock(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert. 
    Topic: {sub_topic}.
    Task: Create mnemonics and memory tricks.
    
    OUTPUT JSON FORMAT:
    {{
        "mnemonic": "THE WORD",
        "full_form": "Expansion of the mnemonic",
        "patterns": ["Pattern 1", "Pattern 2"],
        "tricks": ["Trick 1", "Trick 2"]
    }}
    
    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)

@app.get("/revise/summary")
def summary(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert. 
    Topic: {sub_topic}.
    Task: Summarize in bullet points.
    
    OUTPUT JSON FORMAT:
    {{
        "summary_points": ["bullet 1", "bullet 2", "bullet 3"]
    }}
    
    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)

@app.get("/revise/self-test")
def self_test(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert. 
    Topic: {sub_topic}.
    Task: Create 5 self-test questions.
    
    OUTPUT JSON FORMAT:
    {{
        "questions": [
            {{
                "id": 1,
                "question": "Question text?",
                "answer": "Answer text"
            }}
        ]
    }}
    
    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)

@app.get("/revise/confusion-killer")
def confusion_killer(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert. 
    Topic: {sub_topic}.
    Task: Clarify commonly confused topics.
    
    OUTPUT JSON FORMAT:
    {{
        "confusions": [
            {{
                "concept": "Concept A",
                "confused_with": "Concept B",
                "clarification": "Detailed difference..."
            }}
        ]
    }}
    
    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)

@app.get("/revise/trap-questions")
def trap_questions(sub_topic: str):
    SYSTEM_PROMPT = f"""You are a medical expert teaching a PG student.
    Topic: {sub_topic}.
    Task: Create 5 "Trap Questions" where students commonly make mistakes.

    OUTPUT JSON FORMAT:
    {{
      "trap_questions": [
        {{
          "id": 1,
          "question": "Tricky question text...",
          "traps": "Explanation of the common misconception...",
          "answer": "The correct answer and reason..."
        }}
      ]
    }}

    IMPORTANT: You MUST return valid JSON.
    """
    response = model.invoke(SYSTEM_PROMPT)
    return parse_response(response)