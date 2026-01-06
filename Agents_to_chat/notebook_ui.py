import streamlit as st
from streamlit_mermaid import st_mermaid
from notebook_engine import process_pdf, chat_with_pdf, generate_notebook_mindmap

st.set_page_config(page_title="PDF Notebook", page_icon="📓", layout="wide")

st.title("📓 Private Study Notebook")
st.caption("Upload any medical PDF (Notes, Guidelines, Research) and chat with it locally.")

# --- SIDEBAR: FILE UPLOAD ---
with st.sidebar:
    st.header("1. Upload Source")
    uploaded_file = st.file_uploader("Choose a PDF", type="pdf")
    
    if uploaded_file and 'file_processed' not in st.session_state:
        with st.spinner("Reading & Indexing PDF..."):
            success, msg = process_pdf(uploaded_file)
            if success:
                st.session_state['file_processed'] = True
                st.session_state['filename'] = uploaded_file.name
                st.session_state['chat_history'] = []
                st.success("Ready! ✅")
            else:
                st.error(f"Error: {msg}")

    if 'file_processed' in st.session_state:
        st.success(f"Active File: **{st.session_state['filename']}**")
        if st.button("Clear / Upload New"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

# --- MAIN INTERFACE ---
if 'file_processed' in st.session_state:
    
    tab1, tab2 = st.tabs(["💬 Chat with PDF", "🧠 Generate Mind Map"])
    
    # --- TAB 1: CHAT ---
    with tab1:
        # Display History
        for msg in st.session_state['chat_history']:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        
        # Input
        if prompt := st.chat_input("Ask something about your document..."):
            # 1. User Message
            st.chat_message("user").markdown(prompt)
            st.session_state['chat_history'].append({"role": "user", "content": prompt})
            
            # 2. AI Response
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    response = chat_with_pdf(st.session_state['chat_history'], prompt)
                    st.markdown(response)
                    st.session_state['chat_history'].append({"role": "assistant", "content": response})

    # --- TAB 2: MIND MAP ---
    with tab2:
        st.subheader("Visual Summary")
        topic = st.text_input("Enter a concept from the PDF to visualize:", placeholder="e.g. Treatment Protocol")
        
        if st.button("Generate Map"):
            with st.spinner("Analyzing PDF context..."):
                code = generate_notebook_mindmap(topic)
                st.session_state['nb_mermaid'] = code
        
        if 'nb_mermaid' in st.session_state:
            st_mermaid(st.session_state['nb_mermaid'], height="500px")

else:
    # --- LANDING STATE ---
    st.info("👈 Please upload a PDF in the sidebar to begin.")
    st.markdown("""
    ### What you can do:
    * **Summarize** complex chapters instantly.
    * **Ask questions** about specific drug dosages or guidelines in your notes.
    * **Create Mind Maps** directly from your professor's lecture slides.
    """)