import streamlit as st
from brain import master_agent

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="MedAscend AI", page_icon="🩺", layout="wide")

# Custom CSS for better look
st.markdown("""
    <style>
    .stTextArea textarea {font-size: 16px !important;}
    .stSelectbox div[data-baseweb="select"] {font-size: 16px !important;}
    </style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.title("🩺 MedAscend: NEET PG Expert")
st.markdown("Ask complex medical questions across 19 subjects.")

# --- SIDEBAR (Subject Selection) ---
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # The 19 Subjects + Global Option
    subjects = [
        "Global Search (Auto-Detect)", 
        "Anatomy", "Anesthesia", "Biochemistry", "Dermatology", "ENT", 
        "Forensic_Medicine", "Medicine", "Microbiology", "OBG", 
        "Ophthalmology", "Orthopaedics", "Pathology", "Pediatrics", 
        "Pharmacology", "Physiology", "PSM", "Psychiatry", "Radiology", "Surgery"
    ]
    
    selected_subject = st.selectbox("Select Subject Context:", subjects)
    
    # Map "Global Search" to None for the backend
    backend_subject = None if selected_subject == "Global Search (Auto-Detect)" else selected_subject
    
    st.info(f"Currently searching in: **{selected_subject}**")

# --- MAIN CHAT INTERFACE ---
query = st.text_area("Enter your medical query:", height=100, placeholder="e.g. Treatment protocol for Hypovolemic Shock...")

if st.button("🚀 Ask AI Doctor", type="primary"):
    if not query.strip():
        st.warning("Please enter a query first.")
    else:
        with st.spinner("Analyzing 50GB of Textbooks..."):
            try:
                # Call the Brain directly
                response = master_agent(query, backend_subject)
                
                # --- DISPLAY ANSWER ---
                st.subheader("💡 Answer")
                st.markdown(response["answer"])
                
                # --- DISPLAY SOURCES (Expandable) ---
                with st.expander("📚 View Textbook Sources & Citations"):
                    if response["sources"]:
                        for source in response["sources"]:
                            st.markdown(f"""
                            **Subject:** `{source['subject']}` | **Page:** `{source['page']}`  
                            *Source:* {source['source']}
                            ---
                            """)
                    else:
                        st.write("No direct textbook citations found.")
                        
                # --- SHOW ROUTER DECISION (Debug Info) ---
                if not backend_subject:
                    st.toast(f"Router searched in: {response['subjects_searched']}")
                    
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")