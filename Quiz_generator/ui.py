import streamlit as st
import time
from quiz_engine import generate_quiz_data, generate_major_test

st.set_page_config(page_title="MedAscend Exam Portal", page_icon="🏥", layout="wide")

# --- CSS FOR EXAM INTERFACE ---
st.markdown("""
<style>
    .question-header {font-size: 22px; font-weight: bold; color: #2c3e50;}
    .timer-box {font-size: 20px; font-weight: bold; color: #e74c3c; border: 2px solid #e74c3c; padding: 10px; border-radius: 5px; text-align: center;}
    .nav-btn-grid {display: flex; flex-wrap: wrap; gap: 5px;}
    .nav-btn {
        width: 35px; height: 35px; border-radius: 5px; border: 1px solid #ccc;
        text-align: center; vertical-align: middle; line-height: 35px; font-size: 12px; cursor: pointer;
    }
    .nav-visited {background-color: #e74c3c; color: white;} /* Red for visited/unanswered */
    .nav-answered {background-color: #2ecc71; color: white;} /* Green for answered */
    .nav-current {border: 2px solid #3498db; font-weight: bold;}
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR CONFIGURATION ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3063/3063823.png", width=50)
    st.title("MedAscend Exam")
    
    mode = st.radio("Select Mode", ["Quick Topic Quiz", "Major Mock Test (NEET PG)"])
    
    subjects_list = [
        "Anatomy", "Anesthesia", "Biochemistry", "Dermatology", "ENT", 
        "Forensic_Medicine", "Medicine", "Microbiology", "OBG", 
        "Ophthalmology", "Orthopaedics", "Pathology", "Pediatrics", 
        "Pharmacology", "Physiology", "PSM", "Psychiatry", "Radiology", "Surgery"
    ]

# --- MODE 1: QUICK QUIZ (Legacy) ---
if mode == "Quick Topic Quiz":
    st.subheader("⚡ Quick Topic Practice")
    with st.form("quick_quiz"):
        sub = st.selectbox("Subject", subjects_list)
        top = st.text_input("Topic (Optional)")
        num = st.slider("Questions", 3, 20, 5)
        submitted = st.form_submit_button("Start Practice")
        
    if submitted:
        with st.spinner("Generating..."):
            data = generate_quiz_data(sub, top, num)
            if "error" in data:
                st.error(data['error'])
            else:
                st.session_state['quiz_data'] = data
                st.session_state['mode'] = 'quick'
                st.session_state['submitted'] = False
                st.session_state['answers'] = {}

# --- MODE 2: MAJOR MOCK TEST ---
elif mode == "Major Mock Test (NEET PG)":
    st.subheader("🏆 Major Mock Test (Simulation)")
    
    with st.expander("⚙️ Exam Configuration", expanded=True):
        selected_subs = st.multiselect("Select Subjects", subjects_list, default=subjects_list[:5]) # Default first 5 for speed
        total_q = st.number_input("Total Questions", min_value=10, max_value=200, value=20, step=10) # Default 20 for demo speed
        st.caption(f"Note: Generating {total_q} questions takes approx {total_q * 1.5} seconds.")
        
        if st.button("🚀 Initialize Mock Exam", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            def update_prog(p, text):
                progress_bar.progress(p)
                status_text.text(text)
                
            data = generate_major_test(selected_subs, total_q, update_prog)
            
            progress_bar.empty()
            status_text.empty()
            
            if "error" in data:
                st.error(data['error'])
            else:
                st.session_state['quiz_data'] = data
                st.session_state['mode'] = 'major'
                st.session_state['current_q'] = 0 # Index of current question
                st.session_state['answers'] = {}
                st.session_state['submitted'] = False
                st.rerun()

# --- RENDER EXAM INTERFACE ---
if 'quiz_data' in st.session_state:
    data = st.session_state['quiz_data']
    
    # ---------------- QUICK MODE RENDER ----------------
    if st.session_state['mode'] == 'quick':
        st.divider()
        st.markdown(f"### Topic: {data['topic']}")
        for i, q in enumerate(data['questions']):
            st.markdown(f"**Q{i+1}: {q['question']}**")
            opt = q['options']
            sel = st.radio(f"Opt {i}", opt, key=f"q{i}", label_visibility="collapsed", disabled=st.session_state['submitted'])
            if sel: st.session_state['answers'][i] = sel
            
            if st.session_state['submitted']:
                if sel == q['correct_answer']:
                    st.success(f"Correct! {q['explanation']}")
                else:
                    st.error(f"Wrong. Correct: {q['correct_answer']}\n{q['explanation']}")
            st.write("---")
            
        if not st.session_state['submitted']:
            if st.button("Submit"):
                st.session_state['submitted'] = True
                st.rerun()
        else:
            if st.button("New Quiz"):
                del st.session_state['quiz_data']
                st.rerun()

    # ---------------- MAJOR MODE RENDER (CBT Style) ----------------
    elif st.session_state['mode'] == 'major':
        questions = data['questions']
        curr_idx = st.session_state['current_q']
        curr_q = questions[curr_idx]
        
        # -- Top Bar --
        c1, c2, c3 = st.columns([1, 4, 1])
        with c1:
            st.markdown(f"**Q {curr_idx + 1} / {len(questions)}**")
        with c3:
            st.markdown(f"<div class='timer-box'>03:29:00</div>", unsafe_allow_html=True) # Static timer for now

        st.progress((curr_idx + 1) / len(questions))
        
        # -- Main Question Layout --
        col_q, col_nav = st.columns([3, 1])
        
        with col_q:
            st.markdown(f"<div class='question-header'>{curr_q['question']}</div>", unsafe_allow_html=True)
            st.caption(f"Subject: {curr_q.get('subject', 'General')} | Topic: {curr_q.get('topic', 'General')}")
            
            # Options
            opts = curr_q['options']
            # Check existing answer
            prev_ans = st.session_state['answers'].get(curr_idx, None)
            
            # Radio with no default if not answered
            choice = st.radio("Select Option:", opts, index=opts.index(prev_ans) if prev_ans in opts else None, key=f"major_{curr_idx}")
            
            if choice:
                st.session_state['answers'][curr_idx] = choice

            st.write("")
            st.write("")
            
            # Navigation Buttons
            b1, b2, b3 = st.columns(3)
            if b1.button("⬅️ Previous") and curr_idx > 0:
                st.session_state['current_q'] -= 1
                st.rerun()
                
            if b3.button("Next ➡️") and curr_idx < len(questions) - 1:
                st.session_state['current_q'] += 1
                st.rerun()
                
        # -- Right Sidebar: Question Palette --
        with col_nav:
            st.write("**Question Palette**")
            # Create a simple grid visualization
            # (In a real app, we'd use buttons, but Streamlit buttons refresh page. 
            #  Using simple color coding text for now to avoid complexity)
            
            html_grid = "<div class='nav-btn-grid'>"
            for i in range(len(questions)):
                status_color = "#eee" # Default
                if i == curr_idx:
                    border = "2px solid blue"
                else:
                    border = "1px solid #ccc"
                
                if i in st.session_state['answers']:
                    bg = "#2ecc71" # Green
                    col = "white"
                else:
                    bg = "#f0f2f6"
                    col = "black"
                    
                html_grid += f"<div style='background-color:{bg}; color:{col}; border:{border}; width:30px; height:30px; text-align:center; margin:2px; display:inline-block; line-height:30px;'>{i+1}</div>"
            html_grid += "</div>"
            st.markdown(html_grid, unsafe_allow_html=True)
            
            st.write("---")
            if st.button("🔴 Submit Final Test", type="primary"):
                st.session_state['submitted'] = True
                
        # -- Results Overlay (If Submitted) --
        if st.session_state.get('submitted', False):
            st.markdown("### 📊 Test Results")
            score = 0
            for i, q in enumerate(questions):
                user_a = st.session_state['answers'].get(i, None)
                if user_a == q['correct_answer']:
                    score += 1
            
            st.markdown(f"## You Scored: {score} / {len(questions)}")
            
            with st.expander("View Detailed Solutions"):
                for i, q in enumerate(questions):
                    u_ans = st.session_state['answers'].get(i, "Not Answered")
                    color = "green" if u_ans == q['correct_answer'] else "red"
                    st.markdown(f"**Q{i+1}: {q['question']}**")
                    st.markdown(f"Your Ans: :{color}[{u_ans}] | Correct: :green[{q['correct_answer']}]")
                    st.info(f"Explanation: {q['explanation']}")
                    st.write("---")
            
            if st.button("Close Exam"):
                del st.session_state['quiz_data']
                st.rerun()

else:
    st.info("👈 Select a Mode from the Sidebar to begin.")