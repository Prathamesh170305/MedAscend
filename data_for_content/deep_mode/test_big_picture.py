import streamlit as st
import requests
from streamlit_mermaid import st_mermaid

st.set_page_config(page_title="Big Picture Test", layout="wide")

st.title("🗺️ Big Picture Generator (Test Mode)")
st.caption("Testing connection to Root API -> Deep Mode Logic")

# --- INPUT SECTION ---
col1, col2 = st.columns(2)
with col1:
    # Dropdown matches your specific DB collection names usually
    subject = st.selectbox("Select Subject", [
        "Anatomy", "Physiology", "Biochemistry", "Pathology", 
        "Pharmacology", "Microbiology", "Medicine", "Surgery"
    ])
with col2:
    subtopic = st.text_input("Enter Subtopic", "Spinal Cord")

# --- GENERATION ---
if st.button("✨ Generate Roadmap", type="primary"):
    
    # UI Feedback
    with st.status("🚀 Processing Request...", expanded=True) as status:
        
        st.write("📡 Connecting to Unified API (port 8000)...")
        try:
            # We hit the main.py endpoint
            response = requests.post(
                "http://localhost:8000/generate_roadmap",
                json={"subject": subject, "subtopic": subtopic}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if "error" in data:
                    status.update(label="❌ Logic Error", state="error")
                    st.error(data['error'])
                else:
                    status.update(label="✅ Success!", state="complete")
                    
                    # --- DISPLAY RESULTS ---
                    st.divider()
                    st.success(f"**Summary:** {data['summary']}")
                    
                    st.subheader("🧠 Concept Map")
                    # Render the chart
                    st_mermaid(data['mermaid_code'], height="600px")
                    
                    # Show raw code for debugging
                    with st.expander("See Raw Mermaid Code"):
                        st.code(data['mermaid_code'], language='mermaid')
            else:
                status.update(label="❌ API Error", state="error")
                st.error(f"Server returned {response.status_code}: {response.text}")

        except requests.exceptions.ConnectionError:
            status.update(label="❌ Connection Failed", state="error")
            st.error("Could not connect to localhost:8000. Is 'main.py' running?")