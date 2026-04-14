import os
from dotenv import load_dotenv
load_dotenv()
#This reads the .env file right now and loads all values into memory.
# If you skip this, os.getenv() will return None for everything.
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
#Reads the GROQ_API_KEY value from .env and stores it in a variable.
# We pass this to ChatGroq later so it can connect to Groq's API.
MODEL_NAME = "llama-3.3-70b-versatile"
# This is the specific Groq model we want to use.
# llama-3.3-70b-versatile = 70 billion parameter model, very powerful, completely free.
# Other options: "llama-3.1-8b-instant" (faster but less smart), "mixtral-8x7b-32768"
DB_CONFIG = {
    "host":os.getenv("DB_HOST", "localhost"),
    #"localhost" is the default if DB_HOST is not in .env
    "port":os.getenv("DB_PORT", 5432),
    "dbname":os.getenv("DB_NAME","sales_agent"),
    "user":os.getenv("DB_USER", "postgres"),
    "password":os.getenv("DB_PASSWORD", ""),
}
# We put all DB connection details in one dictionary called DB_CONFIG.
# Why a dictionary? Because psycopg2.connect(**DB_CONFIG) accepts exactly this format.
# The ** means "unpack this dictionary as keyword arguments".