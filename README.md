# SQL Sales Agent 🤖

An AI agent that answers natural language questions about a PostgreSQL sales database.

## 🛠️ Tech Stack
- LangGraph
- LangChain
- Groq + LLaMA 3.3 70B
- PostgreSQL
- psycopg2

## 📁 Project Structure
- `agent.py` – main LangGraph agent logic
- `tools.py` – SQL query tools connected to PostgreSQL
- `config.py` – model, API and DB configuration
- `run.py` – entry point to run the agent

## ⚙️ Setup
1. Clone the repo
2. Create `.env` file with:
   - `GROQ_API_KEY=your_key`
   - `DB_PASSWORD=your_postgres_password`
3. Install: `pip install -r requirements.txt`
4. Run: `python run.py`
