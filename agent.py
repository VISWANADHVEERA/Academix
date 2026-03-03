import os
from typing import TypedDict, Annotated, List
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage
from dotenv import load_dotenv
from utils import load_vector_store
from scraper import scrape_web

load_dotenv()

# Define State
class AgentState(TypedDict):
    query: str
    subject_name: str
    subject_description: str
    classification: str
    response: str
    context: List[str]

# Initialize LLM
llm = ChatGroq(temperature=0, model_name="llama-3.3-70b-versatile")

def classify_query(state: AgentState):
    """Classify the user query into one of four types."""
    subject_context = f"Subject: {state['subject_name']}. Description: {state['subject_description']}."
    prompt = f"""
    You are a classifier for a B.Tech student assistant. 
    Context: {subject_context}
    
    Classify the user query into:
    1. 'document': If the query is specifically about a document the user might have uploaded (e.g., "based on the pdf", "as per the notes").
    2. 'web': If the query is about a subject but needs latest updates, dates, or specific details that might not be in a generic textbook (e.g., "latest syllabus", "recent research in X").
    3. 'knowledge': If the query is a general subject-related question that can be answered using general academic knowledge.
    4. 'off-topic': If the query is NOT related to academic subjects, B.Tech studies, or university topics.

    Query: {state['query']}
    Return ONLY the classification label.
    """
    response = llm.invoke(prompt)
    state['classification'] = response.content.strip().lower()
    return state

def handle_document_rag(state: AgentState):
    """Search in the FAISS vector store."""
    vector_store = load_vector_store()
    if vector_store:
        docs = vector_store.similarity_search(state['query'], k=3)
        context = [doc.page_content for doc in docs]
        subject_context = f"Subject: {state['subject_name']}. Description: {state['subject_description']}."
        prompt = f"""
        Context: {subject_context}
        Using the following context from the document, answer the query: {state['query']}
        
        Document Context: {''.join(context)}
        
        IMPORTANT: Use structured markdown (headers, bold text, bullet points) to make your answer easy to read for a student.
        """
        response = llm.invoke(prompt)
        state['response'] = response.content
    else:
        state['response'] = "No document has been uploaded yet. Please upload a study document first."
    return state

async def handle_web_search(state: AgentState):
    """Scrape the web for the answer."""
    web_content = await scrape_web(state['query'])
    subject_context = f"Subject: {state['subject_name']}. Description: {state['subject_description']}."
    prompt = f"""
    Context: {subject_context}
    Based on these search results, answer the query: {state['query']}
    
    Results: {web_content}
    
    IMPORTANT: Use structured markdown (headers, bold text, bullet points) to make your answer easy to read for a student.
    """
    response = llm.invoke(prompt)
    state['response'] = response.content
    return state

def handle_llm_knowledge(state: AgentState):
    """Answer using LLM's internal knowledge."""
    subject_context = f"Subject: {state['subject_name']}. Description: {state['subject_description']}."
    prompt = f"""
    You are a B.Tech subject expert in {state['subject_name']}. {state['subject_description']}
    Answer this query: {state['query']}
    
    IMPORTANT: Use structured markdown (headers, bold text, bullet points) to make your answer easy to read for a student.
    """
    response = llm.invoke(prompt)
    state['response'] = response.content
    return state

def handle_off_topic(state: AgentState):
    """Guardrail for off-topic questions."""
    state['response'] = "I'm sorry, I'm designed specifically to help with your B.Tech studies and academic subjects. Please ask something related to your coursework."
    return state

def router(state: AgentState):
    """Route to the appropriate node based on classification."""
    if state['classification'] == 'document':
        return "document_node"
    elif state['classification'] == 'web':
        return "web_node"
    elif state['classification'] == 'knowledge':
        return "knowledge_node"
    else:
        return "off_topic_node"

# Build Graph
workflow = StateGraph(AgentState)

workflow.add_node("classify", classify_query)
workflow.add_node("document_node", handle_document_rag)
workflow.add_node("web_node", handle_web_search)
workflow.add_node("knowledge_node", handle_llm_knowledge)
workflow.add_node("off_topic_node", handle_off_topic)

workflow.set_entry_point("classify")
workflow.add_conditional_edges("classify", router)
workflow.add_edge("document_node", END)
workflow.add_edge("web_node", END)
workflow.add_edge("knowledge_node", END)
workflow.add_edge("off_topic_node", END)

app_agent = workflow.compile()
