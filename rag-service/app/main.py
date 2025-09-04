# rag-service/app/main.py
# This is the main FastAPI application for the "Compliance Copilot".
# It exposes an API endpoint that implements the "Retrieval" and "Generation"
# steps of the RAG pipeline.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import Milvus
from langchain.prompts import PromptTemplate
from langchain.chains import RetrievalQA

# --- Configuration ---
MILVUS_HOST = "milvus"
MILVUS_PORT = "19530"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
COLLECTION_NAME = "sebi_regulations"

# --- Pydantic Model for API ---


class QueryRequest(BaseModel):
    question: str


# --- Application Setup ---
app = FastAPI(title="RegAssure AI - Compliance Copilot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Initialize RAG Components on Startup ---
# These components are loaded once when the service starts for efficiency.
embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
vector_store = Milvus(
    embedding_function=embeddings,
    collection_name=COLLECTION_NAME,
    connection_args={"host": MILVUS_HOST, "port": MILVUS_PORT},
)
retriever = vector_store.as_retriever(
    search_kwargs={"k": 3})  # Retrieve top 3 relevant chunks

# This is a placeholder for a real LLM. It demonstrates how the retrieved context is used.
# In a production system, this would be a call to a model like Mistral.


class MockLLM:
    def __call__(self, prompt: str) -> str:
        return f"Based on the provided context, the answer is likely related to the key points mentioned. (LLM Simulation)\n\n---\n{prompt}"


# Create the LangChain RetrievalQA chain.
# This chain automates the process of retrieving documents and generating an answer.
rag_chain = RetrievalQA.from_chain_type(
    llm=MockLLM(),
    chain_type="stuff",  # "stuff" means all retrieved text is stuffed into the prompt
    retriever=retriever,
    return_source_documents=True
)


@app.post("/query")
async def query_rag(request: QueryRequest):
    """
    Receives a question, queries the RAG chain, and returns the answer.
    """
    print(f"Received query: {request.question}")
    try:
        result = rag_chain({"query": request.question})
        return {"answer": result["result"], "sources": [doc.metadata for doc in result["source_documents"]]}
    except Exception as e:
        print(f"Error during RAG query: {e}")
        return {"answer": "Sorry, an error occurred while processing your request.", "sources": []}
