import streamlit as st
from brain import master_agent, analyze_medical_image, transcribe_audio, generate_audio_response

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="MedAscend AI", page_icon="🩺", layout="wide")

st.markdown("""
    <style>
    .stTextArea textarea {font-size: 16px !important;}
    .stSelectbox div[data-baseweb="select"] {font-size: 16px !important;}
    </style>
""", unsafe_allow_html=True)

st.title("🩺 MedAscend: NEET PG Expert")
st.markdown("Multimodal AI: Text, Vision, and Voice.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Configuration")
    
    subjects = [
        "Global Search (Auto-Detect)", 
        "Anatomy", "Anesthesia", "Biochemistry", "Dermatology", "ENT", 
        "Forensic_Medicine", "Medicine", "Microbiology", "OBG", 
        "Ophthalmology", "Orthopaedics", "Pathology", "Pediatrics", 
        "Pharmacology", "Physiology", "PSM", "Psychiatry", "Radiology", "Surgery"
    ]
    
    selected_subject = st.selectbox("Select Subject Context:", subjects)
    backend_subject = None if selected_subject == "Global Search (Auto-Detect)" else selected_subject
    
    st.divider()
    
    st.subheader("🖼️ Vision Mode")
    uploaded_image = st.file_uploader("Upload Image", type=["jpg", "jpeg", "png"])
    
    st.divider()
    
    st.subheader("🎙️ Voice Mode")
    # This creates a native microphone button in the browser
    audio_input = st.audio_input("Record Question")

# --- MAIN LOGIC ---
query = st.text_area("Enter your medical query:", height=100, placeholder="Type here or use the microphone in sidebar...")

# 1. HANDLE AUDIO INPUT (Override text query if audio exists)
if audio_input is not None:
    with st.spinner("Transcribing Voice..."):
        # We read the audio file from the widget
        audio_bytes = audio_input.read()
        transcribed_text = transcribe_audio(audio_bytes)
        
        if "Error" in transcribed_text:
            st.error(transcribed_text)
        else:
            st.info(f"🎙️ You asked: **{transcribed_text}**")
            query = transcribed_text # Override the text input

# 2. TRIGGER BUTTON
# We trigger if button is clicked OR if audio was just recorded
trigger = st.button("🚀 Ask AI Doctor", type="primary") or (audio_input is not None)

if trigger:
    if not query.strip() and not uploaded_image:
        st.warning("Please enter a query, upload an image, or record audio.")
    else:
        # --- PATH 1: VISION MODE ---
        if uploaded_image:
            with st.spinner("Analyzing Image..."):
                st.image(uploaded_image, caption="Uploaded Image", width=300)
                bytes_data = uploaded_image.getvalue()
                try:
                    response_text = analyze_medical_image(bytes_data, query)
                    
                    st.subheader("💡 Vision Analysis")
                    st.markdown(response_text)
                    
                    # Generate Audio for the Vision Answer
                    audio_file = generate_audio_response(response_text)
                    if audio_file:
                        st.audio(audio_file, format="audio/mp3")
                        
                except Exception as e:
                    st.error(f"Vision Error: {str(e)}")

        # --- PATH 2: TEXT/AUDIO RAG MODE ---
        else:
            with st.spinner("Analyzing Textbooks..."):
                try:
                    response = master_agent(query, backend_subject)
                    
                    st.subheader("💡 Answer")
                    st.markdown(response["answer"])
                    
                    # --- AUDIO PLAYBACK ---
                    # We generate audio for the text answer automatically
                    with st.spinner("Generating Audio Response..."):
                        audio_file = generate_audio_response(response["answer"])
                        if audio_file:
                            st.audio(audio_file, format="audio/mp3")

                    # --- SOURCES ---
                    with st.expander("📚 View Textbook Sources & Citations"):
                        if response["sources"]:
                            for source in response["sources"]:
                                st.markdown(f"**Subject:** `{source['subject']}` | **Page:** `{source['page']}`\n*Source:* {source['source']}\n---")
                        else:
                            st.write("No direct textbook citations found.")
                            
                except Exception as e:
                    st.error(f"An error occurred: {str(e)}")