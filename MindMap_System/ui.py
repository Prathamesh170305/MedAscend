import streamlit as st
from streamlit_mermaid import st_mermaid
from mindmap_engine import generate_mindmap_code

st.set_page_config(page_title="MedAscend MindMaps", page_icon="🧠", layout="wide")

st.title("🧠 Medical Mind Map Generator")
st.markdown("Generate clinical algorithms, classifications, and visual summaries instantly.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("Map Configuration")
    
    subjects = [
        "Medicine", "Surgery", "Pediatrics", "OBG", "Anatomy", "Physiology", 
        "Pharmacology", "Pathology", "Microbiology", "ENT", "Ophthalmology"
    ]
    
    selected_subject = st.selectbox("Subject", subjects)
    selected_topic = st.text_input("Topic", "Management of STEMI")
    
    # Map Type Selection
    map_type = st.radio(
        "Map Style",
        ["Algorithm (Flowchart)", "Overview (Mindmap)", "Hierarchy (Tree)"]
    )
    
    st.info("💡 **Tip:** Use 'Algorithm' for Management/Treatment steps. Use 'Overview' for general disease study.")
    
    generate_btn = st.button("✨ Generate Map", type="primary")

# --- MAIN AREA ---
if generate_btn and selected_topic:
    with st.spinner(f"Analyzing textbooks for '{selected_topic}'..."):
        mermaid_code = generate_mindmap_code(selected_subject, selected_topic, map_type)
        
        if isinstance(mermaid_code, dict) and "error" in mermaid_code:
            st.error(mermaid_code['error'])
        else:
            st.session_state['mermaid_code'] = mermaid_code
            st.session_state['current_topic'] = selected_topic

# Display Result
if 'mermaid_code' in st.session_state:
    st.subheader(f"📌 {st.session_state['current_topic']}")
    
    # Render the Diagram
    # We create a container with a fixed height so it looks professional
    with st.container():
        st_mermaid(st.session_state['mermaid_code'], height="600px")
    
    # Show Raw Code (Optional, useful for debugging or copying)
    with st.expander("View Source Code"):
        st.code(st.session_state['mermaid_code'], language='mermaid')

else:
    st.info("👈 Enter a topic and click Generate to visualize.")