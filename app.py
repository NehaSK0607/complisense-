import streamlit as st
import os
import json
from datetime import datetime
from fpdf import FPDF
from ocr_engine import extract_text_with_ocr
from vector_db import create_knowledge_base, retrieve_context, audit_compliance_clause, generate_full_audit_report

# --- PAGE CONFIG ---
st.set_page_config(page_title="Fin-Audit AI | Enterprise", layout="wide")

# --- SESSION STATE FOR NAVIGATION ---
if 'current_page' not in st.session_state:
    st.session_state.current_page = "landing"

def navigate_to(page):
    st.session_state.current_page = page

# --- GOOGLE FONTS & FONTAWESOME ICONS ---
st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
""", unsafe_allow_html=True)

# --- ELECTRIC WAVE BACKGROUND (PERSISTENT & TRANSLUCENT) ---
st.markdown("""
    <div class="wave-bg"></div>
""", unsafe_allow_html=True)

# --- ELITE ENTERPRISE CSS ---
st.markdown("""
    <style>
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif !important; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stApp { background: transparent; }
    .wave-bg {
        position: fixed; top: 0; left: 0; right: 0; bottom: 0; z-index: -999;
        background-color: #0b0f19;
        background-image: 
            url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 320'%3E%3Cpath fill='none' stroke='%2300d2ff' stroke-width='1' stroke-opacity='0.15' d='M0,160L80,149.3C160,139,320,117,480,138.7C640,160,800,224,960,245.3C1120,267,1280,245,1360,234.7L1440,224'/%3E%3C/svg%3E"),
            url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 320'%3E%3Cpath fill='none' stroke='%2300d2ff' stroke-width='1.5' stroke-opacity='0.08' d='M0,224L80,213.3C160,203,320,181,480,192C640,203,800,245,960,250.7C1120,256,1280,224,1360,208L1440,192'/%3E%3C/svg%3E"),
            url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 320'%3E%3Cpath fill='none' stroke='%2300d2ff' stroke-width='2' stroke-opacity='0.03' d='M0,96L80,117.3C160,139,320,181,480,186.7C640,192,800,160,960,149.3C1120,139,1280,149,1360,154.7L1440,160'/%3E%3C/svg%3E");
        background-size: 200vw 100vh; background-repeat: repeat-x; animation: moveWaves 25s linear infinite;
    }
    @keyframes moveWaves { 0% { background-position: 0 0, 0 0, 0 0; } 100% { background-position: -200vw 0, -100vw 0, -150vw 0; } }
    @keyframes float1 { 0% { transform: translateY(0px); } 50% { transform: translateY(-8px); } 100% { transform: translateY(0px); } }
    @keyframes float2 { 0% { transform: translateY(0px); } 50% { transform: translateY(-12px); } 100% { transform: translateY(0px); } }
    
    .glass-card {
        background: rgba(17, 24, 39, 0.4); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 12px; padding: 35px; margin-bottom: 25px;
        box-shadow: 0 4px 20px 0 rgba(0, 0, 0, 0.2); text-align: center; transition: all 0.4s ease;
    }
    .glass-card:hover { border: 1px solid rgba(0, 210, 255, 0.3); background: rgba(17, 24, 39, 0.6); }
    .float-item-1 { animation: float1 7s ease-in-out infinite; }
    .float-item-2 { animation: float2 8s ease-in-out infinite; animation-delay: 2s; }
    .float-item-3 { animation: float1 7s ease-in-out infinite; animation-delay: 4s; }
    
    .cta-button>button {
        background: linear-gradient(135deg, #0052D4 0%, #4364F7 50%, #6FB1FC 100%); color: white; border: none;
        padding: 14px 28px; font-size: 16px; letter-spacing: 1px; text-transform: uppercase; border-radius: 6px;
        font-weight: 600; transition: all 0.3s ease; width: 100%; margin-top: 15px; margin-bottom: 40px;
    }
    .cta-button>button:hover { box-shadow: 0 4px 15px rgba(111, 177, 252, 0.4); transform: translateY(-2px); }
    .glow-text { text-align: center; font-size: 4rem; font-weight: 700; letter-spacing: -1px; color: #ffffff; margin-bottom: 5px; }
    .accent-text { color: #00d2ff; }
    </style>
""", unsafe_allow_html=True)

# --- PDF GENERATOR ENGINE ---
def create_pdf_report(clauses_data, total, low, med, high):
    class PDF(FPDF):
        def header(self):
            self.set_font('Helvetica', 'B', 16)
            self.set_text_color(0, 82, 212)
            self.cell(0, 10, 'Fin-Audit AI | Enterprise Compliance Report', 0, 1, 'C')
            self.set_draw_color(200, 200, 200)
            self.line(10, 22, 200, 22)
            self.ln(10)
        def footer(self):
            self.set_y(-15)
            self.set_font('Helvetica', 'I', 8)
            self.set_text_color(128)
            self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    pdf = PDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Clean text helper to avoid FPDF character crashes
    def clean_txt(t):
        return str(t).encode('latin-1', 'replace').decode('latin-1')

    # Executive Summary
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_text_color(40, 40, 40)
    pdf.cell(0, 10, f'Executive Summary - {datetime.now().strftime("%Y-%m-%d")}', 0, 1)
    
    pdf.set_font('Helvetica', '', 11)
    pdf.cell(0, 8, f'Total Clauses Scanned: {total}', 0, 1)
    pdf.cell(0, 8, f'Low Risk: {low}   |   Medium Risk: {med}   |   High Risk: {high}', 0, 1)
    pdf.ln(10)

    # Clause Breakdown
    for clause in clauses_data:
        if not isinstance(clause, dict): continue
        
        pdf.set_font('Helvetica', 'B', 12)
        pdf.set_text_color(20, 20, 20)
        pdf.multi_cell(0, 8, clean_txt(clause.get('clause_name', 'Unknown Clause')))
        
        status = clean_txt(clause.get('status', 'UNKNOWN'))
        risk = clean_txt(clause.get('risk_level', 'UNKNOWN')).upper()
        
        pdf.set_font('Helvetica', 'B', 10)
        if risk == 'HIGH': pdf.set_text_color(220, 38, 38)
        elif risk == 'MEDIUM': pdf.set_text_color(217, 119, 6)
        else: pdf.set_text_color(34, 197, 94)
        
        pdf.cell(0, 6, f'Status: {status} | Risk Level: {risk}', 0, 1)
        
        pdf.set_font('Helvetica', '', 10)
        pdf.set_text_color(80, 80, 80)
        pdf.multi_cell(0, 6, clean_txt(clause.get('reason', 'No reason provided.')))
        pdf.ln(5)

    return bytes(pdf.output())

# ==========================================
# PAGE 1: THE LANDING PAGE
# ==========================================
if st.session_state.current_page == "landing":
    st.markdown("""<style>[data-testid="collapsedControl"] {display: none;} [data-testid="stSidebar"] {display: none;}</style>""", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([2, 6, 2])
    with col2:
        st.markdown("<h1 class='glow-text'>Fin-Audit <span class='accent-text'>AI</span></h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-size: 1.2rem; font-weight: 300; color: #94a3b8; margin-bottom: 30px;'>Next-Generation Regulatory Compliance Engine.</p>", unsafe_allow_html=True)
        
        st.markdown('<div class="cta-button">', unsafe_allow_html=True)
        if st.button("Launch Audit Terminal", use_container_width=True):
            navigate_to("app")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("""<div class="glass-card float-item-1"><h3 style="color: #e2e8f0; font-weight: 600; margin-bottom: 12px;"><i class="fa-solid fa-crosshairs accent-text" style="margin-right: 10px;"></i> Objective</h3><p style="font-size: 1.05rem; font-weight: 300; color: #cbd5e1; line-height: 1.6;">An autonomous AI system that instantly scans dense financial and legal documents to identify regulatory risks and compliance breaches.</p></div>""", unsafe_allow_html=True)
        st.markdown("""<div class="glass-card float-item-2"><h3 style="color: #e2e8f0; font-weight: 600; margin-bottom: 12px;"><i class="fa-solid fa-microchip accent-text" style="margin-right: 10px;"></i> Architecture</h3><p style="font-size: 1.05rem; font-weight: 300; color: #cbd5e1; line-height: 1.6;">Combines Deep-Vision OCR for unstructured scans with a Semantic Vector Database and Gemini 2.5 Flash to eliminate hallucinations.</p></div>""", unsafe_allow_html=True)
        st.markdown("""<div class="glass-card float-item-3"><h3 style="color: #e2e8f0; font-weight: 600; margin-bottom: 12px;"><i class="fa-solid fa-sliders accent-text" style="margin-right: 10px;"></i> Deployment</h3><p style="font-size: 1.05rem; font-weight: 300; color: #cbd5e1; line-height: 1.6;">Upload the target PDF, allow the Vision Engine to map the unstructured data, and generate a structured risk scorecard.</p></div>""", unsafe_allow_html=True)

# ==========================================
# PAGE 2: THE MAIN APPLICATION
# ==========================================
elif st.session_state.current_page == "app":
    with st.sidebar:
        st.markdown('<div class="cta-button">', unsafe_allow_html=True)
        if st.button("Return to Home", use_container_width=True):
            navigate_to("landing")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
            
        st.markdown("---")
        st.markdown("### System Controls")
        api_key = st.text_input("Gemini API Key:", type="password")
        
        st.markdown("---")
        st.markdown("### Document Ingestion")
        uploaded_file = st.file_uploader("Upload Scanned PDF", type=["pdf"])
        
        if 'extracted_text' not in st.session_state:
            st.session_state.extracted_text = ""
            st.session_state.db_ready = False

        if st.button("Initialize System", use_container_width=True):
            if uploaded_file is not None:
                with st.spinner("Initializing Pipeline..."):
                    temp_pdf = "temp_uploaded.pdf"
                    with open(temp_pdf, "wb") as f: f.write(uploaded_file.getbuffer())
                    text = extract_text_with_ocr(temp_pdf)
                    if os.path.exists(temp_pdf): os.remove(temp_pdf)
                    
                    if "Error" in text:
                        st.error(text)
                    else:
                        st.session_state.extracted_text = text
                        create_knowledge_base(text)
                        st.session_state.db_ready = True
                        st.success("System Initialized.")
            else:
                st.warning("Upload a document first.")

    st.markdown("<h2 style='font-weight: 600; letter-spacing: -0.5px;'>Fin-Audit Terminal</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8; font-weight: 300; margin-bottom: 30px;'>Enterprise-grade compliance analysis engine.</p>", unsafe_allow_html=True)

    if st.session_state.get('db_ready', False):
        tab1, tab2, tab3 = st.tabs(["Auto-Audit Dashboard", "Deep Query", "Raw Data"])
        
        with tab1:
            st.markdown("<h4 style='font-weight: 500;'>Comprehensive Compliance Scan</h4>", unsafe_allow_html=True)
            if st.button("Generate Audit Report"):
                if api_key:
                    with st.spinner("Analyzing clauses..."):
                        json_array_response = generate_full_audit_report(st.session_state.extracted_text, api_key)
                        try:
                            clean_json = json_array_response.replace('```json', '').replace('```', '').strip()
                            clauses_data = json.loads(clean_json)
                            
                            valid_clauses = [c for c in clauses_data if isinstance(c, dict)]
                            total_clauses = len(valid_clauses)
                            high_risk_count = sum(1 for c in valid_clauses if c.get('risk_level', '').upper() == 'HIGH')
                            medium_risk_count = sum(1 for c in valid_clauses if c.get('risk_level', '').upper() == 'MEDIUM')
                            low_risk_count = sum(1 for c in valid_clauses if c.get('risk_level', '').upper() == 'LOW')
                            
                            col1, col2, col3, col4 = st.columns(4)
                            col1.metric("Total Clauses", total_clauses)
                            col2.metric("Low Risk", low_risk_count)
                            col3.metric("Medium Risk", medium_risk_count)
                            col4.metric("High Risk", high_risk_count)
                            st.markdown("---")
                            
                            for clause in valid_clauses:
                                status = clause.get("status", "UNKNOWN")
                                if status == "COMPLIANT": icon_html = '<i class="fa-solid fa-circle-check" style="color: #22c55e;"></i>'
                                elif status == "NON_COMPLIANT": icon_html = '<i class="fa-solid fa-circle-xmark" style="color: #ef4444;"></i>'
                                else: icon_html = '<i class="fa-solid fa-triangle-exclamation" style="color: #eab308;"></i>'
                                
                                risk_color = '#ef4444' if clause.get('risk_level') == 'HIGH' else '#eab308' if clause.get('risk_level') == 'MEDIUM' else '#22c55e'
                                
                                st.markdown(f"""
                                <div class="glass-card" style="text-align: left; padding: 25px; margin-bottom: 20px; animation: none;">
                                    <h4 style="color: #f8fafc; font-weight: 600; margin-top: 0;">{icon_html} {clause.get('clause_name', 'Unknown Clause')}</h4>
                                    <p style="margin-bottom: 8px; font-size: 0.95rem; color: #cbd5e1;"><strong>Status:</strong> {status} &nbsp;|&nbsp; <strong>Risk Level:</strong> <span style="color: {risk_color}; font-weight: 600;">{clause.get('risk_level', 'N/A')}</span></p>
                                    <p style="margin-bottom: 0; font-size: 0.95rem; color: #94a3b8; line-height: 1.5;">{clause.get('reason', 'No reason provided.')}</p>
                                </div>
                                """, unsafe_allow_html=True)
                            
                            # --- NEW: PDF DOWNLOAD BUTTON ---
                            st.markdown("<br>", unsafe_allow_html=True)
                            pdf_bytes = create_pdf_report(valid_clauses, total_clauses, low_risk_count, medium_risk_count, high_risk_count)
                            
                            st.download_button(
                                label="📥 Download Official PDF Report",
                                data=pdf_bytes,
                                file_name=f"Fin-Audit_Report_{datetime.now().strftime('%Y%m%d')}.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                                
                        except Exception as e:
                            st.error("Failed to parse report.")
                            st.write("Raw Output:", json_array_response)
                else:
                    st.error("Provide API Key in the sidebar.")
                    
        with tab2:
            st.markdown("<h4 style='font-weight: 500;'>Query Specific Regulations</h4>", unsafe_allow_html=True)
            audit_question = st.text_input("Enter a specific compliance question:")
            if st.button("Run Deep Query"):
                if audit_question and api_key:
                    with st.spinner("Searching vector space..."):
                        raw_context = retrieve_context(audit_question)
                        json_response = audit_compliance_clause(audit_question, raw_context, api_key)
                        try:
                            clean_json = json_response.replace('```json', '').replace('```', '').strip()
                            st.json(json.loads(clean_json))
                            with st.expander("View Source Evidence"): st.info(raw_context)
                        except: st.error("Failed to parse response.")
                else: st.warning("Provide a question and API Key.")
                    
        with tab3:
            st.markdown("<h4 style='font-weight: 500;'>Extracted OCR Text</h4>", unsafe_allow_html=True)
            st.text_area("Read-Only Document Memory", st.session_state.extracted_text, height=400)
    else:
        st.info("Please upload a PDF and Initialize the System in the sidebar to begin.")