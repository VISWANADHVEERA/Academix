import os
import shutil
from typing import Annotated
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from agent import app_agent
from utils import process_pdf, create_vector_store
import uvicorn

app = FastAPI(
    title="B.Tech Study Assistant API",
    description="API for a RAG-based chatbot designed for B.Tech students using Groq, LangChain, and LangGraph.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ChatResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "success"})
    response: str = Field(..., json_schema_extra={"example": "Deadlock is a situation where..."})

class UploadResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "success"})
    message: str = Field(..., json_schema_extra={"example": "Document processed successfully."})

@app.post("/upload", response_model=UploadResponse, tags=["Documents"])
async def upload_document(file: UploadFile = File(..., description="The B.Tech study PDF to upload")):
    """
    Upload a study document (PDF).
    The document will be processed, chunked, and stored in a FAISS vector store for RAG.
    """
    try:
        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")
            
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process PDF and update FAISS
        chunks = process_pdf(file_path)
        create_vector_store(chunks)
        
        return {"status": "success", "message": f"Document {file.filename} processed successfully."}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat_endpoint(
    query: Annotated[str, Form(description="The user's study-related question")],
    subject_name: Annotated[str, Form(description="The name of the subject")] = "",
    subject_description: Annotated[str, Form(description="A brief description of the subject or topics")] = ""
):
    """
    Submit a query to the study assistant.
    The query is classified and routed to RAG, Web Search, or General Knowledge.
    """
    try:
        config = {"configurable": {"thread_id": "1"}}
        input_data = {
            "query": query,
            "subject_name": subject_name,
            "subject_description": subject_description
        }
        result = await app_agent.ainvoke(input_data, config=config)
        return {"status": "success", "response": result.get("response", "No response generated.")}
    except Exception as e:
        import traceback
        traceback.print_exc()  # Print to server console
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
