import streamlit as st
import os
import json
from ocr_engine import extract_text_with_ocr
from vector_db import create_knowledge_base, retrieve_context, audit_compliance_clause, generate_full_audit_report

# --- PAGE CONFIG ---
st.set_page_config(page_title="Fin-Audit AI", page_icon="🏦", layout="wide")

# --- CUSTOM CSS FOR "TECHY" LOOK ---
st.markdown("""
    <style>
    /* Hide default Streamlit watermarks BUT KEEP THE HEADER so the sidebar button works! */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Neon glowing buttons */
    .stButton>button {
        border: 1px solid #00d2ff;
        border-radius: 5px;
        color: #00d2ff;
        background-color: transparent;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        box-shadow: 0 0 15px #00d2ff;
        background-color: rgba(0, 210, 255, 0.1);
        color: white;
    }
    
    /* Style the dashboard cards */
    .metric-card {
        background-color: #111827;
        border: 1px solid #1f2937;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    </style>
""", unsafe_allow_html=True)

# --- SIDEBAR (CONTROLS & UPLOAD) ---
with st.sidebar:
    st.markdown("## ⚙️ System Controls")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    
    st.markdown("---")
    st.markdown("### 📄 Document Ingestion")
    uploaded_file = st.file_uploader("Upload Scanned PDF", type=["pdf"])
    
    if 'extracted_text' not in st.session_state:
        st.session_state.extracted_text = ""
        st.session_state.db_ready = False

    if st.button("🚀 Initialize System (OCR)", use_container_width=True):
        if uploaded_file is not None:
            with st.spinner("Initializing Deep Vision OCR..."):
                temp_pdf = "temp_uploaded.pdf"
                with open(temp_pdf, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                text = extract_text_with_ocr(temp_pdf)
                
                if os.path.exists(temp_pdf):
                    os.remove(temp_pdf)
                
                if "Error" in text:
                    st.error(text)
                else:
                    st.session_state.extracted_text = text
                    create_knowledge_base(text)
                    st.session_state.db_ready = True
                    st.success("System Initialized & Memorized!")
        else:
            st.warning("Upload a document first.")

# --- MAIN DASHBOARD AREA ---
st.title("🏦 CompliSense AI")
st.markdown("Enterprise-grade compliance analysis engine powered by RAG and Vision AI.")

# Only show the tools if a document has been uploaded and processed
if st.session_state.get('db_ready', False):
    
    # Create sleek Tabs for the UI
    tab1, tab2, tab3 = st.tabs(["📊 Auto-Audit Dashboard", "💬 Deep Query (Q&A)", "📝 Raw Document Data"])
    
    # --- TAB 1: AUTO AUDIT ---
    with tab1:
        st.markdown("### ⚡ One-Click Compliance Scan")
        if st.button("Generate Full Audit Report"):
            if api_key:
                with st.spinner("Scanning all clauses..."):
                    json_array_response = generate_full_audit_report(st.session_state.extracted_text, api_key)
                    
                    try:
                        clean_json = json_array_response.replace('```json', '').replace('```', '').strip()
                        clauses_data = json.loads(clean_json)
                        
                        # --- KPI METRICS ---
                        total_clauses = len(clauses_data)
                        compliant_count = sum(1 for c in clauses_data if isinstance(c, dict) and c.get('status') == 'COMPLIANT')
                        risk_count = total_clauses - compliant_count
                        
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Total Clauses Scanned", total_clauses)
                        col2.metric("✅ Compliant", compliant_count)
                        col3.metric("🚨 High/Medium Risk", risk_count)
                        st.markdown("---")
                        
                        # --- VISUAL CARDS ---
                        for clause in clauses_data:
                            if not isinstance(clause, dict):
                                continue
                            status = clause.get("status", "UNKNOWN")
                            icon = "✅" if status == "COMPLIANT" else "🚨" if status == "NON_COMPLIANT" else "⚠️"
                            
                            st.markdown(f"""
                            <div class="metric-card">
                                <h4>{icon} {clause.get('clause_name', 'Unknown Clause')}</h4>
                                <p><strong>Status:</strong> {status} | <strong>Risk Level:</strong> {clause.get('risk_level', 'N/A')}</p>
                                <p><em>{clause.get('reason', 'No reason provided.')}</em></p>
                            </div>
                            <br>
                            """, unsafe_allow_html=True)
                            
                    except Exception as e:
                        st.error("Failed to parse report.")
                        st.write("Raw Output:", json_array_response)
            else:
                st.error("Provide API Key in the sidebar.")
                
    # --- TAB 2: SPECIFIC Q&A ---
    with tab2:
        st.markdown("### 🔎 Query Specific Regulations")
        audit_question = st.text_input("Enter a specific compliance question:")
        
        if st.button("Run Deep Query"):
            if audit_question and api_key:
                with st.spinner("Searching vector space..."):
                    raw_context = retrieve_context(audit_question)
                    json_response = audit_compliance_clause(audit_question, raw_context, api_key)
                    
                    try:
                        clean_json = json_response.replace('```json', '').replace('```', '').strip()
                        data = json.loads(clean_json)
                        
                        st.json(data) # Displays beautiful expandable JSON
                        with st.expander("View Source Evidence"):
                            st.info(raw_context)
                    except Exception as e:
                        st.error("Failed to parse response.")
                        st.write("Raw Output:", json_response)
            else:
                st.warning("Provide a question and API Key.")
                
    # --- TAB 3: RAW DATA ---
    with tab3:
        st.markdown("### 📄 Extracted OCR Text")
        st.text_area("Read-Only Document Memory", st.session_state.extracted_text, height=400)

else:
    # If they haven't uploaded anything, show a sleek placeholder
    st.info("👈 Please upload a PDF and Initialize the System in the sidebar to begin.")