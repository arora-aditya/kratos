from typing import List
from langchain_community.document_loaders import PyPDFLoader

def read_pdf_file(file_path: str) -> List[str]:
    """
    Read a PDF file and return its content as a list of text chunks.
    
    Args:
        file_path (str): Path to the PDF file to be read
    
    Returns:
        List[str]: List of text chunks extracted from the PDF
    """
    try:
        # Initialize PDF loader in single mode
        loader = PyPDFLoader(file_path, mode='single')
        
        # Load the documents
        docs = loader.load()
        
        # Extract text from each document
        text_contents = [doc.page_content for doc in docs]
        
        return text_contents
    except Exception as e:
        print(f"Error reading PDF file {file_path}: {str(e)}")
        return []
