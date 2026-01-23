import sys
import os
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn
import base64
import io
from dotenv import load_dotenv

# --- 1. SETUP PATHS ---
root_dir = os.path.dirname(os.path.abspath(__file__))

# A. Agents Path
agents_path = os.path.join(root_dir, 'Agents_to_chat')
sys.path.append(agents_path)
load_dotenv(os.path.join(agents_path, '.env'))

# B. Deep Mode Path
deep_mode_path = os.path.join(root_dir, 'data_for_content', 'deep_mode')
sys.path.append(deep_mode_path)

# C. Revise Path
revise_path = os.path.join(root_dir, 'data_for_content', 'revise')
sys.path.append(revise_path)

# D. Case Exchange Path
case_path = os.path.join(root_dir, 'Case_Exchange')
sys.path.append(case_path)

# E. Flashcards Path
flashcard_path = os.path.join(root_dir, 'Flashcard_generator')
sys.path.append(flashcard_path)

# F. MindMap System Path
mindmap_path = os.path.join(root_dir, 'MindMap_System')
sys.path.append(mindmap_path)

# G. Patient Simulator Path
simulator_path = os.path.join(root_dir, 'Patient_Simulator')
sys.path.append(simulator_path)

# H. Quiz Generation Path <--- NEW
quiz_path = os.path.join(root_dir, 'Quiz_generator')
sys.path.append(quiz_path)

# --- 2. IMPORT MODULES ---
print("🔌 Connecting to Modules...")

# 1. Chat & Vision & Notebook
try:
    from brain import master_agent, analyze_medical_image
    from notebook_engine import process_pdf, chat_with_pdf, generate_notebook_mindmap
    print("   ✅ Chat & Notebook Agents: Connected")
except ImportError as e:
    print(f"   ⚠️ Agents Error: {e}")
    def master_agent(*args): return {"answer": "Error"}
    def analyze_medical_image(*args): return "Error"
    def process_pdf(*args): return False, "Error"
    def chat_with_pdf(*args): return "Error"
    def generate_notebook_mindmap(*args): return "Error"

# 2. Big Picture
try:
    from big_picture_api import get_roadmap_logic
    print("   ✅ Big Picture: Connected")
except ImportError:
    print("   ⚠️ Big Picture: Missing")
    def get_roadmap_logic(*args): return {"error": "Module Missing"}

# 3. The Data
try:
    from the_data_logic import generate_the_data_section
    print("   ✅ The Data Section: Connected")
except ImportError as e:
    print(f"   ❌ The Data Section Error: {e}")
    def generate_the_data_section(*args): return "Module Missing"

# 4. Integration
try:
    from integration_logic import generate_integration_section
    print("   ✅ Integration Section: Connected")
except ImportError as e:
    print(f"   ❌ Integration Section Error: {e}")
    def generate_integration_section(*args): return {"error": "Module Missing"}

# 5. Revise
try:
    from one_page_logic import generate_one_page_revision
    print("   ✅ Revise Section: Connected")
except ImportError as e:
    print(f"   ❌ Revise Section Error: {e}")
    def generate_one_page_revision(*args): return {"error": "Module Missing"}

# 6. Case Exchange
try:
    from case_engine import generate_case
    print("   ✅ Case Exchange: Connected")
except ImportError as e:
    print(f"   ❌ Case Exchange Error: {e}")
    def generate_case(*args): return {"error": "Module Missing"}

# 7. Flashcards
try:
    from flashcard_engine import generate_flashcards
    print("   ✅ Flashcards: Connected")
except ImportError as e:
    print(f"   ❌ Flashcards Error: {e}")
    def generate_flashcards(*args): return {"error": "Module Missing"}

# 8. MindMap System
try:
    from mindmap_engine import generate_mindmap_code
    print("   ✅ MindMap System: Connected")
except ImportError as e:
    print(f"   ❌ MindMap System Error: {e}")
    def generate_mindmap_code(*args): return {"error": "Module Missing"}

# 9. Patient Simulator
try:
    from simulator_engine import generate_patient_profile, chat_as_patient, evaluate_doctor
    print("   ✅ Patient Simulator: Connected")
except ImportError as e:
    print(f"   ❌ Patient Simulator Error: {e}")
    def generate_patient_profile(*args): return {"error": "Module Missing"}
    def chat_as_patient(*args): return "Error"
    def evaluate_doctor(*args): return "Error"

# 10. Quiz Generation <--- NEW
try:
    from quiz_engine import generate_quiz_data, generate_major_test
    print("   ✅ Quiz Generation: Connected")
except ImportError as e:
    print(f"   ❌ Quiz Generation Error: {e}")
    def generate_quiz_data(*args): return {"error": "Module Missing"}
    def generate_major_test(*args): return {"error": "Module Missing"}


# --- 3. API APP ---
app = FastAPI(title="MedAscend Root API")

# --- DATA MODELS ---
class ChatRequest(BaseModel):
    query: str
    subject: Optional[str] = "Medicine"
    image_base64: Optional[str] = None

class ContentRequest(BaseModel):
    subject: str
    subtopic: str

class FlashcardRequest(BaseModel):
    subject: str
    topic: str
    num_cards: Optional[int] = 5

class MindMapSystemRequest(BaseModel):
    subject: str
    topic: str
    map_type: Optional[str] = "Algorithm"

class NotebookChatRequest(BaseModel):
    query: str
    history: Optional[List[Dict[str, str]]] = []

class NotebookMapRequest(BaseModel):
    topic: str

class SimChatRequest(BaseModel):
    history: List[Dict[str, str]]
    patient_profile: Dict[str, Any]
    user_input: str

class SimEvalRequest(BaseModel):
    history: List[Dict[str, str]]
    patient_profile: Dict[str, Any]

# Models for Quiz
class QuizRequest(BaseModel):
    subject: str
    topic: str
    num_questions: Optional[int] = 5

class MajorTestRequest(BaseModel):
    subjects: List[str]
    total_questions: Optional[int] = 20

# --- ENDPOINTS ---

@app.get("/")
def home():
    return {
        "status": "Online", 
        "modules": ["Chat", "Vision", "Notebook", "Big Picture", "The Data", "Integration", "Revise", "Case Exchange", "Flashcards", "MindMap", "Simulator", "Quiz"]
    }

# 1. Chat & Vision
@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    if request.image_base64:
        try:
            img_bytes = base64.b64decode(request.image_base64)
            return {"answer": analyze_medical_image(img_bytes, request.query), "mode": "vision"}
        except Exception as e:
             raise HTTPException(status_code=400, detail=str(e))
    return master_agent(request.query, request.subject)

# 2. Notebook: Upload PDF
@app.post("/notebook/upload")
async def upload_notebook(file: UploadFile = File(...)):
    try:
        content = await file.read()
        file_obj = io.BytesIO(content)
        success, message = process_pdf(file_obj)
        if success:
            return {"status": "success", "message": message}
        else:
            raise HTTPException(status_code=400, detail=message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 3. Notebook: Chat
@app.post("/notebook/chat")
def notebook_chat_endpoint(request: NotebookChatRequest):
    return {"answer": chat_with_pdf(request.history, request.query)}

# 4. Notebook: Mindmap
@app.post("/notebook/mindmap")
def notebook_map_endpoint(request: NotebookMapRequest):
    return {"mermaid_code": generate_notebook_mindmap(request.topic)}

# 5. Deep Mode: Big Picture
@app.post("/deep/big-picture")
def roadmap_endpoint(request: ContentRequest):
    return get_roadmap_logic(request.subject, request.subtopic)

# 6. Deep Mode: The Data
@app.post("/deep/data")
def the_data_endpoint(request: ContentRequest):
    try:
        return generate_the_data_section(request.subject, request.subtopic)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 7. Deep Mode: Integration
@app.post("/deep/integration")
def integration_endpoint(request: ContentRequest):
    try:
        return generate_integration_section(request.subject, request.subtopic)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 8. Revise Mode: One Page Visual
@app.post("/revise/one-page-visual")
def revision_visual_endpoint(request: ContentRequest):
    try:
        return generate_one_page_revision(request.subject, request.subtopic)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 9. Case Exchange: Generate
@app.post("/case/generate")
def case_generate_endpoint():
    try:
        return generate_case()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 10. Flashcards: Generate
@app.post("/flashcards/generate")
def flashcards_endpoint(request: FlashcardRequest):
    try:
        return generate_flashcards(request.subject, request.topic, request.num_cards)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 11. MindMap System: Generate
@app.post("/mindmap/generate")
def mindmap_endpoint(request: MindMapSystemRequest):
    try:
        return generate_mindmap_code(request.subject, request.topic, request.map_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 12. Simulator: Spawn Patient
@app.get("/simulator/spawn")
def sim_spawn_endpoint():
    try:
        return generate_patient_profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 13. Simulator: Chat
@app.post("/simulator/chat")
def sim_chat_endpoint(request: SimChatRequest):
    try:
        response_text = chat_as_patient(request.history, request.patient_profile, request.user_input)
        return {"response": response_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 14. Simulator: Evaluate
@app.post("/simulator/evaluate")
def sim_eval_endpoint(request: SimEvalRequest):
    try:
        feedback = evaluate_doctor(request.history, request.patient_profile)
        return {"feedback": feedback}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 15. Quiz: Mini-Quiz (Topic Specific) <--- NEW
@app.post("/quiz/mini")
def quiz_mini_endpoint(request: QuizRequest):
    try:
        return generate_quiz_data(request.subject, request.topic, request.num_questions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 16. Quiz: Major Test (Multi-Subject) <--- NEW
@app.post("/quiz/major")
def quiz_major_endpoint(request: MajorTestRequest):
    try:
        # Note: Progress callback is hard to do in REST API, so we skip it here.
        # It will return the full JSON when done.
        return generate_major_test(request.subjects, request.total_questions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)