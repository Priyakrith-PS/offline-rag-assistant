from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import shutil
import os
from graph import graph
from vector_store import process_pdf

app = FastAPI()

# Allow React to communicate with this server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    thread_id: str

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    # Save file temporarily
    file_path = f"temp_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # Process into Vector DB
        process_pdf(file_path)
    finally:
        # Cleanup
        if os.path.exists(file_path):
            os.remove(file_path)
            
    return {"status": "success"}

@app.post("/chat")
async def chat(req: ChatRequest):
    # Setup config with thread_id for memory
    config = {"configurable": {"thread_id": req.thread_id}}
    input_message = {"messages": [("user", req.message)]}
    
    # Run the graph
    response = graph.invoke(input_message, config=config)
    
    # Return the last message (AI response)
    return {"response": response["messages"][-1].content}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)