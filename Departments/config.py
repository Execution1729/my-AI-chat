import streamlit as st
import psycopg2
from openai import OpenAI
ZHIPU_API_KEY = st.secrets["ZHIPU_API_KEY"]
DB_HOST = st.secrets["DB_HOST"]
DB_USER = st.secrets["DB_USER"]
DB_PASS = st.secrets["DB_PASS"]
DB_PORT = "5432"

ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/"
client = OpenAI(api_key=ZHIPU_API_KEY)
def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        database="postgres", 
        user=DB_USER, 
        password=DB_PASS, 
        port=DB_PORT
    )

