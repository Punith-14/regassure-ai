# rag-service/app/ingest.py
# This script is responsible for the one-time data ingestion process.
# It reads documents, splits them into manageable chunks, creates vector embeddings,
# and stores them in the Milvus vector database for efficient similarity searching.

import os
from langchain.document_loaders import PyPDFDirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import Milvus

# --- Configuration ---
MILVUS_HOST = "milvus"
MILVUS_PORT = "19530"
# A popular, lightweight embedding model
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
DATA_PATH = "/code/data"
COLLECTION_NAME = "sebi_regulations"


def main():
    """
    Main function to run the data ingestion pipeline.
    """
    print("Starting data ingestion process...")

    # 1. Load documents from the specified directory.
    print(f"Loading documents from {DATA_PATH}...")
    loader = PyPDFDirectoryLoader(DATA_PATH)
    documents = loader.load()
    if not documents:
        print("No documents found. Please add PDF files to the 'data' directory.")
        return
    print(f"Loaded {len(documents)} document(s).")

    # 2. Split documents into smaller chunks for better retrieval accuracy.
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, chunk_overlap=150)
    docs = text_splitter.split_documents(documents)
    print(f"Split documents into {len(docs)} chunks.")

    # 3. Initialize the embedding model.
    # This model will convert text chunks into numerical vectors.
    print(f"Loading embedding model: {EMBEDDING_MODEL_NAME}...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)

    # 4. Ingest the document chunks into Milvus.
    # This creates the vector store that the RAG service will query.
    print(f"Ingesting chunks into Milvus collection: {COLLECTION_NAME}...")
    Milvus.from_documents(
        docs,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        connection_args={"host": MILVUS_HOST, "port": MILVUS_PORT},
    )
    print("Data ingestion complete!")


if __name__ == "__main__":
    main()
