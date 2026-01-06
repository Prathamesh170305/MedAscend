import streamlit as st
from flashcard_engine import generate_flashcards

st.set_page_config(page_title="MedAscend Flashcards", page_icon="🗂️", layout="centered")

# --- CUSTOM CSS FOR CARD UI ---
st.markdown("""
<style>
    .flashcard-container {
        display: flex;
        justify_content: center;
        align-items: center;
        height: 300px;
        background-color: white;
        border: 2px solid #e0e0e0;
        border-radius: 15px;
        box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2);
        margin-bottom: 20px;
        text-align: center;
        padding: 30px;
        cursor: pointer;
        transition: 0.3s;
    }
    .flashcard-container:hover {
        box-shadow: 0 8px 16px 0 rgba(0,0,0,0.2);
        border-color: #3498db;
    }
    .card-text {
        font-size: 24px;
        font-weight: bold;
        color: #2c3e50;
    }
    .card-label {
        color: #7f8c8d;
        font-size: 14px;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 10px;
    }
    .card-back {
        color: #2980b9; /* Blue text for answer */
    }
</style>
""", unsafe_allow_html=True)

st.title("🗂️ Active Recall Flashcards")

# --- SIDEBAR ---
with st.sidebar:
    st.header("Deck Settings")
    subjects = [
        "Anatomy", "Anesthesia", "Biochemistry", "Dermatology", "ENT", 
        "Forensic_Medicine", "Medicine", "Microbiology", "OBG", 
        "Ophthalmology", "Orthopaedics", "Pathology", "Pediatrics", 
        "Pharmacology", "Physiology", "PSM", "Psychiatry", "Radiology", "Surgery"
    ]
    sub = st.selectbox("Subject", subjects)
    topic = st.text_input("Topic", "Stomach Bed")
    num = st.slider("Number of Cards", 3, 20, 5)
    
    if st.button("Generate Deck", type="primary"):
        with st.spinner("Writing Flashcards..."):
            cards = generate_flashcards(sub, topic, num)
            if isinstance(cards, dict) and "error" in cards:
                st.error(cards['error'])
            else:
                st.session_state['flashcards'] = cards
                st.session_state['current_card_idx'] = 0
                st.session_state['is_flipped'] = False
                st.rerun()

# --- MAIN UI ---
if 'flashcards' in st.session_state:
    deck = st.session_state['flashcards']
    idx = st.session_state['current_card_idx']
    
    # Progress Bar
    progress = (idx + 1) / len(deck)
    st.progress(progress)
    st.caption(f"Card {idx + 1} of {len(deck)}")

    # Get Current Card Data
    card_data = deck[idx]
    is_flipped = st.session_state['is_flipped']
    
    # --- RENDER CARD ---
    # We switch content based on state
    if not is_flipped:
        # FRONT SIDE
        html_content = f"""
        <div class="flashcard-container">
            <div>
                <div class="card-label">Question</div>
                <div class="card-text">{card_data['front']}</div>
            </div>
        </div>
        """
    else:
        # BACK SIDE
        html_content = f"""
        <div class="flashcard-container" style="border-color: #2ecc71;">
            <div>
                <div class="card-label">Answer</div>
                <div class="card-text card-back">{card_data['back']}</div>
            </div>
        </div>
        """

    # Display the Card
    st.markdown(html_content, unsafe_allow_html=True)

    # --- CONTROLS ---
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        # The Flip Button
        btn_text = "Show Answer 🔄" if not is_flipped else "Show Question 🔄"
        if st.button(btn_text, use_container_width=True):
            st.session_state['is_flipped'] = not st.session_state['is_flipped']
            st.rerun()

    # Navigation Buttons
    c_prev, c_next = st.columns(2)
    
    with c_prev:
        if idx > 0:
            if st.button("⬅️ Previous Card"):
                st.session_state['current_card_idx'] -= 1
                st.session_state['is_flipped'] = False # Reset flip
                st.rerun()
                
    with c_next:
        if idx < len(deck) - 1:
            if st.button("Next Card ➡️"):
                st.session_state['current_card_idx'] += 1
                st.session_state['is_flipped'] = False # Reset flip
                st.rerun()
        else:
            if st.button("Finish Deck 🏁"):
                st.success("Great job! You reviewed all cards.")
                if st.button("Close Deck"):
                    del st.session_state['flashcards']
                    st.rerun()

else:
    st.info("👈 Generate a deck from the sidebar to start studying.")