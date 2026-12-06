from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from openai import OpenAI
from pydantic import BaseModel

from rag_bot import stream_answer
from retriever import HERE, build_index, load_docs

app = FastAPI()
client = OpenAI()
index = build_index(client, load_docs(HERE / "docs"))


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return FileResponse(HERE / "web" / "index.html")


@app.post("/api/chat")
def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message is empty")
    return StreamingResponse(stream_answer(client, index, request.message), media_type="text/plain")