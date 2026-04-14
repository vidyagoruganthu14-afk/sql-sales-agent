from langchain_core.messages import HumanMessage
from agent import build_agent
app=build_agent()
#Builds and compiles the full LangGraph agent.
# This sets up the LLM, tools, nodes, edges, and memory all at once.
config = {"configurable": {"thread_id": "sql-session-001"}}
#thread_id is the conversation ID.
# Same thread_id = same memory = agent remembers your previous questions.
# Change "sql-session-001" to "sql-session-002" to start fresh.
# This is how MemorySaver knows which conversation to load.
print("SQL Agent — Sales & Orders Database")
print("Ask anything about customers, products, orders.")
print("Type 'quit' to exit.\n")
while True:
    user_input=input("You: ").strip()
    #.strip() removes any extra spaces or newlines from the input.
    if not user_input:
        continue
    #If user just pressed Enter without typing, skip and ask again.
    if user_input.lower() in ("quit", "exit"):
        break
    #.lower() makes comparison case-insensitive.
    #"Quit","QUIT","quit" all work.
    print("\nAgent is thinking...\n")
    final_state=None
    for chunk in app.stream(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
        stream_mode="values"
    ):
        final_state = chunk
    #app.stream() runs the graph step by step.
    #Each chunk is the full state after one node runs.
    #stream_mode="values" = give me the full state each time (not just the diff).
    #We keep updating final_state so at the end it has the last complete state.
    #Why stream and not invoke? stream lets us see what's happening step by step.
    last_msg=final_state["messages"][-1]
    #Get the very last message from the conversation.
    #After the graph finishes, this is the LLM's final answer.
    print(f"Agent:\n{last_msg.content}\n")
    #Print the agent's response.
    #.content is the actual text of the message.
    print("-" * 50)
    #Just a visual separator between questions.