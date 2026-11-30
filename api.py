from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import repository
from llm import get_streaming_response

app = FastAPI(title="AI Companion API")

class ChatRequest(BaseModel):
    session_id: int
    prompt: str

# 定义响应结构（Pydantic 数据校验）
class ChatResponse(BaseModel):
    reply: str

@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    # 1. 检查会话是否存在
    session = repository.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    # 2. 把用户消息存入数据库
    repository.add_message(request.session_id, "user", request.prompt)
    
    # 3. 获取历史消息并拼接大模型上下文
    db_messages = repository.get_messages(request.session_id)
    history = [{"role": m.role, "content": m.content} for m in db_messages]
    
    # 4. 调用模型（把流式输出合并成完整的回复）
    reply = ""
    for chunk in get_streaming_response(history[:-1], session.name, session.nature): 
        # history[:-1] 是为了不把刚刚存的这一次 prompt 重复算进去
        reply += chunk
        
    # 5. 把 AI 回复存入数据库
    repository.add_message(request.session_id, "assistant", reply)
    
    # 6. 返回 JSON 给前端
    return ChatResponse(reply=reply)

# 获取所有历史会话
@app.get("/api/sessions")
def list_sessions():
    sessions = repository.get_all_sessions()
    return [{"id": s.id, "name": s.name, "nature": s.nature} for s in sessions]


from fastapi.responses import StreamingResponse
import json

@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    session = repository.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    # 存入用户消息
    repository.add_message(request.session_id, "user", request.prompt)
    
    # 获取历史（去除最新这条，因为生成器里需要单独的 prompt，或者我们把最新的也放进去）
    db_messages = repository.get_messages(request.session_id)
    history = [{"role": m.role, "content": m.content} for m in db_messages]
    
    def event_generator():
        full_reply = ""
        # 调用大模型流式生成器
        for chunk in get_streaming_response(history, session.name, session.nature):
            full_reply += chunk
            # 包装成 SSE 格式： data: {"content": "xxx"}\n\n
            yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
        
        # 流结束后，把完整回复存入数据库
        repository.add_message(request.session_id, "assistant", full_reply)
        # 发送结束标识
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/sessions/{session_id}/messages")
def get_history_messages(session_id: int):
    msgs = repository.get_messages(session_id)
    return [{"role": m.role, "content": m.content} for m in msgs]