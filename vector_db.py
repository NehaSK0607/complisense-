import chromadb
# Notice the underscore instead of the dot in the line below!
from langchain_text_splitters import RecursiveCharacterTextSplitter
from chromadb.utils import embedding_functions
import uuid

# ... the rest of your code stays exactly the same ...

def create_knowledge_base(extracted_text, db_path="chroma_db"):
    """Chops up the text and saves it into a local ChromaDB vector database."""
    if not extracted_text.strip():
        return "Error: No text to process."

    try:
        # 1. Chop the text into manageable chunks
        # chunk_size=1000 characters, chunk_overlap=200 keeps context between chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        chunks = text_splitter.split_text(extracted_text)

        # 2. Initialize ChromaDB (This creates a folder on your PC to save the data)
        client = chromadb.PersistentClient(path=db_path)

        # 3. Use a free, fast local model to understand the text meaning
        sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

        # 4. Create a "collection" (like a table in a database) for our study materials
        # If it already exists, we just grab it
        collection = client.get_or_create_collection(
            name="echo_prep_materials",
            embedding_function=sentence_transformer_ef
        )

        # 5. Generate a unique ID for every chunk and add them to the database
        ids = [str(uuid.uuid4()) for _ in range(len(chunks))]
        
        collection.add(
            documents=chunks,
            ids=ids
        )

        return f"✅ Success! Created knowledge base with {len(chunks)} text chunks."

    except Exception as e:
        return f"Database Error: {str(e)}"

def retrieve_context(query, db_path="chroma_db", num_results=3):
    """Searches the database for the most relevant text chunks based on the user's question."""
    try:
        client = chromadb.PersistentClient(path=db_path)
        sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        collection = client.get_collection(name="echo_prep_materials", embedding_function=sentence_transformer_ef)
        
        # Search the database for the top matches
        results = collection.query(
            query_texts=[query],
            n_results=num_results
        )
        
        # Stitch the best chunks together to give to the AI
        if results['documents'] and len(results['documents'][0]) > 0:
            context = "\n\n---\n\n".join(results['documents'][0])
            return context
        return "No relevant information found in the documents."
    except Exception as e:
        return f"Retrieval Error: {str(e)}"

import google.generativeai as genai

# ... (Keep all your existing code above this!) ...

import google.generativeai as genai

# ... (Keep your existing create_knowledge_base and retrieve_context code above this!) ...

def audit_compliance_clause(query, context, api_key):
    """Passes the extracted context to Gemini to act as a strict Financial Auditor."""
    if not api_key:
        return '{"error": "Please provide a Gemini API Key."}'
        
    if context == "No relevant information found in the documents." or not context:
        return '{"status": "NOT_FOUND", "reason": "Regulation not found in provided document."}'

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        # The STRICT Auditor Prompt forcing JSON output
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