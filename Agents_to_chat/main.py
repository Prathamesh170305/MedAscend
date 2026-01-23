from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from brain import master_agent, analyze_medical_image
from typing import Optional
import base64
import uvicorn

app = FastAPI()

class ChatRequest(BaseModel):
    query: str
    subject: Optional[str] = None
    image_base64: Optional[str] = None # New Field for Image Data

@app.get("/")
def home():
    return {"status": "NeetPG AI is Online (Vision + RAG Enabled)"}

@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    try:
        # 1. If Image is provided, use Vision Model
        if request.image_base64:
            try:
                # Decode base64 string back to bytes for the brain function
                image_bytes = base64.b64decode(request.image_base64)
                response_text = analyze_medical_image(image_bytes, request.query)
                return {
                    "answer": response_text,
                    "mode": "vision"
                }
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid Image Data: {str(e)}")

        # 2. Otherwise, use Standard RAG
        else:
            response = master_agent(request.query, request.subject)
            response["mode"] = "text_rag"
            return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)