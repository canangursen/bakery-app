import streamlit as st
import pandas as pd
import os
import time

st.set_page_config(layout="wide", page_title="Bakery Manager", page_icon="🥖", initial_sidebar_state="collapsed")

# --- Custom Styling ---
st.markdown("""
<style>
    .stExpander { border: 1px solid #ddd; border-radius: 8px; }
    .tag-red { background-color: #ffebee; color: #c62828; padding: 2px 6px; border-radius: 4px; font-weight: bold; margin-right: 5px; font-size: 0.9em; }
    .tag-green { background-color: #e8f5e9; color: #2e7d32; padding: 2px 6px; border-radius: 4px; font-weight: bold; font-size: 0.9em; margin-right: 5px; }
    .tag-yellow { background-color: #fffde7; color: #fbc02d; padding: 2px 6px; border-radius: 4px; font-weight: bold; border: 1px solid #f9a825; font-size: 0.9em; margin-right: 5px; }
    .tag-blue { background-color: #e3f2fd; color: #1565c0; padding: 2px 6px; border-radius: 4px; font-weight: bold; font-size: 0.9em; margin-right: 5px;}
    .tag-brown { background-color: #efebe9; color: #5d4037; padding: 2px 6px; border-radius: 4px; font-weight: bold; font-size: 0.9em; margin-right: 5px; border: 1px solid #d7ccc8; }
    .section-title { font-weight: bold; margin-top: 10px; margin-bottom: 5px; color: #333; }
</style>
""", unsafe_allow_html=True)

def refresh_data():
    # This runs the process.py script to update the CSV
    os.system("python3 process.py")
    st.cache_data.clear()
    time.sleep(1)
    st.rerun()

st.title("🥖 Bakery Product Manager")

# --- SIDEBAR ---
with st.sidebar:
    st.header("Upload")
    uploaded_files = st.file_uploader("Drop PDFs here", type="pdf", accept_multiple_files=True)
    if uploaded_files:
        if not os.path.exists("pdfs"): os.makedirs("pdfs")
        for uploaded_file in uploaded_files:
            with open(os.path.join("pdfs", uploaded_file.name), "wb") as f:
                f.write(uploaded_file.getbuffer())
        if st.button("Process & Update"):
            with st.spinner("Processing..."):
                refresh_data()
    
    st.divider()
    
    # Load Data for Filters
    if os.path.exists("products.csv"):
        # Read CSV (Ensure 'Reference' is read as text to keep leading zeros)
        df = pd.read_csv("products.csv", sep=None, engine='python', dtype={'Reference': str}).fillna("")
        
        st.subheader("Filters")
        search = st.text_input("Search (Name, E-number...)", placeholder="e.g. E471, Palm, Milk")
        
        st.markdown("**Category:**")
        cat_filter = st.multiselect("Select Category", df['Category'].unique(), default=df['Category'].unique())
        
        st.markdown("**Ingredients:**")
        lactose_filter = st.checkbox("🥛 Lactose Free Only")
        palm_filter = st.checkbox("🌴 No Palm Oil")
        
        # New Filters
        st.markdown("**Claims:**")
        sourdough_filter = st.checkbox("🍞 Contiene Masa Madre")
        protein_filter = st.checkbox("💪 Fuente de Proteínas")
        fiber_filter = st.checkbox("🌾 Fuente de Fibra")
        
    else:
        df = pd.DataFrame()
        cat_filter = []
        lactose_filter = False
        palm_filter = False
        sourdough_filter = False
        protein_filter = False
        fiber_filter = False

# --- MAIN LOGIC ---
if not df.empty:
    # 1. Category Filter
    mask = df['Category'].isin(cat_filter)
    
    # 2. Ingredient Checkbox Filters
    if lactose_filter: mask = mask & (df['LactoseFree'] == 'Yes')
    # Filter OUT Palm Oil if checked (looks for "Palm" or "Palma")
    if palm_filter: mask = mask & (~df['Oils'].str.contains("Palm", case=False)) & (~df['Oils'].str.contains("Palma", case=False))
    
    # 3. New Claim Filters
    if sourdough_filter: mask = mask & (df['Contiene masa madre'] == 'Yes')
    if protein_filter: mask = mask & (df['Fuente de proteinas'] == 'Yes')
    if fiber_filter: mask = mask & (df['Fuente de fibra'] == 'Yes')
    
    # 4. Search Filter
    if search:
        s = search.lower()
        mask = mask & (
            df['Name'].str.lower().str.contains(s) | 
            df['Ingredients'].str.lower().str.contains(s) |
            df['Additives'].str.lower().str.contains(s) |
            df['Reference'].str.contains(s)
        )
    
    results = df[mask]
    st.write(f"Found {len(results)} products")

    # --- DISPLAY CARDS ---
    for idx, row in results.iterrows():
        label = f"[{row['Reference']}] {row['Name']}"
        with st.expander(label):
            c1, c2, c3 = st.columns([2, 1, 1])
            
            # --- Column 1: Ingredients & Oils ---
            with c1:
                st.markdown("**Ingredients:**")
                st.caption(row['Ingredients'])
                st.markdown(f"**🛢️ Oils:** {row['Oils']}")

            # --- Column 2: Health Stats & Highlights ---
            with c2:
                st.markdown("**✨ Highlights:**")
                badges_html = ""
                # Add badges for the new features
                if row['Contiene masa madre'] == 'Yes':
                    badges_html += "<span class='tag-brown'>Masa Madre</span>"
                if row['Fuente de proteinas'] == 'Yes':
                    badges_html += "<span class='tag-green'>Protein</span>"
                if row['Fuente de fibra'] == 'Yes':
                    badges_html += "<span class='tag-yellow'>Fiber</span>"
                
                if badges_html:
                    st.markdown(badges_html, unsafe_allow_html=True)
                else:
                    st.caption("-")

                st.markdown("**🧂 Salt:**")
                st.write(f"{row['Salt']}")
                
                st.markdown("**🧪 Artificials (E-Numbers):**")
                if row['Additives'] != "None":
                    # Show E-numbers as little blue badges
                    badges = "".join([f"<span class='tag-blue'>{x}</span>" for x in row['Additives'].split(", ")])
                    st.markdown(badges, unsafe_allow_html=True)
                else:
                    st.write("None found")

            # --- Column 3: Allergens & Alerts ---
            with c3:
                st.markdown("**⚠️ Allergens:**")
                if row['Allergens'] != "None Detected":
                    # Show Allergens as red badges
                    badges = "".join([f"<span class='tag-red'>{x}</span>" for x in row['Allergens'].split(", ")])
                    st.markdown(badges, unsafe_allow_html=True)
                else:
                    st.markdown("<span class='tag-green'>Safe</span>", unsafe_allow_html=True)
                
                # Lactose Check
                if row['LactoseFree'] == 'Yes':
                    st.markdown("<br>✅ **Lactose Free**", unsafe_allow_html=True)

                st.divider()
                
                # --- FIXED DOWNLOAD BUTTON ---
                pdf_path = os.path.join("pdfs", row['Filename'])
                if os.path.exists(pdf_path):
                    with open(pdf_path, "rb") as pdf_file:
                        st.download_button(
                            label="📄 Download PDF",
                            data=pdf_file,
                            file_name=row['Filename'],
                            mime="application/pdf",
                            key=f"btn_{idx}"
                        )
                else:
                    st.caption(f"PDF missing ({row['Filename']})")

else:
    st.info("Upload PDFs to start.")