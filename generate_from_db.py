import os
import sys
import json
import re
import pdfkit
from jinja2 import Template
from dotenv import load_dotenv

# LangChain Imports
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage

# --- CONFIGURATION ---
load_dotenv()
DB_PERSIST_DIR = "Data_Extraction/chroma_db_storage"
# POINT THIS TO YOUR WKHTMLTOPDF PATH
PATH_TO_WKHTMLTOPDF = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"

# ==============================================================================
# 1. THE "INFOGRAPHIC" CSS TEMPLATE
# ==============================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&family=Merriweather:ital,wght@0,300;0,700;1,400&display=swap');
        
        body { font-family: 'Inter', sans-serif; color: #1e293b; margin: 0; padding: 0; background: #ffffff; }
        
        /* COVER PAGE */
        .cover-page {
            height: 1000px; 
            background: linear-gradient(135deg, #0f172a 0%, #1e40af 100%);
            color: white;
            display: flex;
            flex-direction: column;
            justify-content: center;
            padding: 60px;
            page-break-after: always;
        }
        .cover-title { font-family: 'Merriweather', serif; font-size: 3.5em; font-weight: 900; line-height: 1.1; margin-bottom: 20px; text-transform: uppercase; }
        .cover-meta { font-size: 1.4em; color: #93c5fd; margin-bottom: 40px; font-weight: 300; border-left: 5px solid #3b82f6; padding-left: 20px; }
        .cover-badge { background: #fbbf24; color: #78350f; padding: 5px 15px; border-radius: 20px; font-weight: bold; font-size: 0.6em; vertical-align: middle; margin-left: 15px; }
        
        .container { padding: 40px 50px; max-width: 900px; margin: 0 auto; }

        /* HEADERS */
        h2 {
            font-family: 'Merriweather', serif;
            color: #0f172a;
            font-size: 2.0em;
            border-bottom: 4px solid #3b82f6;
            padding-bottom: 15px;
            margin-top: 60px;
            margin-bottom: 30px;
            page-break-after: avoid;
        }
        h3 {
            color: #2563eb;
            font-size: 1.4em;
            margin-top: 40px;
            margin-bottom: 20px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 1px;
            page-break-after: avoid;
            background: #eff6ff;
            padding: 10px 15px;
            border-radius: 6px;
            display: inline-block;
        }

        /* CLINICAL SCENARIO */
        .case-card {
            background: #fff1f2;
            border: 2px solid #fecdd3;
            border-left: 8px solid #e11d48;
            border-radius: 12px;
            padding: 30px;
            margin: 40px 0;
            box-shadow: 0 4px 10px rgba(0,0,0,0.05);
            page-break-inside: avoid;
        }
        .case-header { color: #9f1239; font-weight: 900; letter-spacing: 1px; text-transform: uppercase; margin-bottom: 15px; font-size: 1.1em; display: flex; align-items: center; }
        .case-body { font-family: 'Merriweather', serif; font-size: 1.2em; color: #881337; line-height: 1.6; font-style: italic; }
        .case-findings { margin-top: 20px; padding-top: 20px; border-top: 1px dashed #e11d48; }
        .finding-tag { background: white; color: #be123c; padding: 5px 12px; border-radius: 20px; font-size: 0.9em; margin-right: 8px; font-weight: bold; border: 1px solid #fda4af; display:inline-block; margin-bottom:5px; }

        /* DEFINITION BOX */
        .def-box {
            background: #eff6ff;
            border: 1px solid #bfdbfe;
            border-left: 6px solid #2563eb;
            padding: 25px;
            margin: 30px 0;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            page-break-inside: avoid;
        }
        .def-title { color: #1e40af; font-weight: 800; text-transform: uppercase; font-size: 0.9em; margin-bottom: 10px; display: block; }
        .def-content { font-size: 1.3em; color: #1e3a8a; font-weight: 500; line-height: 1.5; }

        /* VISUAL LISTS (The Paragraph Killer) */
        .concept-grid { display: grid; grid-template-columns: 1fr; gap: 15px; margin: 20px 0; }
        .concept-card {
            background: white;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 20px;
            display: flex;
            align-items: flex-start;
            box-shadow: 0 2px 5px rgba(0,0,0,0.03);
            page-break-inside: avoid;
        }
        .concept-icon { 
            background: #f1f5f9; color: #3b82f6; width: 40px; height: 40px; 
            border-radius: 8px; display: flex; align-items: center; justify-content: center; 
            font-size: 1.2em; margin-right: 20px; flex-shrink: 0; 
        }
        .concept-text strong { display: block; color: #0f172a; font-size: 1.1em; margin-bottom: 5px; }
        .concept-text span { color: #475569; font-size: 1em; line-height: 1.5; }

        /* FLOWCHART */
        .flow-container {
            margin: 50px 0;
            padding: 30px;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            page-break-inside: avoid;
        }
        .flow-header { text-align: center; font-weight: 800; color: #475569; text-transform: uppercase; margin-bottom: 30px; font-size: 1.1em; letter-spacing: 1px; }
        .flow-step { display: flex; margin-bottom: 0; position: relative; }
        .flow-icon { 
            width: 50px; height: 50px; background: #3b82f6; color: white; 
            border-radius: 50%; display: flex; align-items: center; justify-content: center; 
            font-weight: bold; font-size: 1.2em; z-index: 2; margin-right: 20px; flex-shrink: 0;
            box-shadow: 0 4px 6px rgba(59, 130, 246, 0.3);
        }
        .flow-content { 
            background: white; padding: 20px; border-radius: 10px; border: 1px solid #cbd5e1; 
            flex-grow: 1; margin-bottom: 30px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); 
        }
        .flow-line { 
            position: absolute; left: 24px; top: 50px; bottom: -30px; width: 4px; background: #cbd5e1; z-index: 1; 
        }
        .flow-step:last-child .flow-line { display: none; }
        .flow-step:last-child .flow-content { margin-bottom: 0; }

        /* TABLES */
        table { width: 100%; border-collapse: collapse; margin: 40px 0; font-size: 1em; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1); border-radius: 8px; overflow: hidden; page-break-inside: avoid; }
        th { background: #1e293b; color: white; padding: 20px; text-align: left; font-weight: 700; font-size: 0.95em; text-transform: uppercase; letter-spacing: 0.5px; }
        td { padding: 20px; border-bottom: 1px solid #e2e8f0; background: white; color: #334155; vertical-align: top; line-height: 1.6; }
        tr:last-child td { border-bottom: none; }
        tr:nth-child(even) td { background: #f8fafc; }

        /* MNEMONIC */
        .mnemonic-card {
            background: #fffbeb;
            border: 2px solid #fcd34d;
            border-radius: 12px;
            padding: 25px;
            margin: 40px 0;
            display: flex;
            align-items: flex-start;
            page-break-inside: avoid;
        }
        .m-icon { font-size: 2.5em; color: #d97706; margin-right: 20px; }
        .m-content strong { display: block; color: #92400e; font-size: 1.3em; margin-bottom: 5px; font-weight: 900; }
        .m-content span { color: #b45309; font-size: 1.1em; line-height: 1.5; }

        /* MLI */
        .mli-box {
            background: #faf5ff;
            border-left: 6px solid #9333ea;
            padding: 30px;
            margin: 40px 0;
            border-radius: 8px;
            page-break-inside: avoid;
        }
        .mli-head { color: #7e22ce; font-weight: 800; font-size: 1.1em; text-transform: uppercase; margin-bottom: 20px; display: flex; align-items: center; }
        .mli-item { display: flex; margin-bottom: 15px; font-size: 1.1em; color: #581c87; }
        .mli-item i { margin-top: 5px; margin-right: 15px; color: #a855f7; font-size: 1em; }

        /* PAUSE & THINK */
        .pause-box {
            background: #f0fdf4;
            border: 2px dashed #4ade80;
            padding: 30px;
            border-radius: 12px;
            margin: 40px 0;
            text-align: center;
            page-break-inside: avoid;
        }
        .pause-q { font-size: 1.2em; font-weight: bold; color: #15803d; margin-bottom: 10px; }
        .pause-a { color: #166534; font-style: italic; }

    </style>
</head>
<body>

    <div class="cover-page">
        <div class="cover-title">{{ data.topic_name }}</div>
        <div class="cover-meta">
            {{ data.module }} <br>
            <i class="fas fa-clock"></i> {{ data.estimated_time }} &nbsp;|&nbsp; 
            <span class="cover-badge">{{ data.yield }} YIELD</span>
        </div>
        <div style="color: white; margin-top: 30px;">
            <h3 style="color: #fbbf24; margin-top:0; border:none; padding:0; background:none;">📌 Learning Outcomes</h3>
            <ul style="margin:0; padding-left: 0; list-style:none;">
                {% for outcome in data.learning_outcomes %}
                <li style="margin-bottom: 10px; font-size: 1.2em; display:flex; align-items:center;">
                    <i class="fas fa-check-circle" style="margin-right:10px; color:#fbbf24;"></i> {{ outcome }}
                </li>
                {% endfor %}
            </ul>
        </div>
    </div>

    <div class="container">

        {% if data.clinical_case %}
        <div class="case-card">
            <div class="case-header"><i class="fas fa-user-md" style="margin-right:10px;"></i> Clinical Scenario</div>
            <div class="case-body">
                "{{ data.clinical_case.scenario }}"
            </div>
            <div class="case-findings">
                {% for finding in data.clinical_case.findings %}
                    <span class="finding-tag"><i class="fas fa-search"></i> {{ finding }}</span>
                {% endfor %}
            </div>
        </div>
        {% endif %}

        {% for section in data.sections %}
            
            {% if section.type == 'header' %}
                <h2>{{ section.content }}</h2>

            {% elif section.type == 'subheader' %}
                <h3>{{ section.content }}</h3>

            {% elif section.type == 'definition' %}
                <div class="def-box">
                    <span class="def-title"><i class="fas fa-book"></i> Definition</span>
                    <div class="def-content">{{ section.content }}</div>
                    {% if section.etymology %}
                    <div style="margin-top: 10px; font-size: 0.9em; color: #64748b;">
                        <em>💡 {{ section.etymology }}</em>
                    </div>
                    {% endif %}
                </div>

            {% elif section.type == 'visual_list' %}
                <div class="concept-grid">
                {% for item in section.cards %} <div class="concept-card">
                        <div class="concept-icon"><i class="fas fa-chevron-right"></i></div>
                        <div class="concept-text">
                            <strong>{{ item.title }}</strong>
                            <span>{{ item.desc }}</span>
                        </div>
                    </div>
                {% endfor %}
                </div>

            {% elif section.type == 'flowchart' %}
                <div class="flow-container">
                    <div class="flow-header">⚙️ {{ section.title }}</div>
                    {% for step in section.steps %}
                    <div class="flow-step">
                        <div class="flow-icon">{{ loop.index }}</div>
                        <div class="flow-line"></div>
                        <div class="flow-content">
                            <strong style="display:block; margin-bottom:5px; color:#1e293b; font-size:1.1em;">{{ step.title }}</strong>
                            <span style="color:#64748b;">{{ step.desc }}</span>
                        </div>
                    </div>
                    {% endfor %}
                </div>

            {% elif section.type == 'table' %}
                <table>
                    <thead>
                        <tr>
                            {% for head in section.headers %}<th>{{ head }}</th>{% endfor %}
                        </tr>
                    </thead>
                    <tbody>
                        {% for row in section.rows %}
                        <tr>
                            {% for cell in row %}<td>{{ cell }}</td>{% endfor %}
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>

            {% elif section.type == 'mnemonic' %}
                <div class="mnemonic-card">
                    <div class="m-icon"><i class="fas fa-lightbulb"></i></div>
                    <div class="m-content">
                        <strong>{{ section.phrase }}</strong>
                        <span>{{ section.explanation }}</span>
                    </div>
                </div>

            {% elif section.type == 'mli' %}
                <div class="mli-box">
                    <div class="mli-head"><i class="fas fa-balance-scale"></i> Medicolegal Importance</div>
                    <div>
                        {% for item in section.points %}
                        <div class="mli-item"><i class="fas fa-gavel"></i> {{ item }}</div>
                        {% endfor %}
                    </div>
                </div>

            {% elif section.type == 'pause' %}
                <div class="pause-box">
                    <i class="fas fa-brain" style="font-size:2.5em; color:#16a34a; margin-bottom:15px;"></i>
                    <div class="pause-q">{{ section.question }}</div>
                    <div class="pause-a">Answer: {{ section.answer }}</div>
                </div>

            {% endif %}
        {% endfor %}

    </div>
</body>
</html>
"""

# ==============================================================================
# 2. THE "NO PARAGRAPHS" PROMPT
# ==============================================================================
JSON_SYSTEM_PROMPT = """
You are MedAscend AI. You create **High-Impact Visual Notes** for Medical Students.
**ABSOLUTE RULE: DO NOT WRITE PARAGRAPHS.** Every explanation must be a **Visual List (Cards)**, a **Table**, or a **Flowchart**.

### 🧠 INSTRUCTIONS FOR VOLUME (10 Pages):
1. **NO WALLS OF TEXT:** Break every concept into distinct points with a 'title' and 'description'.
2. **VISUAL HEAVY:** - Mechanism? -> **Flowchart**.
   - Comparison? -> **Table**.
   - Theory/History/Lists? -> **Visual List** (List of cards with title/desc).
3. **FIDELITY:** Extract every specific detail (years, sections, names) from the context.
4. **EXPANSION:** Do not summarize. To get 10 pages, you must include MANY points, MANY rows in tables, and MANY steps in flowcharts.

### 📝 JSON STRUCTURE (Strict):
{
  "topic_name": "String",
  "module": "String",
  "estimated_time": "45 min",
  "yield": "High",
  "learning_outcomes": ["Outcome 1", "Outcome 2", "Outcome 3"],
  "clinical_case": {
    "scenario": "String (Narrative allowed here only)",
    "findings": ["Finding 1", "Finding 2"]
  },
  "sections": [
    { "type": "header", "content": "1. Introduction" },
    
    { "type": "definition", "content": "Definition text...", "etymology": "Latin..." },

    { "type": "visual_list", "cards": [
        {"title": "Historical Context", "desc": "Detailed explanation of history..."},
        {"title": "Scope", "desc": "Detailed explanation of scope..."},
        {"title": "Evolution", "desc": "More details..."}
      ] 
    },

    { "type": "flowchart", "title": "Process Flow", "steps": [
        {"title": "Step 1", "desc": "Details..."}, 
        {"title": "Step 2", "desc": "Details..."}
      ] 
    },

    { "type": "table", "headers": ["Feature", "A", "B"], "rows": [["Row 1", "Data", "Data"]] },

    { "type": "mnemonic", "phrase": "ABC", "explanation": "..." },

    { "type": "mli", "points": ["Legal Point 1", "Legal Point 2"] }
  ]
}
"""

class ProPDFGenerator:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("❌ OPENAI_API_KEY missing.")
            sys.exit(1)

        # 1. Custom OCR Loader (Built-in)
        self.loader_class = self._get_loader_class()

        # 2. AI Model (GPT-4o)
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.2, api_key=api_key, model_kwargs={"response_format": {"type": "json_object"}})
        
        # 3. Database
        print(f"🔄 Loading Database: {DB_PERSIST_DIR}")
        self.db = Chroma(persist_directory=DB_PERSIST_DIR, embedding_function=OpenAIEmbeddings(api_key=api_key))

    def _get_loader_class(self):
        class CustomRapidOCRLoader:
            def __init__(self, file_path): self.file_path = file_path
            def load(self):
                try: from rapidocr_onnxruntime import RapidOCR; import fitz
                except: return []
                ocr = RapidOCR(); doc = fitz.open(self.file_path); docs = []
                for i, p in enumerate(doc):
                    text = "\n".join([l[1] for l in ocr(p.get_pixmap().tobytes("png"))[0]]) if ocr(p.get_pixmap().tobytes("png"))[0] else ""
                    if text.strip(): docs.append(Document(page_content=text, metadata={"source": self.file_path, "page": i}))
                return docs
        return CustomRapidOCRLoader

    def generate_data(self, topic, subtopics):
        print(f"🔍 Retrieving MASSIVE context for: {topic}")
        docs = self.db.similarity_search(topic, k=25)
        context_text = "\n\n".join([f"[Source Page {d.metadata.get('page','?')}]: {d.page_content}" for d in docs])
        checklist_str = "\n".join([f"- {s}" for s in subtopics])

        print("🤖 Generating Visual Content JSON...")
        messages = [
            SystemMessage(content=JSON_SYSTEM_PROMPT),
            HumanMessage(content=f"TOPIC: {topic}\n\nREQUIRED SUBTOPICS:\n{checklist_str}\n\nTEXTBOOK CONTENT:\n{context_text}")
        ]
        
        response = self.llm.invoke(messages)
        try:
            return json.loads(response.content)
        except json.JSONDecodeError:
            print("❌ Error: LLM did not return valid JSON.")
            return None

    def render_pdf(self, json_data, output_file):
        if not json_data: return

        print("✨ Rendering Visual HTML Template...")
        template = Template(HTML_TEMPLATE)
        html_content = template.render(data=json_data)

        print(f"🖨️  Printing PDF to {output_file}...")
        try:
            config = pdfkit.configuration(wkhtmltopdf=PATH_TO_WKHTMLTOPDF)
            options = {
                'page-size': 'A4',
                'margin-top': '0', 'margin-right': '0', 'margin-bottom': '0', 'margin-left': '0',
                'encoding': "UTF-8",
                'no-outline': None,
                'enable-local-file-access': None,
                'print-media-type': None
            }
            pdfkit.from_string(html_content, output_file, configuration=config, options=options)
            print("✅ SUCCESS! Visual PDF Created.")
        except Exception as e:
            print(f"❌ PDF Error: {e}")
            with open("debug_layout.html", "w", encoding="utf-8") as f:
                f.write(html_content)

if __name__ == "__main__":
    generator = ProPDFGenerator()
    
    topic = "Introduction to Forensic Medicine & Legal Procedures"
    
    # EXACT Checklist from your prompt
    subtopics = [
        "Definition of Forensic Medicine",
        "Synonyms (Medical Jurisprudence, Legal Medicine)",
        "Scope and importance",
        "History of Forensic Medicine (India & Worldwide)",
        "Forensic Medicine vs Clinical Medicine",
        "Indian Legal System (Supreme Court, High Court, Sessions, Magistrate)",
        "Inquest Types (Police 174 CrPC, Magistrate 176 CrPC)",
        "Types of Witnesses (Ordinary, Expert, Hostile)",
        "Court Procedures (Summons, Warrant, Conduct Money)",
        "Evidence Types (Documentary, Oral, Circumstantial)",
        "Examination of Witness (Chief, Cross, Re-examination)",
        "Dying Declaration vs Deposition"
    ]
    
    data = generator.generate_data(topic, subtopics)
    generator.render_pdf(data, "FMT_Visual_Notes.pdf")