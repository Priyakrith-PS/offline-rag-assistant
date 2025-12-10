import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Persistent folder for the database
DB_DIR = "./vector_db"

def get_vectorstore():
    # Uses the local embedding model
    embedding = OllamaEmbeddings(model="nomic-embed-text")
    return Chroma(persist_directory=DB_DIR, embedding_function=embedding)

def process_pdf(file_path):
    # 1. Load PDF
    loader = PyPDFLoader(file_path)
    docs = loader.load()
    
    # 2. Split into chunks (1000 characters each)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    splits = splitter.split_documents(docs)
    
    # 3. Save to Vector DB
    vectorstore = get_vectorstore()
    vectorstore.add_documents(splits)
    return True