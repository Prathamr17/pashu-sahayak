from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings

import os

# ---- Load PDF(s) ----
def load_pdf_file(data: str):
    """
    Loads PDF files from a given folder or a single file path.
    """
    if os.path.isdir(data):
        loader = DirectoryLoader(data, glob="*.pdf", loader_cls=PyPDFLoader)
        documents = loader.load()
    else:
        loader = PyPDFLoader(data)
        documents = loader.load()
    return documents


# ---- Split documents into chunks ----
def text_split(extracted_data):
    """
    Splits loaded documents into smaller text chunks for embedding.
    """
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    text_chunks = text_splitter.split_documents(extracted_data)
    return text_chunks


# ---- Embeddings ----
def download_hugging_face_embeddings():
    """
    Loads a HuggingFace embedding model (returns 384-dimensional vectors).
    """
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    return embeddings
