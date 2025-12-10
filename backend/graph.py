import sqlite3  # <--- This was missing!
from typing import Annotated, TypedDict
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langchain_ollama import ChatOllama
from vector_store import get_vectorstore

# 1. Define the State (Memory structure)
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

# 2. Define the Logic Node
def retrieve_and_generate(state: AgentState):
    messages = state["messages"]
    last_user_msg = messages[-1].content
    
    # A. Search the Vector DB
    vectorstore = get_vectorstore()
    retriever = vectorstore.as_retriever()
    docs = retriever.invoke(last_user_msg)
    context = "\n\n".join([d.page_content for d in docs])
    
    # B. Define the System Prompt
    prompt_text = f"""
    You are a technical support assistant. 
    Use the following Context from the manual to answer the user's question.
    
    CONTEXT:
    {context}
    
    INSTRUCTIONS:
    1. If the answer is not in the context, say you don't know.
    2. Be concise and clear.
    3. CRITICAL: ALWAYS end your response by asking: "Does this answer your question correctly?"
    """
    
    # C. Call the Local LLM (Llama 3.2)
    llm = ChatOllama(model="llama3.2", temperature=0)
    response = llm.invoke([SystemMessage(content=prompt_text)] + messages)
    
    return {"messages": [response]}

# 3. Build the Graph
builder = StateGraph(AgentState)

builder.add_node("generate", retrieve_and_generate)
builder.set_entry_point("generate")
builder.add_edge("generate", END)

# 4. Attach Persistent Memory (SQLite) CORRECTLY
# We create a connection that allows multiple threads (needed for FastAPI)
conn = sqlite3.connect("checkpoints.sqlite", check_same_thread=False)
memory = SqliteSaver(conn)

graph = builder.compile(checkpointer=memory)