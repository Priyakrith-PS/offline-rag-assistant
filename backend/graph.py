from sqlalchemy import create_engine
from typing import Annotated, TypedDict
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_ollama import ChatOllama
from vector_store import get_vectorstore
from mssql_saver import MSSQLSaver # <--- Import our new custom class

# --- 1. CONFIGURATION ---
# UPDATE THIS with your actual Server Name (e.g., DESKTOP-XYZ\SQLEXPRESS)
SERVER_NAME = r".\SQLEXPRESS" 
DATABASE_NAME = "LangGraphDB"
CONNECTION_STRING = f"mssql+pyodbc://{SERVER_NAME}/{DATABASE_NAME}?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"

# Create the DB Engine
engine = create_engine(CONNECTION_STRING)
conn = engine.connect() # Open a permanent connection for the app

# --- 2. LOGIC (Same as before) ---
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

def retrieve_and_generate(state: AgentState):
    messages = state["messages"]
    last_user_msg = messages[-1].content
    
    vectorstore = get_vectorstore()
    retriever = vectorstore.as_retriever()
    docs = retriever.invoke(last_user_msg)
    context = "\n\n".join([d.page_content for d in docs])
    
    prompt_text = f"""
    You are a technical assistant. Use this context:
    {context}
    
    Answer the question. Always end by asking: "Does this answer your question correctly?"
    """
    
    llm = ChatOllama(model="llama3.2", temperature=0)
    response = llm.invoke([SystemMessage(content=prompt_text)] + messages)
    return {"messages": [response]}

builder = StateGraph(AgentState)
builder.add_node("generate", retrieve_and_generate)
builder.set_entry_point("generate")
builder.add_edge("generate", END)

# --- 3. ATTACH MEMORY ---
# Use our custom MSSQLSaver
memory = MSSQLSaver(conn)

graph = builder.compile(checkpointer=memory)