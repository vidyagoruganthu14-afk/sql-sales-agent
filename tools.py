import psycopg2
from langchain_core.tools import tool
from config import DB_CONFIG
@tool
def query_database(sql: str) -> str:
# @tool makes this function a LangChain tool.
# sql: str = the LLM will pass the SQL query it generated as this argument.
# -> str = this function returns a string (the query results).
# The LLM reads the docstring below to know WHEN to call this tool.
    """Execute a SQL SELECT query on the PostgreSQL database and return results.
    The database has these tables:
    - customers(customer_id, customer_name, email, city)
    - products(product_id, product_name, category, price)
    - orders(order_id, customer_id, product_id, quantity, order_date, total_amount)
    Only SELECT queries are allowed.
    """
    # This docstring is CRITICAL. The LLM reads this to understand:
    # 1. What this tool does
    # 2. What tables exist and what columns they have
    # 3. What kind of queries are allowed
    # The better the docstring, the better SQL the LLM will generate.
    if not sql.strip().upper().startswith("SELECT"):
        return "Error: Only SELECT queries are allowed."
    #Safety check. If the LLM somehow generates a DELETE or DROP query,
    # we block it immediately before it even reaches the database.
    # .strip() removes spaces. .upper() makes it uppercase for comparison.
    try:
        conn=psycopg2.connect(**DB_CONFIG)
        cur=conn.cursor()
        cur.execute(sql)
        #This runs the actual SQL query the LLM generated on PostgreSQL.
        rows=cur.fetchall()
        # fetchall() gets ALL the result rows as a list of tuples.
        # Example: [(1, "Aditya", "Hyderabad"), (2, "Vanya", "Delhi")]
        columns=[desc[0] for desc in cur.description]
        #cur.description gives info about each column.
        # desc[0] is the column name. So this gives us ["customer_id", "customer_name", "city"]
        cur.close()
        conn.close()
        if not rows:
            return "No results found."
        header= " | ".join(columns)
        # Joins column names with | separator.
        # Result: "customer_name | email | city"
        separator = "-" * len(header)
        # Creates a line of dashes same length as the header.
        # Result: ""
        result = f"{header}\n{separator}\n"
        for row in rows:
            result += " | ".join(str(val) for val in row) + "\n"
        #Formats each row the same way as the header.
        # str(val) converts everything to string (numbers, dates etc.)
        result += f"\n({len(rows)} row(s) returned)"
        #Adds a summary at the bottom showing how many rows came back.
        return result
        #This string goes back to the LLM which then shows it to the user.
    except Exception as e:
        return f"Database error: {str(e)}"
        # If anything goes wrong (wrong SQL, connection issue etc.),
        # we return the error as a string. The LLM will read this and
        # tell the user something went wrong.
ALL_TOOLS = [query_database]
#We put all tools in one list. agent.py imports this list
# and passes it to the LLM with bind_tools(ALL_TOOLS).