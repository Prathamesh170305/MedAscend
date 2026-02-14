import streamlit as st
import os
import fitz  # PyMuPDF
from config import SOURCE_PDF_DIR, OUTPUT_VAULT

# --- PAGE CONFIGURATION (Must be first) ---
st.set_page_config(
    page_title="MedAscend Content Factory",
    page_icon="🧬",
    layout="wide"
)

# --- STYLING ---
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stButton>button {
        width: 100%;
        background-color: #2c3e50;
        color: white;
        font-weight: bold;
        border-radius: 5px;
        padding: 12px;
        font-size: 16px;
        border: none;
    }
    .stButton>button:hover { background-color: #f1c40f; color: #2c3e50; }
    h1 { color: #2c3e50; border-bottom: 3px solid #f1c40f; padding-bottom: 10px; }
    .success-box { padding: 15px; background-color: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px; color: #155724; }
    </style>
""", unsafe_allow_html=True)

# --- HELPER FUNCTIONS ---
def get_pdf_list():
    """List all PDFs in the source folder."""
    if not os.path.exists(SOURCE_PDF_DIR):
        os.makedirs(SOURCE_PDF_DIR)
        return []
    return [f for f in os.listdir(SOURCE_PDF_DIR) if f.endswith('.pdf')]

def extract_text_from_pdf(pdf_path, start_page, end_page):
    """
    Extracts text strictly from the specified page range.
    """
    try:
        doc = fitz.open(pdf_path)
        text = ""
        # Ensure range is valid (1-based input to 0-based index)
        total_pages = len(doc)
        start_idx = max(0, start_page - 1)
        end_idx = min(total_pages, end_page)
        
        if start_idx >= end_idx:
            raise ValueError("Start page must be less than end page.")

        for i in range(start_idx, end_idx):
            page = doc.load_page(i)
            text += page.get_text("text") + "\n\n"
        
        return text
    except Exception as e:
        raise Exception(f"Error reading PDF: {e}")

def extract_text_from_upload(uploaded_file):
    """
    Extracts text from a directly uploaded Streamlit file object.
    """
    try:
        # Save temp file to read with PyMuPDF
        temp_path = os.path.join(SOURCE_PDF_DIR, "temp_marrow_upload.pdf")
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        doc = fitz.open(temp_path)
        text = ""
        for page in doc:
            text += page.get_text("text") + "\n\n"
        
        # Clean up temp file
        doc.close()
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
        return text
    except Exception as e:
        st.error(f"Error reading Marrow PDF: {e}")
        return "MARROW NOTES NOT PROVIDED"

def create_topic_folder(topic_name):
    """Creates the output directory structure automatically."""
    safe_name = topic_name.strip().replace(" ", "_")
    topic_path = os.path.join(OUTPUT_VAULT, safe_name)
    diagrams_path = os.path.join(topic_path, "diagrams")
    
    os.makedirs(topic_path, exist_ok=True)
    os.makedirs(diagrams_path, exist_ok=True)
    return topic_path, diagrams_path

# --- MAIN UI ---
def main():
    st.title("🧬 MedAscend Content Factory")
    st.markdown("### 🏭 Generate Rank-Producing Medical Content")

    # Sidebar for Inputs
    with st.sidebar:
        st.header("1. Source Material")
        
        # A. PRIMARY TEXTBOOK (The Source of Truth)
        st.subheader("A. Textbook (Primary Source)")
        pdf_files = get_pdf_list()
        if not pdf_files:
            st.error(f"❌ No PDFs found in `{SOURCE_PDF_DIR}`")
            st.info("Please add PDF textbooks to the 'source_material_pdf' folder.")
            return
            
        selected_pdf = st.selectbox("📚 Choose Textbook", pdf_files)
        
        # Page Range for Textbook
        st.info("💡 **Anti-Hallucination Protocol:** Specify exact page range.")
        col1, col2 = st.columns(2)
        with col1:
            start_page = st.number_input("Start Page", min_value=1, value=1)
        with col2:
            end_page = st.number_input("End Page", min_value=1, value=5)

        # B. MARROW NOTES (The Style Reference)
        st.subheader("B. Marrow Notes (Style Ref)")
        st.info("Upload coaching notes here for formatting inspiration only. Facts come from the textbook.")
        marrow_file = st.file_uploader("Upload Marrow PDF (Optional)", type="pdf", key="marrow")

        st.markdown("---")
        st.header("2. Topic Details")
        topic_name = st.text_input("🏷️ Subtopic Name", placeholder="e.g., Rigor Mortis")

        st.markdown("---")
        generate_btn = st.button("🚀 IGNITE PIPELINE")

    # Main Display Area
    if generate_btn and topic_name and selected_pdf:
        pdf_path = os.path.join(SOURCE_PDF_DIR, selected_pdf)
        
        # Step 0: Extraction
        with st.status("🏗️ Initializing Content Engine...", expanded=True) as status:
            
            # --- 0. EXTRACT TEXT (TEXTBOOK) ---
            st.write(f"🔍 Reading **{selected_pdf}** (Pages {start_page}-{end_page})...")
            try:
                raw_text = extract_text_from_pdf(pdf_path, start_page, end_page)
                if len(raw_text.strip()) < 100:
                    status.update(label="⚠️ Extraction Failed!", state="error")
                    st.error("Text extracted is too short (<100 chars). Is this PDF scanned (image-only)? Try OCR.")
                    return
                st.write(f"✅ Extracted {len(raw_text)} characters from Textbook.")
                
                # --- EXTRACT TEXT (MARROW) ---
                raw_marrow = "MARROW NOTES NOT PROVIDED"
                if marrow_file:
                    st.write("🎨 Extracting Marrow style reference...")
                    raw_marrow = extract_text_from_upload(marrow_file)
                    st.write(f"✅ Extracted {len(raw_marrow)} characters from Marrow notes.")
                
                # Create Folder
                topic_path, diagrams_path = create_topic_folder(topic_name)
                st.write(f"📂 Workspace created: `{topic_path}`")

            except Exception as e:
                status.update(label="❌ Error reading PDF", state="error")
                st.error(str(e))
                return

            # --- START PIPELINE EXECUTION ---
            try:
                # Lazy Import Modules (Ensure all s1-s5 files are in /modules)
                from modules import s1_deep_learn
                from modules import s2_revise_mode
                from modules import s3_memory_forge
                from modules import s4_exam_intel
                from modules import s5_practice_mcqs

                # 1. DEEP LEARN MODE
                st.write("🧠 **[1/5] Running Deep Learn Mode** (Source of Truth)...")
                # UPDATED: Passing both raw_text (textbook) and raw_marrow
                dl_data = s1_deep_learn.run(topic_name, raw_text, raw_marrow, topic_path, diagrams_path)
                
                if dl_data:
                    st.write("✅ Deep Learn Generated.")
                    
                    # 2. REVISE MODE
                    st.write("⚡ **[2/5] Running Revise Mode** (Compression Engine)...")
                    s2_revise_mode.run(dl_data, topic_path)
                    st.write("✅ Revise Mode Generated.")

                    # 3. MEMORY FORGE
                    st.write("🔥 **[3/5] Running Memory Forge** (Active Recall)...")
                    s3_memory_forge.run(dl_data, topic_path)
                    st.write("✅ Memory Forge Generated.")

                    # 4. EXAM INTELLIGENCE
                    st.write("📊 **[4/5] Running Exam Intelligence** (PYQ Analysis)...")
                    s4_exam_intel.run(dl_data, topic_path)
                    st.write("✅ Exam Intel Generated.")

                    # 5. PRACTICE MCQs
                    st.write("🎯 **[5/5] Generating Practice MCQs** (Assessment)...")
                    mcq_data = s5_practice_mcqs.run(dl_data, topic_path)
                    st.write("✅ MCQs Generated.")

                    # --- FINAL SUCCESS ---
                    status.update(label="✅ All Pipelines Completed Successfully!", state="complete")
                    
                    st.divider()
                    st.success(f"🎉 **Content Generation Complete for: {topic_name}**")
                    
                    # --- DOWNLOAD SECTION (5 Columns) ---
                    st.markdown("### 📥 Download Assets")
                    
                    c1, c2, c3, c4, c5 = st.columns(5)
                    
                    # 1. Deep Learn
                    with c1:
                        if os.path.exists(os.path.join(topic_path, "Deep_Learn.pdf")):
                            with open(os.path.join(topic_path, "Deep_Learn.pdf"), "rb") as f:
                                st.download_button("📘 Deep Learn", f, file_name=f"{topic_name}_Deep.pdf", mime="application/pdf")

                    # 2. Revise Mode
                    with c2:
                        if os.path.exists(os.path.join(topic_path, "Revise_Mode.pdf")):
                            with open(os.path.join(topic_path, "Revise_Mode.pdf"), "rb") as f:
                                st.download_button("⚡ Revise Mode", f, file_name=f"{topic_name}_Revise.pdf", mime="application/pdf")

                    # 3. Memory Forge
                    with c3:
                        if os.path.exists(os.path.join(topic_path, "Memory_Forge.pdf")):
                            with open(os.path.join(topic_path, "Memory_Forge.pdf"), "rb") as f:
                                st.download_button("🔥 Memory Forge", f, file_name=f"{topic_name}_Forge.pdf", mime="application/pdf")

                    # 4. Exam Intel
                    with c4:
                        if os.path.exists(os.path.join(topic_path, "Exam_Intelligence.pdf")):
                            with open(os.path.join(topic_path, "Exam_Intelligence.pdf"), "rb") as f:
                                st.download_button("📊 Exam Intel", f, file_name=f"{topic_name}_Intel.pdf", mime="application/pdf")

                    # 5. MCQs (JSON)
                    with c5:
                        if os.path.exists(os.path.join(topic_path, "practice_mcqs.json")):
                            with open(os.path.join(topic_path, "practice_mcqs.json"), "rb") as f:
                                st.download_button("🎯 MCQs (JSON)", f, file_name=f"{topic_name}_MCQs.json", mime="application/json")

                    # --- PREVIEW MCQs ---
                    if mcq_data:
                        st.divider()
                        with st.expander("👁️ Preview Generated MCQs"):
                            for q in mcq_data.get('questions', [])[:5]:
                                st.markdown(f"**Q: {q['question']}**")
                                st.markdown(f"- A) {q['options']['A']}")
                                st.markdown(f"- B) {q['options']['B']}")
                                st.markdown(f"- C) {q['options']['C']}")
                                st.markdown(f"- D) {q['options']['D']}")
                                st.info(f"✅ Answer: {q['correct_option']} | {q['explanation']}")
                                st.markdown("---")

                else:
                    status.update(label="❌ Pipeline Failed at Step 1", state="error")

            except Exception as e:
                status.update(label="❌ Critical Pipeline Error", state="error")
                st.error(f"An error occurred: {e}")
                import traceback
                st.code(traceback.format_exc())

    elif generate_btn:
        st.warning("⚠️ Please select a textbook and enter a subtopic name.")

    else:
        # Idle State
        st.info("👈 Select a textbook from the sidebar to begin.")

if __name__ == "__main__":
    main()