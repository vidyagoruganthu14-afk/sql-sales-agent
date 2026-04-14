from typing import TypedDict, Annotated
import operator
#These are Python built-ins for type hints.
# TypedDict lets us define a dictionary with specific keys and types.
# operator.add is the function that appends lists together.
from langchain_groq import ChatGroq
#This is the Groq LLM wrapper from LangChain.
# It handles the API call to Groq and returns LangChain message objects.
from langchain_core.messages import BaseMessage, SystemMessage
#BaseMessage = the parent type for all messages in a conversation.
# SystemMessage = the system prompt message type — the LLM treats this specially.
from langgraph.graph import StateGraph, END
#StateGraph = the main graph class where we build our agent flow.
# END = a special node that means "stop the graph here".
from langgraph.checkpoint.memory import MemorySaver
#MemorySaver saves the full state (conversation history) in RAM.
# Why? So if you ask "what did I ask before?" the agent remembers.
# Other options: SqliteSaver (saves to file), PostgresSaver (saves to DB)
# We use MemorySaver because it's simple — no extra setup needed.
from langgraph.prebuilt import ToolNode
#ToolNode is a prebuilt LangGraph node that:
# 1. Reads the tool_calls from the last LLM message
# 2. Finds the matching tool function
# 3. Runs it with the arguments the LLM provided
# 4. Returns the result as a ToolMessage
# Why prebuilt? Writing this manually is complex and error-prone.
from config import GROQ_API_KEY, MODEL_NAME
from tools import ALL_TOOLS
#STATE
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
#AgentState is the shared memory of the entire graph.
# Every node reads from it and writes back to it.
# messages: list[BaseMessage] = the full conversation history.
# Annotated[list[BaseMessage], operator.add] means:
# "When a node returns new messages, APPEND them to the existing list"
# Without operator.add, each node would REPLACE the list — you'd lose history!
#LLM SETUP
llm = ChatGroq(
    api_key=GROQ_API_KEY,   # from our .env file
    model=MODEL_NAME,        # llama-3.3-70b-versatile
    temperature=0,
    #temperature=0 means the LLM is fully deterministic.
    # It will always generate the same SQL for the same question.
    # For SQL generation we NEVER want randomness — we want precision.
    # temperature=1 would make it more creative but less accurate.
)
llm_with_tools = llm.bind_tools(ALL_TOOLS)
# ↑ bind_tools() tells the LLM: "These tools exist. Here are their names,
# descriptions, and what arguments they take."
# Now when the LLM decides to query the DB, it will include a tool_call
# in its response instead of just generating text.
#SYSTEM PROMPT
SYSTEM_PROMPT = SystemMessage(content="""You are a SQL agent connected to a PostgreSQL sales database.
Database schema:
customers(customer_id, customer_name, email, city)
products(product_id, product_name, category, price)
orders(order_id, customer_id, product_id, quantity, order_date, total_amount)
Your job:
1. Understand the user's question
2. Write a correct SQL SELECT query
3. Call the query_database tool with that query
4. ALWAYS display the FULL raw results exactly as returned — never summarize
Rules:
Always use query_database tool — never guess answers.
ALWAYS show the complete table output with all rows and columns
Never say "here are the results" without showing the actual data
Use JOINs when data from multiple tables is needed.
Only SELECT — never INSERT, UPDATE, DELETE, DROP.
""")
#This is injected at the start of EVERY LLM call.
# It tells the LLM its role, what tables exist, and the rules.
# Without this, the LLM doesn't know your database structure.
# We prepend it in llm_node instead of storing in state to keep state clean.
#NODES
def llm_node(state: AgentState) -> dict:
    messages=[SYSTEM_PROMPT]+state["messages"]
    #We add system prompt at the front of every call.
    #state["messages"] has the full conversation history.
    response=llm_with_tools.invoke(messages)
    #Send the full conversation to Groq's LLM.
    #The LLM either:
    # a) Returns a tool_call (it wants to query the database)
    # b) Returns plain text (it's ready to give the final answer)
    return{"messages": [response]}
    #We return ONLY the new message. LangGraph automatically
    #appends it to state["messages"] because of operator.add.
tool_node=ToolNode(ALL_TOOLS)
#This prebuilt node:
# 1. Reads the tool_call from the LLM's last message
# 2. Sees: tool=query_database, args={"sql": "SELECT * FROM customers"}
# 3. Runs query_database("SELECT * FROM customers")
# 4. Gets the formatted table result
# 5. Wraps it in a ToolMessage and adds to state
#ROUTER
def should_continue(state: AgentState) -> str:
    last=state["messages"][-1]
    #Look at the very last message in the conversation.
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    #If the LLM's response has tool_calls, it means the LLM
    # wants to run a SQL query. So we go to the tool node.
    return "end"
    #If no tool_calls, the LLM is done. It has the result
    # and is ready to show it to the user. So we stop.
# BUILD GRAPH
def build_agent():
    graph=StateGraph(AgentState)
    #Create the graph. We pass AgentState so LangGraph
    # knows the shape of the shared state object.
    graph.add_node("llm",llm_node)
    graph.add_node("tools",tool_node)
    #Register both nodes. "llm" and "tools" are just names we give them.
    graph.set_entry_point("llm")
    #Every run starts at the llm node. User question goes here first.
    graph.add_conditional_edges(
        "llm",
        should_continue,
        {"tools":"tools","end":END}
    )
    #After llm node runs, call should_continue() to decide what's next.
    # If it returns "tools" → go to tools node.
    # If it returns "end" → go to END (stop).
    graph.add_edge("tools","llm")
    # After tools node runs (SQL executed, result in state),
    # ALWAYS go back to llm node.
    # Why? The LLM needs to READ the SQL result and format the answer.
    memory=MemorySaver()
    return graph.compile(checkpointer=memory)
    # compile() locks the graph and returns a runnable app.
    # checkpointer=memory means the full state is saved after every node.
    # This gives the agent memory across multiple questions.