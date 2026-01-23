import streamlit as st
import time

# --- ERROR HANDLING WRAPPER ---
try:
    from case_engine import generate_case
except ImportError as e:
    st.error(f"❌ Critical Import Error: {e}")
    st.stop()
except Exception as e:
    st.error(f"❌ Script Error: {e}")
    st.stop()

st.set_page_config(page_title="Clinical Detective", page_icon="🕵️", layout="centered")

# Custom CSS for Professional Question Bank Look
st.markdown("""
    <style>
    .story-box {
        padding: 25px;
        background-color: #f8f9fa;
        border-radius: 12px;
        border-left: 6px solid #007bff;
        font-size: 18px;
        color: #212529;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
    .question-box {
        font-size: 20px;
        font-weight: bold;
        color: #0e1117;
        margin-bottom: 10px;
    }
    .success-box {
        padding: 20px; background-color: #d1e7dd; color: #0f5132; 
        border-radius: 10px; text-align: center; border: 1px solid #badbcc;
    }
    .fail-box {
        padding: 15px; background-color: #f8d7da; color: #842029; 
        border-radius: 10px; text-align: center; border: 1px solid #f5c2c7;
    }
    div[class*="stRadio"] > label > div[data-testid="stMarkdownContainer"] > p {
        font-size: 18px;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🕵️ Clinical Case Challenge")
st.caption("Read the vignette. Analyze the hints. Choose the best answer.")

# --- SESSION STATE ---
if 'case_data' not in st.session_state: st.session_state['case_data'] = None
if 'hints_revealed' not in st.session_state: st.session_state['hints_revealed'] = 0
if 'game_over' not in st.session_state: st.session_state['game_over'] = False
if 'user_won' not in st.session_state: st.session_state['user_won'] = False
if 'selected_option' not in st.session_state: st.session_state['selected_option'] = None

# --- LOAD LOGIC ---
def load_new_case():
    with st.spinner("🏥 Fetching new patient file..."):
        data = generate_case()
        if "error" in data:
            st.error(f"Error: {data['error']}")
        else:
            st.session_state['case_data'] = data
            st.session_state['hints_revealed'] = 0
            st.session_state['game_over'] = False
            st.session_state['user_won'] = False
            st.session_state['selected_option'] = None
            st.rerun()

# --- START SCREEN ---
if st.session_state['case_data'] is None:
    st.info("Ready to solve complex clinical cases?")
    if st.button("🏁 Start Quiz", type="primary"):
        load_new_case()

# --- GAME INTERFACE ---
else:
    case = st.session_state['case_data']
    
    # 1. STORY & QUESTION
    st.markdown(f'<div class="story-box">{case["patient_story"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="question-box">Q. {case["question"]}</div>', unsafe_allow_html=True)

    # 2. HINTS
    if not st.session_state['game_over']:
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.session_state['hints_revealed'] < 1:
                if st.button("💡 Hint 1"): st.session_state['hints_revealed'] = 1; st.rerun()
            else:
                st.info(f"{case['hints']['hint_1']}")

        with c2:
            if st.session_state['hints_revealed'] >= 1:
                if st.session_state['hints_revealed'] < 2:
                    if st.button("🔍 Hint 2"): st.session_state['hints_revealed'] = 2; st.rerun()
                else:
                    st.warning(f"{case['hints']['hint_2']}")
            else:
                st.button("🔒 Hint 2", disabled=True)

        with c3:
            if st.session_state['hints_revealed'] >= 2:
                if st.session_state['hints_revealed'] < 3:
                    if st.button("🚨 Hint 3"): st.session_state['hints_revealed'] = 3; st.rerun()
                else:
                    st.error(f"{case['hints']['hint_3']}")
            else:
                st.button("🔒 Hint 3", disabled=True)
    
    st.divider()

    # 3. MCQ OPTIONS
    opts = case['options']
    
    # Create a nice format for options like "Option Text (A)"
    # We map them back to 'a', 'b', 'c', 'd' for checking
    options_map = {
        f"{opts['a']}": 'a',
        f"{opts['b']}": 'b',
        f"{opts['c']}": 'c',
        f"{opts['d']}": 'd'
    }
    
    # Display Radio Buttons
    # If game is over, we disable interaction
    choice = st.radio(
        "Select your answer:",
        list(options_map.keys()),
        index=None,
        disabled=st.session_state['game_over']
    )

    # 4. SUBMIT BUTTON
    if not st.session_state['game_over']:
        if st.button("Submit Answer", type="primary"):
            if not choice:
                st.warning("Please select an option first.")
            else:
                user_key = options_map[choice]
                correct_key = case['correct_option']
                
                st.session_state['game_over'] = True
                if user_key == correct_key:
                    st.session_state['user_won'] = True
                else:
                    st.session_state['user_won'] = False
                st.rerun()

    # 5. RESULT & EXPLANATION
    if st.session_state['game_over']:
        
        correct_text = case['options'][case['correct_option']]
        
        if st.session_state['user_won']:
            st.markdown(f'<div class="success-box"><h3>🎉 Correct!</h3>The answer is <b>{correct_text}</b></div>', unsafe_allow_html=True)
            st.balloons()
        else:
            st.markdown(f'<div class="fail-box"><h3>❌ Incorrect</h3>The correct answer was: <b>{correct_text}</b></div>', unsafe_allow_html=True)
        
        st.write("---")
        st.markdown("### 👨‍🏫 Explanation")
        st.info(case['explanation'])
        
        st.write("")
        if st.button("➡️ Next Case", type="primary"):
            load_new_case()