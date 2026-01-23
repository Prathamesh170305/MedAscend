import streamlit as st
import pandas as pd
import requests

st.set_page_config(layout="wide", page_title="MedAscend Data Dashboard")

# --- CSS FOR MODERN UI ---
st.markdown("""
    <style>
    /* Card Container */
    .st-emotion-cache-1r6slb0 {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    /* Headers */
    h3 { color: #0f172a; font-weight: 700; margin-bottom: 5px; }
    h4 { color: #334155; font-size: 16px; font-weight: 600; margin-top: 15px; }
    
    /* Tags */
    .high-yield {
        background-color: #fef9c3; color: #854d0e; 
        padding: 2px 6px; border-radius: 4px; font-size: 12px; font-weight: bold; border: 1px solid #fde047;
    }
    .warning-tag {
        background-color: #fee2e2; color: #991b1b;
        padding: 2px 6px; border-radius: 4px; font-size: 12px; font-weight: bold; border: 1px solid #fca5a5;
    }
    
    /* Table Styling overrides */
    thead tr th:first-child { display:none }
    tbody th { display:none }
    </style>
""", unsafe_allow_html=True)

st.title("📊 Clinical Data Hub")
st.caption("Live extraction from Medical Textbooks via MedAscend API")

# --- INPUTS ---
with st.container():
    c1, c2, c3 = st.columns([2, 3, 1])
    with c1:
        subject = st.selectbox("Subject", ["Medicine", "Surgery", "Pathology", "Pharmacology"])
    with c2:
        subtopic = st.text_input("Topic", "Myocardial Infarction")
    with c3:
        st.write("") 
        st.write("")
        gen_btn = st.button("🚀 Fetch Data", type="primary", use_container_width=True)

# --- DISPLAY LOGIC ---
if gen_btn:
    with st.spinner("Analyzing high-yield data points..."):
        try:
            # CALL YOUR API
            response = requests.post(
                "http://localhost:8000/generate_the_data",
                json={"subject": subject, "subtopic": subtopic}
            )
            data = response.json()
            
            # --- 1. MASTER TABLE ---
            st.divider()
            st.subheader(f"📌 {data['master_table']['title']}")
            
            # Convert to DataFrame for pretty rendering
            mt = data['master_table']
            # Separate data from tags
            clean_rows = [r[:-1] for r in mt['rows']]
            tags = [r[-1] for r in mt['rows']]
            
            df = pd.DataFrame(clean_rows, columns=mt['headers'])
            
            # Add a 'Note' column based on tags
            df['Note'] = tags
            
            # Render interactive table
            st.dataframe(
                df, 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Note": st.column_config.TextColumn(
                        "Yield",
                        help="⭐ = High Yield, ⚠️ = Warning",
                        width="small"
                    )
                }
            )

            # --- 2. COMPARISON (Side by Side) ---
            if data['comparison'].get('exists'):
                st.write("")
                st.subheader(f"⚖️ {data['comparison']['title']}")
                
                comp = data['comparison']
                col_a, col_b = st.columns(2)
                
                # Render as colorful cards instead of boring table
                with col_a:
                    st.info(f"**{comp['headers'][0]}**")
                    for row in comp['rows']:
                        st.write(f"• {row[0]}")
                        
                with col_b:
                    st.success(f"**{comp['headers'][1]}**")
                    for row in comp['rows']:
                        st.write(f"• {row[1]}")

            # --- 3. KEY DATA LISTS (Grid Layout) ---
            st.write("")
            st.write("")
            st.subheader("🔢 Clinical Features & Complications")
            
            key_lists = data.get('key_lists', [])
            # Create grid of 3 columns
            cols = st.columns(3)
            
            for i, item in enumerate(key_lists):
                with cols[i % 3]:
                    with st.container(border=True):
                        st.markdown(f"#### {item['icon']} {item['title']}")
                        for sub in item['items']:
                            # Custom HTML for badges
                            badge = ""
                            if "⭐" in sub['tag']:
                                badge = '<span class="high-yield">HY</span>'
                            elif "⚠️" in sub['tag']:
                                badge = '<span class="warning-tag">ALERT</span>'
                                
                            st.markdown(f"**{sub['name']}**")
                            st.markdown(f"<small>{sub['detail']} {badge}</small>", unsafe_allow_html=True)
                            st.divider()

            # --- 4. TOOLKIT LINKS ---
            st.write("")
            st.subheader("📁 Reference Toolkit")
            
            tk_cols = st.columns(4)
            for i, link in enumerate(data.get('toolkit', [])):
                with tk_cols[i % 4]:
                    st.link_button(
                        label=f"🔗 {link['link']}", 
                        url="#", # In real app, this would be a real link
                        help=link['desc'],
                        use_container_width=True
                    )
                    st.caption(link['desc'])

        except Exception as e:
            st.error(f"Error fetching data: {e}")
            st.write("Make sure `main.py` is running on port 8000.")