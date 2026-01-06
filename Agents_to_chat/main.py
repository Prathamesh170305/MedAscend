from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from brain import master_agent
from typing import Optional
import uvicorn

app = FastAPI()

class ChatRequest(BaseModel):
    query: str
    subject: Optional[str] = None # Can be "Anatomy" or null

@app.get("/")
def home():
    return {"status": "NeetPG AI is Online (Gemini Powered)"}

@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    try:
        response = master_agent(request.query, request.subject)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)