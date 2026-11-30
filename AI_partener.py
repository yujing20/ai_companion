import streamlit as st
import requests
import json

# 后端接口地址
API_URL = "http://127.0.0.1:8000/api"

st.set_page_config(page_title="AI智能伴侣", page_icon="🐕", layout="centered")
st.title("AI智能 :blue[伴侣] :sunglasses:")

# 初始化当前会话
if "current_session_id" not in st.session_state:
    res = requests.get(f"{API_URL}/sessions")
    sessions = res.json()
    if not sessions:
        st.error("还没有会话，请在后端或数据库中创建。")
        st.stop()
    st.session_state.current_session_id = sessions[0]["id"]

# ---------- 侧边栏 ----------
with st.sidebar:
    st.text("【操控面板】")
    st.text("【历史会话】")
    res = requests.get(f"{API_URL}/sessions")
    for s in res.json():
        btn_type = "primary" if s["id"] == st.session_state.current_session_id else "secondary"
        if st.button(s["name"], key=f"sess_{s['id']}", width="stretch", type=btn_type):
            st.session_state.current_session_id = s["id"]
            st.rerun()

# ---------- 主体聊天区 ----------
# 从后端拉取历史消息并渲染
res_msgs = requests.get(f"{API_URL}/sessions/{st.session_state.current_session_id}/messages")
if res_msgs.status_code == 200:
    for msg in res_msgs.json():
        st.chat_message(msg["role"]).write(msg["content"])
else:
    st.error("获取历史消息失败")

# 聊天输入
prompt = st.chat_input("说点什么吧...")
if prompt:
    st.chat_message("user").write(prompt)
    
    with st.chat_message("assistant"):
        # 调用流式接口
        response = requests.post(
            f"{API_URL}/chat/stream",
            json={"session_id": st.session_state.current_session_id, "prompt": prompt},
            stream=True
        )
        
        def iter_content():
            for line in response.iter_lines():
                if line:
                    decoded = line.decode("utf-8")
                    if decoded.startswith("data: "):
                        data_str = decoded[6:]
                        if data_str == "[DONE]":
                            break
                        data = json.loads(data_str)
                        yield data["content"]
                        
        st.write_stream(iter_content())