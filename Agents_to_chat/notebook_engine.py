import os
import json
import chromadb
from pypdf import PdfReader
from groq import Groq
from dotenv import load_dotenv

# --- LOAD API KEY ---
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    # Fallback to Agents folder
    current_dir = os.path.dirname(os.path.abspath(__file__))
    agent_env_path = os.path.join(current_dir, '..', 'Agents', '.env')
    load_dotenv(agent_env_path)
    api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key=api_key)
MODEL_ID = "llama-3.1-8b-instant" # Fast model for interactive chat

# --- IN-MEMORY DATABASE ---
# This client resets every time you restart the app. Perfect for temp uploads.
chroma_client = chromadb.Client() 
collection_name = "temp_notebook_data"

def process_pdf(uploaded_file):
    """
    Reads PDF, chunks text, and stores in temporary RAM database.
    """
    try:
        # 1. Reset Collection (Delete old data if exists)
        try:
            chroma_client.delete_collection(collection_name)
        except:
            pass
        
        collection = chroma_client.create_collection(name=collection_name)
        
        # 2. Extract Text
        reader = PdfReader(uploaded_file)
        text_chunks = []
        metadatas = []
        ids = []
        
        full_text = ""
        print("   [Notebook] Processing PDF pages...")
        
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                # Basic chunking (per page is usually fine for study notes)
                full_text += text
                # We split page into smaller chunks if it's huge, but per-page is usually safe
                text_chunks.append(text)
                metadatas.append({"page": i+1})
                ids.append(f"page_{i}")

        if not text_chunks:
            return False, "Could not extract text. Is the PDF scanned?"

        # 3. Embed into Chroma (In-Memory)
        # Chroma uses default embedding model (all-MiniLM-L6-v2) automatically
        collection.add(
            documents=text_chunks,
            metadatas=metadatas,
            ids=ids
        )
        
        return True, f"Successfully processed {len(text_chunks)} pages."

    except Exception as e:
        return False, str(e)

def query_notebook(user_query):
    """
    Searches the temporary PDF data.
    """
    try:
        collection = chroma_client.get_collection(name=collection_name)
        results = collection.query(
            query_texts=[user_query],
            n_results=5 # Get top 5 relevant pages
        )
        return results['documents'][0], results['metadatas'][0]
    except:
        return [], []

def chat_with_pdf(history, user_query):
    """
    RAG Chat function specific to the PDF.
    """
    docs, metas = query_notebook(user_query)
    
    if not docs:
        return "I couldn't find relevant info in the uploaded PDF."

    # Build Context
    context = "\n".join([f"[Page {m['page']}] {d}" for d, m in zip(docs, metas)])
    
    system_prompt = """
    You are a helpful Study Assistant analyzing the user's uploaded document.
    Answer the query STRICTLY based on the provided PDF Context.
    Quote the Page Number if possible.
    """
    
    messages = [{"role": "system", "content": system_prompt}]
    # Add history (simple version)
    for msg in history[-4:]: # Keep last 4 turns
        messages.append(msg)
    
    messages.append({"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {user_query}"})

    response = client.chat.completions.create(
        messages=messages,
        model="llama-3.3-70b-versatile", # Smart model for answering
        temperature=0.3
    )
    return response.choices[0].message.content

# --- REUSING MIND MAP LOGIC ---
def generate_notebook_mindmap(topic):
    docs, metas = query_notebook(topic)
    if not docs: return "graph TD\nError[No Data Found in PDF]"
    
    context = "\n".join(docs[:5])
    
    # We ask for JSON format directly (since we know that works best)
    sys_prompt = """
    Analyze the text and create a Mermaid.js Mindmap structure in JSON.
    Format: {"nodes": [{"id": "X", "label": "Y"}], "edges": [{"from": "X", "to": "Z"}]}
    """
    
    try:
        resp = client.chat.completions.create(
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"CONTEXT:\n{context}\n\nTOPIC: {topic}"}
            ],
            model=MODEL_ID,
            response_format={"type": "json_object"}
        )
        data = json.loads(resp.choices[0].message.content)
        if "diagram" in data: data = data["diagram"]
        
        # Convert to Mermaid String
        lines = ["graph TD"]
        for n in data.get("nodes", []):
            label = n['label'].replace("(", "").replace(")", "").replace('"', '')
            lines.append(f'    {n["id"].replace(" ", "_")}["{label}"]')
        for e in data.get("edges", []):
            lines.append(f'    {e["from"].replace(" ", "_")} --> {e["to"].replace(" ", "_")}')
            
        return "\n".join(lines)
    except Exception as e:
        return f"graph TD\nError[{str(e)}]"