import fitz  # PyMuPDF
import sys
import types
import streamlit as st

# --- THE HACKATHON SHIM: Trick PaddleOCR into finding LangChain! ---
# PaddleOCR looks for old LangChain paths. We redirect it to the new ones before it loads.
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Create fake module pathways so PaddleOCR doesn't crash
sys.modules["langchain.docstore"] = types.ModuleType("langchain.docstore")
m1 = types.ModuleType("langchain.docstore.document")
m1.Document = Document
sys.modules["langchain.docstore.document"] = m1

m2 = types.ModuleType("langchain.text_splitter")
m2.RecursiveCharacterTextSplitter = RecursiveCharacterTextSplitter
sys.modules["langchain.text_splitter"] = m2
# ------------------------------------------------------------------

# NOW it is safe to import PaddleOCR!
from paddleocr import PaddleOCR
import numpy as np

@st.cache_resource
def get_ocr_model():
    print("Loading PaddleOCR model into memory...")
    return PaddleOCR(use_angle_cls=True, lang='en')

def extract_text_with_ocr(pdf_path):
    """Converts a scanned PDF to images and uses PaddleOCR to extract text."""
    text_result = ""
    
    try:
        # Grab the safely cached model
        ocr = get_ocr_model()
        
        # Open the PDF
        doc = fitz.open(pdf_path)
        
        # Loop through every page
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            
            # Zoom in 2x to make the text larger and easier for the AI to read
            zoom = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=zoom, alpha=False)
            
            # Convert the image into a format PaddleOCR understands (Numpy Array)
            img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, 3)
            
            # Run the OCR on the image
            result = ocr.ocr(img_data)
            
            text_result += f"\n\n--- Page {page_num + 1} ---\n\n"
            
            # Extract the actual words from the PaddleOCR output
            if result and result[0]:
                for line in result[0]:
                    text = line[1][0]  # This targets the actual text string
                    text_result += text + "\n"
                    
        return text_result

    except Exception as e:
        return f"OCR Error: {str(e)}"