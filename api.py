from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json

import repository
from llm import get_streaming_response

app = FastAPI(title="AI Companion API")

# 每次请求最多带多少条历史消息进模型，避免上下文无限增长导致 400/费用线性上涨
MAX_HISTORY_MESSAGES = 20


class ChatRequest(BaseModel):
    session_id: int
    prompt: str


class ChatResponse(BaseModel):
    reply: str


def build_history(session_id: int):
    """读取会话历史，并截断到最近 MAX_HISTORY_MESSAGES 条。

    注意：调用方要先把本轮用户消息写库，再调用这个函数，
    这样返回值里就包含本轮提问。
    """
    db_messages = repository.get_messages(session_id)
    history = [{"role": m.role, "content": m.content} for m in db_messages]
    return history[-MAX_HISTORY_MESSAGES:]


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """同步接口：一次性返回完整回复，方便调试。"""
    session = repository.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 1. 先落库用户消息
    repository.add_message(request.session_id, "user", request.prompt)

    # 2. 取历史（已包含本轮提问），交给模型
    history = build_history(request.session_id)
    reply = "".join(get_streaming_response(history, session.name, session.nature))

    # 3. AI 回复落库
    repository.add_message(request.session_id, "assistant", reply)
    return ChatResponse(reply=reply)


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    """流式接口：SSE 逐块返回，前端用它做打字机效果。"""
    session = repository.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    repository.add_message(request.session_id, "user", request.prompt)
    history = build_history(request.session_id)
    name, nature = session.name, session.nature

    def event_generator():
        full_reply = ""
        try:
            for chunk in get_streaming_response(history, name, nature):
                full_reply += chunk
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
        except Exception as exc:  # 网络抖动 / 限流 / 超时：把错误也告知前端
            detail = f"{type(exc).__name__}: {exc}"
            yield f"data: {json.dumps({'error': detail}, ensure_ascii=False)}\n\n"
        finally:
            # 已经生成的部分照样落库，避免用户消息孤零零地留在库里
            if full_reply:
                repository.add_message(request.session_id, "assistant", full_reply)
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # 关掉 nginx 缓冲，否则线上不流式
        },
    )


@app.get("/api/sessions")
def list_sessions():
    sessions = repository.get_all_sessions()
    return [{"id": s.id, "name": s.name, "nature": s.nature} for s in sessions]


@app.get("/api/sessions/{session_id}/messages")
def get_history_messages(session_id: int):
    msgs = repository.get_messages(session_id)
    return [{"role": m.role, "content": m.content} for m in msgs]
