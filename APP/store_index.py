import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore
from src.helper import load_pdf_file, text_split, download_hugging_face_embeddings

# -----------------------------
# ✅ Load environment variables
# -----------------------------
load_dotenv()
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

if not PINECONE_API_KEY:
    raise ValueError("❌ Pinecone API key not found. Please set it in your .env file.")

# -----------------------------
# ✅ Initialize Pinecone
# -----------------------------
pc = Pinecone(api_key=PINECONE_API_KEY)
index_name = "medicalbot"

# Check if the index exists, else create it
existing_indexes = [i.name for i in pc.list_indexes()]
if index_name not in existing_indexes:
    print(f"🧠 Creating new Pinecone index: {index_name}")
    pc.create_index(
        name=index_name,
        dimension=384,  # embedding dimension of all-MiniLM-L6-v2
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )
else:
    print(f"✅ Using existing index: {index_name}")

# -----------------------------
# ✅ Load & preprocess data
# -----------------------------
DATA_PATH = "Data/"  # folder with your cattle PDF(s)
print(f"📂 Loading PDFs from: {DATA_PATH}")
extracted_data = load_pdf_file(data=DATA_PATH)
print(f"📑 Loaded {len(extracted_data)} document(s). Splitting into chunks...")

text_chunks = text_split(extracted_data)
print(f"🧩 Created {len(text_chunks)} text chunks.")

# -----------------------------
# ✅ Generate embeddings
# -----------------------------
embeddings = download_hugging_face_embeddings()
print("🔢 Embedding model loaded (sentence-transformers/all-MiniLM-L6-v2)")

# -----------------------------
# ✅ Store embeddings in Pinecone
# -----------------------------
print("🚀 Uploading chunks to Pinecone vector index...")

docsearch = PineconeVectorStore.from_documents(
    documents=text_chunks,
    embedding=embeddings,
    index_name=index_name,
)

print(f"✅ Successfully stored {len(text_chunks)} chunks in Pinecone index '{index_name}'")
