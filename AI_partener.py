import json

import requests
import streamlit as st

# 后端接口地址（部署到别的机器时改这里）
API_URL = "http://127.0.0.1:8000/api"
TIMEOUT = (5, 120)  # (连接超时, 读取超时)

st.set_page_config(page_title="AI智能伴侣", page_icon="🐕", layout="centered")
st.title("AI智能 :blue[伴侣] :sunglasses:")


def load_sessions():
    """拉会话列表；后端没起时给出可读提示，而不是一屏 traceback。"""
    try:
        res = requests.get(f"{API_URL}/sessions", timeout=TIMEOUT)
        res.raise_for_status()
        return res.json()
    except requests.RequestException as exc:
        st.error(
            "连接后端失败，请确认已经启动：`uvicorn api:app --port 8000`\n\n"
            f"错误信息：{exc}"
        )
        st.stop()


sessions = load_sessions()
if not sessions:
    st.error(
        "还没有会话。先建一个再回来：\n\n"
        "`python -c \"import repository; print(repository.create_session('小雅', '温柔体贴，说话简短'))\"`"
    )
    st.stop()

# 初始化当前会话
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = sessions[0]["id"]

# ---------- 侧边栏 ----------
with st.sidebar:
    st.text("【操控面板】")
    st.text("【历史会话】")
    for s in sessions:
        btn_type = "primary" if s["id"] == st.session_state.current_session_id else "secondary"
        if st.button(s["name"], key=f"sess_{s['id']}", width="stretch", type=btn_type):
            st.session_state.current_session_id = s["id"]
            st.rerun()

# ---------- 主体聊天区 ----------
try:
    res_msgs = requests.get(
        f"{API_URL}/sessions/{st.session_state.current_session_id}/messages",
        timeout=TIMEOUT,
    )
    res_msgs.raise_for_status()
    for msg in res_msgs.json():
        st.chat_message(msg["role"]).write(msg["content"])
except requests.RequestException as exc:
    st.error(f"获取历史消息失败：{exc}")

# 聊天输入
prompt = st.chat_input("说点什么吧...")
if prompt:
    st.chat_message("user").write(prompt)

    with st.chat_message("assistant"):
        try:
            response = requests.post(
                f"{API_URL}/chat/stream",
                json={"session_id": st.session_state.current_session_id, "prompt": prompt},
                stream=True,
                timeout=TIMEOUT,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            st.error(f"请求失败：{exc}")
            st.stop()

        def iter_content():
            for line in response.iter_lines():
                if not line:
                    continue
                decoded = line.decode("utf-8", errors="replace")
                if not decoded.startswith("data: "):
                    continue
                payload = decoded[6:]
                if payload == "[DONE]":
                    break
                try:
                    data = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                if "error" in data:
                    yield f"\n\n⚠️ 生成中断：{data['error']}"
                    break
                content = data.get("content")
                if content:
                    yield content

        st.write_stream(iter_content())
