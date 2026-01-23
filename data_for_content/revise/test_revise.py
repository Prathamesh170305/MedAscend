import streamlit as st
import requests
import streamlit.components.v1 as components

st.set_page_config(page_title="Study Map", layout="wide", initial_sidebar_state="collapsed")

# --- CSS: REMOVE PADDING & MAKE IT LOOK LIKE AN APP ---
st.markdown("""
    <style>
        .block-container { padding-top: 1rem; padding-bottom: 0rem; max-width: 100%; }
        header, footer { visibility: hidden; }
        
        /* Modern Header Card */
        .header-card {
            background: linear-gradient(90deg, #f8f9fa 0%, #e9ecef 100%);
            padding: 15px;
            border-radius: 10px;
            border-left: 5px solid #2c3e50;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .header-title { font-size: 24px; font-weight: bold; color: #2c3e50; margin: 0; }
        .header-subtitle { font-size: 14px; color: #6c757d; margin: 0; }
    </style>
""", unsafe_allow_html=True)

# --- RICH INTERACTIVE VIEWER ---
def render_study_map(code):
    clean_code = code.replace("```mermaid", "").replace("```", "").strip()
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        
        <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
        
        <style>
            body, html {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background-color: #ffffff; }}
            #diagram {{ width: 100%; height: 100%; }}
            
            /* Text Styling inside nodes */
            .node foreignObject div {{ 
                line-height: 1.4 !important; 
                text-align: left !important;
                padding: 4px;
            }}
            b {{ font-weight: 800; }}
        </style>
    </head>
    <body>
        <div id="diagram" class="mermaid">
            {clean_code}
        </div>
        <script>
            mermaid.initialize({{ 
                startOnLoad: true, 
                theme: 'base',
                securityLevel: 'loose', // Required for HTML content
                themeVariables: {{ fontFamily: 'Segoe UI', fontSize: '16px' }},
                flowchart: {{ htmlLabels: true }}
            }});

            let checkExist = setInterval(function() {{
                const svg = document.querySelector(".mermaid svg");
                if (svg) {{
                    clearInterval(checkExist);
                    svg.style.height = "100%";
                    svg.style.width = "100%";
                    
                    svgPanZoom(svg, {{
                        zoomEnabled: true,
                        controlIconsEnabled: true,
                        fit: true,
                        center: true,
                        minZoom: 0.5,
                        maxZoom: 10
                    }});
                }}
            }}, 200);
        </script>
    </body>
    </html>
    """
    components.html(html_content, height=800)

# --- UI LOGIC ---
col_logo, col_input, col_btn = st.columns([1, 4, 1])

with col_input:
    # Compact Inputs
    c1, c2 = st.columns(2)
    with c1: subject = st.selectbox("Subject", ["Medicine", "Surgery", "Pathology", "Pharmacology"], label_visibility="collapsed")
    with c2: subtopic = st.text_input("Topic", "Myocardial Infarction", label_visibility="collapsed", placeholder="Enter Topic...")

with col_btn:
    generate = st.button("Generate Map", type="primary", use_container_width=True)

# Generate Logic
if generate:
    with st.spinner("Designing Study Map..."):
        try:
            response = requests.post(
                "http://localhost:8000/revise/one-page-visual",
                json={"subject": subject, "subtopic": subtopic}
            )
            data = response.json()
            
            # Header
            st.markdown(f"""
                <div class="header-card">
                    <div>
                        <p class="header-title">{data.get('title', 'Study Map')}</p>
                        <p class="header-subtitle">One-Page Revision • {subject}</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            
            # Map
            render_study_map(data['mermaid_code'])
            
        except Exception as e:
            st.error(f"Error: {e}") 