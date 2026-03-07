import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
import google.generativeai as genai

# --- 1. INITIALIZE DATABASE ---
client = chromadb.PersistentClient(path="chroma_db")

def create_knowledge_base(text):
    """Chunks the text and stores it in ChromaDB."""
    try:
        # Destroy old memory to prevent ghost data!
        client.delete_collection(name="compliance_docs")
    except Exception:
        pass
        
    collection = client.create_collection(name="compliance_docs")
    
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = text_splitter.split_text(text)
    
    if not chunks:
        return "Error: No text found to memorise."
        
    # Inject new chunks into the database
    collection.add(
        documents=chunks,
        metadatas=[{"source": f"chunk_{i}"} for i in range(len(chunks))],
        ids=[f"id_{i}" for i in range(len(chunks))]
    )
    return f"Successfully memorised {len(chunks)} chunks of data."

def retrieve_context(query):
    """Searches ChromaDB for the most relevant paragraphs."""
    try:
        collection = client.get_collection(name="compliance_docs")
        results = collection.query(query_texts=[query], n_results=3)
        
        if results and results['documents'] and results['documents'][0]:
            return "\n\n".join(results['documents'][0])
        return "No relevant information found in the documents."
    except Exception:
        return "No relevant information found in the documents."

# --- 2. THE DEEP QUERY AUDITOR ---
def audit_compliance_clause(query, context, api_key):
    """Passes the extracted context to Gemini to answer a specific question."""
    if not api_key:
        return '{"error": "Please provide a Gemini API Key."}'
        
    if context == "No relevant information found in the documents." or not context:
        return '{"status": "NOT_FOUND", "reason": "Regulation not found in provided document."}'

    try:
        genai.configure(api_key=api_key)
        # Using 2.5-flash to avoid the 404 crash!
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        prompt = f"""
        You are a strict, enterprise-level Financial Compliance Auditor.
        Review the following extracted legal/financial text. 
        Analyze it against the user's compliance question.
        
        You MUST output your response in pure JSON format with the following exact keys:
        - "clause_analyzed": (A short name of the topic/clause)
        - "status": (Must be exactly one of: "COMPLIANT", "NON_COMPLIANT", or "NEEDS_REVIEW")
        - "reason": (A concise explanation of why, citing specific text if possible)
        - "risk_level": (Must be "LOW", "MEDIUM", or "HIGH")

        EXTRACTED TEXT:
        {context}
        
        AUDIT QUESTION:
        {query}
        
        Output ONLY valid JSON. Do not include markdown formatting like ```json.
        """
        
        response = model.generate_content(prompt)
        return response.text.strip()
        
    except Exception as e:
        return f'{{"error": "API Error: {str(e)}"}}'

# --- 3. THE FULL DOCUMENT AUDITOR ---
def generate_full_audit_report(full_text, api_key):
    """Passes the entire document to Gemini for a comprehensive clause-by-clause audit."""
    if not api_key:
        return '[{"error": "Please provide a Gemini API Key."}]'

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash') 
        
        prompt = f"""
        You are an expert Financial Compliance Auditor.
        Review the following document. Identify the major articles, sections, or clauses.
        For EACH major clause, evaluate its regulatory and financial risk.
        
        Return ONLY a valid JSON array of objects. Do not include markdown tags like ```json.
        Format exactly like this:
        [
          {{
            "clause_name": "Article 1: Data Privacy",
            "status": "NON_COMPLIANT",
            "risk_level": "HIGH",
            "reason": "Fails to specify encryption standards for user data."
          }}
        ]

        DOCUMENT TEXT:
        {full_text[:80000]} 
        """
        
        response = model.generate_content(prompt)
        return response.text.strip()
        
    except Exception as e:
        return f'[{{"error": "API Error: {str(e)}"}}]'