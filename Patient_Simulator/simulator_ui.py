import streamlit as st
from simulator_engine import generate_patient_profile, chat_as_patient, evaluate_doctor

st.set_page_config(page_title="Virtual OSCE Simulator", page_icon="🏥", layout="wide")

# Custom CSS for the Electronic Health Record (EHR) look
st.markdown("""
    <style>
    .ehr-header {
        background-color: #0e1117;
        padding: 10px;
        border-bottom: 2px solid #4CAF50;
        font-family: 'Courier New', monospace;
    }
    .vitals-box {
        background-color: #262730;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
        font-family: 'Courier New', monospace;
        color: #00FF00;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🏥 Patient Consultation Simulator")
st.caption("Roleplay as a doctor. Take history, ask questions, and diagnose.")

# --- SESSION STATE ---
if 'patient' not in st.session_state:
    st.session_state['patient'] = None
if 'sim_history' not in st.session_state:
    st.session_state['sim_history'] = []
if 'consultation_over' not in st.session_state:
    st.session_state['consultation_over'] = False

# --- LOAD NEW PATIENT ---
def admit_patient():
    with st.spinner("Nurse is bringing in the next patient..."):
        profile = generate_patient_profile()
        st.session_state['patient'] = profile
        st.session_state['sim_history'] = []
        st.session_state['consultation_over'] = False
        
        # Initial greeting from patient
        greeting = f"Doctor... I'm feeling terrible. {profile['chief_complaint']}."
        st.session_state['sim_history'].append({"role": "assistant", "content": greeting})

# Start Button
if st.session_state['patient'] is None:
    if st.button("🔔 Call Next Patient", type="primary"):
        admit_patient()
        st.rerun()

# --- MAIN INTERFACE ---
if st.session_state['patient']:
    patient = st.session_state['patient']

    # --- SIDEBAR: PATIENT FILE (EHR) ---
    with st.sidebar:
        st.markdown('<div class="ehr-header">📁 PATIENT RECORD</div>', unsafe_allow_html=True)
        
        st.image("https://cdn-icons-png.flaticon.com/512/3063/3063823.png", width=100)
        
        st.subheader(f"{patient['name']}")
        st.write(f"**Age:** {patient['age']} | **Sex:** {patient['gender']}")
        st.write(f"**Occ:** {patient['occupation']}")
        
        st.divider()
        
        st.markdown("**VITALS (Triage Nurse Note):**")
        st.markdown(f"""
        <div class="vitals-box">
        BP: {patient['vitals']['BP']}<br>
        HR: {patient['vitals']['HR']}<br>
        Temp: {patient['vitals']['Temp']}<br>
        SpO2: {patient['vitals']['SpO2']}
        </div>
        """, unsafe_allow_html=True)
        
        st.write("**Medical History:**")
        st.info(patient['history'])
        
        st.divider()
        if st.button("🛑 End Consultation"):
            st.session_state['consultation_over'] = True
            st.rerun()

    # --- CHAT AREA ---
    # Display History
    for msg in st.session_state['sim_history']:
        avatar = "👨‍⚕️" if msg['role'] == "user" else "🤒"
        with st.chat_message(msg['role'], avatar=avatar):
            st.write(msg['content'])

    # Input Area
    if not st.session_state['consultation_over']:
        user_input = st.chat_input("Ask a question (e.g., 'How long have you had this pain?')")
        
        if user_input:
            # 1. User Message
            st.session_state['sim_history'].append({"role": "user", "content": user_input})
            with st.chat_message("user", avatar="👨‍⚕️"):
                st.write(user_input)
            
            # 2. Patient Response
            with st.chat_message("assistant", avatar="🤒"):
                with st.spinner("Patient is thinking..."):
                    response = chat_as_patient(st.session_state['sim_history'], patient, user_input)
                    st.write(response)
                    st.session_state['sim_history'].append({"role": "assistant", "content": response})
                    
                    # Force reload to update history properly
                    st.rerun()

    # --- EVALUATION REPORT ---
    else:
        st.divider()
        st.subheader("📋 Senior Doctor's Evaluation")
        with st.spinner("Grading your performance..."):
            report = evaluate_doctor(st.session_state['sim_history'], patient)
            st.success(f"**Correct Diagnosis was:** {patient['secret_diagnosis']}")
            st.markdown(report)
            
        if st.button("🔄 See Next Patient"):
            admit_patient()
            st.rerun()