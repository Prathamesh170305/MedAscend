import os
import sys
import json
import pdfkit
from jinja2 import Template
from dotenv import load_dotenv

# LangChain Imports
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage

# --- 1. CONFIGURATION ---
load_dotenv()

# FILES
TEXTBOOK_PDF_PATH = "Reddy_The_Essentials_Of_Forensic_Medicine_And_Toxicology_33rd_edition.pdf"
FORMATTING_PDF_PATH = "FMT Edition 8.pdf"
PATH_TO_WKHTMLTOPDF = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"

# ==============================================================================
# 2. THE VISUAL TEMPLATE (Converts Text to Graphics)
# ==============================================================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&family=Merriweather:ital,wght@0,300;0,700;1,400&display=swap');
        
        body { font-family: 'Inter', sans-serif; color: #1e293b; margin: 0; padding: 0; background: #ffffff; }
        
        /* COVER */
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
        .cover-title { font-family: 'Merriweather', serif; font-size: 3.5em; font-weight: 900; margin-bottom: 20px; line-height: 1.1; }
        .cover-subtitle { font-size: 1.5em; color: #93c5fd; border-left: 5px solid #fbbf24; padding-left: 20px; }
        
        .container { padding: 40px 50px; max-width: 900px; margin: 0 auto; }

        /* HEADINGS */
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

        /* CLINICAL CASE */
        .case-card {
            background: #fff1f2;
            border-left: 8px solid #e11d48;
            border-radius: 12px;
            padding: 30px;
            margin: 40px 0;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            page-break-inside: avoid;
        }
        .case-header { color: #9f1239; font-weight: 900; text-transform: uppercase; margin-bottom: 15px; font-size: 1.1em; }
        .case-body { font-family: 'Merriweather', serif; font-size: 1.2em; color: #881337; line-height: 1.6; font-style: italic; }

        /* VISUAL LISTS (NO PARAGRAPHS) */
        .card-grid { display: grid; grid-template-columns: 1fr; gap: 15px; margin: 25px 0; }
        .info-card {
            background: white;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 20px;
            display: flex;
            align-items: flex-start;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);
            page-break-inside: avoid;
        }
        .info-icon { 
            background: #f1f5f9; color: #3b82f6; width: 40px; height: 40px; 
            border-radius: 8px; display: flex; align-items: center; justify-content: center; 
            font-size: 1.2em; margin-right: 20px; flex-shrink: 0; 
        }
        .info-content strong { display: block; color: #0f172a; font-size: 1.15em; margin-bottom: 5px; font-weight: 700; }
        .info-content span { color: #475569; font-size: 1.05em; line-height: 1.5; }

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
        .flow-line { position: absolute; left: 24px; top: 50px; bottom: -30px; width: 4px; background: #cbd5e1; z-index: 1; }
        .flow-step:last-child .flow-line { display: none; }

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
    </style>
</head>
<body>

    <div class="cover-page">
        <div class="cover-title">{{ data.topic_name }}</div>
        <div class="cover-subtitle">
            {{ data.module }} <br>
            {{ data.estimated_time }} • {{ data.yield }} YIELD
        </div>
    </div>

    <div class="container">

        {% if data.clinical_case %}
        <div class="case-card">
            <div class="case-header"><i class="fas fa-user-md"></i> Clinical Scenario</div>
            <div class="case-body">
                "{{ data.clinical_case.scenario }}"
            </div>
            <div style="margin-top: 20px; border-top: 1px dashed #e11d48; padding-top:15px;">
                {% for finding in data.clinical_case.findings %}
                    <span style="background: white; color: #be123c; padding: 5px 12px; border-radius: 20px; font-size: 0.9em; margin-right: 8px; font-weight: bold; border: 1px solid #fda4af; display:inline-block; margin-bottom:5px;">
                        <i class="fas fa-search"></i> {{ finding }}
                    </span>
                {% endfor %}
            </div>
        </div>
        {% endif %}

        {% for section in data.sections %}
            
            {% if section.type == 'header' %}
                <h2>{{ section.content }}</h2>

            {% elif section.type == 'definition' %}
                <div class="def-box">
                    <span style="color: #1e40af; font-weight: 800; text-transform: uppercase; font-size: 0.9em; display: block; margin-bottom: 10px;">DEFINITION</span>
                    <div style="font-size: 1.3em; color: #1e3a8a; font-weight: 500;">{{ section.content }}</div>
                </div>

            {% elif section.type == 'visual_list' %}
                <div class="card-grid">
                {% for item in section.cards %}
                    <div class="info-card">
                        <div class="info-icon"><i class="fas fa-chevron-right"></i></div>
                        <div class="info-content">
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

            {% endif %}
        {% endfor %}

    </div>
</body>
</html>
"""

# ==============================================================================
# 3. THE PROMPT (YOUR EXACT CONTENT + JSON ENFORCEMENT)
# ==============================================================================
# I have pasted your exact structure request here, but appended the JSON enforcement
# so the Python script can read it and generate the visual PDF.
MASTER_SYSTEM_PROMPT = """
You are MedAscend AI. You are creating "World Class" study notes for Forensic Medicine (FMT).
Use the textbook content provided as the PRIMARY AUTHORITATIVE SOURCE.

# ╔═══════════════════════════════════════════════════════════════════════════════════════════════════════╗
# ║ SECTION A: CORE PHILOSOPHY (STRICT ADHERENCE)                                                         ║
# ╚═══════════════════════════════════════════════════════════════════════════════════════════════════════╝
1. **Completeness:** Cover 100% of the subtopics in the checklist.
2. **Visual Memory:** NO PARAGRAPHS. Break text into Visual Cards, Flowcharts, or Tables.
3. **Mnemonic Density:** Every list of 4+ items MUST include a mnemonic.
4. **Medicolegal Importance:** For FMT topics, include 'mli' sections explaining legal value.
5. **Volume:** To reach 10 pages, include detailed points, years, sections, and descriptions.

# ╔═══════════════════════════════════════════════════════════════════════════════════════════════════════╗
# ║ SECTION B: OUTPUT FORMAT (CRITICAL)                                                                   ║
# ║ You must return VALID JSON for the rendering engine.                                                  ║
# ╚═══════════════════════════════════════════════════════════════════════════════════════════════════════╝
Output strictly in this JSON structure:
{
  "topic_name": "String",
  "module": "String",
  "estimated_time": "45 min",
  "yield": "High",
  "clinical_case": {
    "scenario": "String (Narrative allowed here only)",
    "findings": ["Finding 1", "Finding 2"]
  },
  "sections": [
    { "type": "header", "content": "1. Introduction" },
    
    { "type": "definition", "content": "Definition text..." },

    { "type": "visual_list", "cards": [
        {"title": "Scope", "desc": "Detailed explanation..."},
        {"title": "Significance", "desc": "Detailed explanation..."}
      ] 
    },

    { "type": "flowchart", "title": "Inquest Procedure", "steps": [
        {"title": "Step 1", "desc": "Details..."}, 
        {"title": "Step 2", "desc": "Details..."}
      ] 
    },

    { "type": "table", "headers": ["Col 1", "Col 2"], "rows": [["Data", "Data"]] },

    { "type": "mnemonic", "phrase": "ABC", "explanation": "..." },

    { "type": "mli", "points": ["Legal Point 1", "Legal Point 2"] }
  ]
}
"""

class UltimateBookGenerator:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("❌ OPENAI_API_KEY missing.")
            sys.exit(1)

        # 1. Models
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.2, api_key=api_key, model_kwargs={"response_format": {"type": "json_object"}})
        self.embeddings = OpenAIEmbeddings(api_key=api_key)

        # 2. Process Textbook (Fresh Indexing)
        print(f"🆕 Processing Textbook: {TEXTBOOK_PDF_PATH}")
        try:
            loader = PyPDFLoader(TEXTBOOK_PDF_PATH)
            docs = loader.load()
            # Split into chunks
            splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = splitter.split_documents(docs)
            # Create DB
            self.db = Chroma.from_documents(splits, self.embeddings)
            print(f"✅ Indexed {len(splits)} chunks from textbook.")
        except Exception as e:
            print(f"❌ Error loading textbook: {e}")
            sys.exit(1)

    def generate_data(self, topic, subtopics):
        print(f"🔍 Retrieving context for: {topic}")
        # Fetch 30 chunks (approx 15-20 pages of context)
        docs = self.db.similarity_search(topic, k=30)
        context_text = "\n\n".join([f"[Page {d.metadata.get('page','?')}]: {d.page_content}" for d in docs])
        checklist_str = "\n".join([f"- {s}" for s in subtopics])

        print("🤖 Generating Visual JSON (No Paragraphs)...")
        messages = [
            SystemMessage(content=MASTER_SYSTEM_PROMPT),
            HumanMessage(content=f"TOPIC: {topic}\n\nSUBTOPICS TO COVER:\n{checklist_str}\n\nTEXTBOOK CONTENT:\n{context_text}")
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
            print("⚠️ Saved 'debug_layout.html' for inspection.")

if __name__ == "__main__":
    generator = UltimateBookGenerator()
    
    # PARAMETERS
    topic = "Introduction to Forensic Medicine"
    
    # EXACT Checklist from your request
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
    generator.render_pdf(data, "FMT_from_book.pdf")