import streamlit as st
import os
import json
from ocr_engine import extract_text_with_ocr
from vector_db import create_knowledge_base, retrieve_context, audit_compliance_clause

st.set_page_config(page_title="Fin-Compliance AI", layout="wide")

st.title("🏦 Financial Compliance AI Auditor")
st.write("Upload scanned financial documents, invoices, or contracts to audit them for regulatory compliance.")

# --- API KEY ---
api_key = st.text_input("Enter your Gemini API Key:", type="password")

# --- STEP 1: SECURE UPLOAD & OCR ---
st.header("1. Upload Document (OCR & Memory)")
uploaded_file = st.file_uploader("Upload a scanned PDF", type=["pdf"])

if 'extracted_text' not in st.session_state:
    st.session_state.extracted_text = ""

if st.button("Run OCR & Build Database", type="primary"):
    if uploaded_file is not None:
        with st.spinner("Running PaddleOCR... (this might take a minute for heavy scans!)"):
            
            # Temporarily save the file so PyMuPDF can read it
            temp_pdf = "temp_uploaded.pdf"
            with open(temp_pdf, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # Run the heavy-duty OCR Engine
            text = extract_text_with_ocr(temp_pdf)
            
            # Delete the file immediately for security!
            if os.path.exists(temp_pdf):
                os.remove(temp_pdf)
            
            if "Error" in text:
                st.error(text)
            else:
                st.session_state.extracted_text = text
                db_status = create_knowledge_base(text)
                st.success(f"OCR Complete! {db_status}")
                with st.expander("View Raw OCR Text (See what the AI saw)"):
                    st.write(text[:1500] + "... [Text truncated]")
    else:
        st.warning("Please upload a PDF first.")

# --- STEP 2: AUDIT COMPLIANCE ---
st.header("2. Run Compliance Audit")
audit_question = st.text_input("Enter the regulation to check (e.g., 'Are user passwords encrypted with AES-256?'):")

if st.button("Audit Document"):
    if audit_question and api_key and st.session_state.extracted_text:
        with st.spinner("Auditing document clauses..."):
            
            # 1. Search the database for evidence
            raw_context = retrieve_context(audit_question)
            
            # 2. Force Gemini to generate JSON
            json_response = audit_compliance_clause(audit_question, raw_context, api_key)
            
            # --- UI DASHBOARD RENDERING ---
            try:
                # Clean up the output just in case Gemini added markdown
                clean_json = json_response.replace('```json', '').replace('```', '').strip()
                data = json.loads(clean_json) # Convert text to Python Dictionary
                
                if "error" in data:
                    st.error(data["error"])
                elif data.get("status") == "NOT_FOUND":
                    st.warning("⚠️ Regulation not found in the uploaded document.")
                else:
                    # Traffic Light System
                    status = data.get("status", "UNKNOWN")
                    if status == "COMPLIANT":
                        st.success("✅ COMPLIANT")
                    elif status == "NON_COMPLIANT":
                        st.error("🚨 NON-COMPLIANT")
                    else:
                        st.warning("⚠️ NEEDS REVIEW")
                        
                    # Split the screen into two columns!
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("### 📊 Audit Results")
                        st.write(f"**Clause Analyzed:** {data.get('clause_analyzed')}")
                        st.write(f"**Risk Level:** {data.get('risk_level')}")
                        st.write(f"**Reason:** {data.get('reason')}")
                        
                    with col2:
                        st.markdown("### 📄 Evidence (Source Text)")
                        st.info(raw_context)
                        
                    # Download Report Button
                    st.markdown("---")
                    report_str = json.dumps(data, indent=4)
                    st.download_button(
                        label="📥 Download JSON Audit Report",
                        data=report_str,
                        file_name="audit_report.json",
                        mime="application/json"
                    )
                    
            except Exception as e:
                st.error(f"Failed to parse AI output. AI Output was: {json_response}")
                
    elif not api_key:
        st.error("Please provide your Gemini API Key at the top.")
    elif not st.session_state.extracted_text:
        st.warning("Please upload and process a document first.")