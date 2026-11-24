import tempfile
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
import httpx
from supabase import create_client
from supabase.lib.client_options import ClientOptions
from config import client,ZHIPU_API_KEY,ZHIPU_BASE_URL
import os
os.environ["OPENAI_API_KEY"] = ZHIPU_API_KEY


def chat_normal(prompt,system_prompt,history):
    response = client.chat.completions.create(
        model="glm-4-flash",
        messages=[{"role": "user", "content": system_prompt},*history],
        stream=True,
    )
    return response
def chat_rag(prompt,vectorstore):
    docs = vectorstore.similarity_search(prompt, k=3)
    context = "\\n\\n".join([d.page_content for d in docs])
    rag_prompt = f"请严格根据以下参考信息回答问题。如果找不到，请说不知道。\\n\\n【参考信息】\\n{context}\\n\\n【问题】\\n{prompt}"
    response = client.chat.completions.create(
        model="glm-4-flash",
        messages=[{"role": "user", "content": rag_prompt}],
        stream=True,
    )
    return response

def process_pdf(file_bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        tmp_file.write(file_bytes)
        tmp_file_path = tmp_file.name

    loader = PyPDFLoader(tmp_file_path)
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = text_splitter.split_documents(documents)

    embeddings = OpenAIEmbeddings(model="embedding-2", openai_api_base=ZHIPU_BASE_URL,openai_api_key=ZHIPU_API_KEY)
    vectorstore = Chroma.from_documents(documents=chunks, embedding=embeddings)
    
    os.remove(tmp_file_path)
    return vectorstore
