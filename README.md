# AI 智能伴侣（AI Companion）

一个可以"养"的 AI 聊天伴侣：前后端分离的小项目，支持多会话、自定义人设，回复以流式（打字机效果）返回，聊天记录持久化到 MySQL。

![界面预览](docs/screenshot.png)

- 后端：FastAPI + SQLAlchemy + MySQL
- 前端：Streamlit
- 模型：DeepSeek（OpenAI 兼容 SDK）

> 本项目是我的 Python 全栈练手项目，代码结构刻意拆成「配置 → 模型 → 数据访问 → 业务接口 → 界面」几层，方便后续替换模型或换数据库。

## 功能

- **多会话**：左侧栏列出所有会话，点击即可切换，互不干扰
- **自定义人设**：每个会话有自己的名字和性格描述，作为 system prompt 注入
- **流式输出**：SSE 逐字返回，前端用 `st.write_stream` 渲染打字机效果
- **历史持久化**：用户消息与 AI 回复都写入 MySQL，刷新页面不丢上下文
- **上下文窗口**：每次请求最多携带最近 20 条历史消息（`api.py` 里的 `MAX_HISTORY_MESSAGES`），避免长会话把上下文撑爆、也不让费用随轮次线性上涨
- **出错不白屏**：模型调用失败时，SSE 会把错误作为一条 `error` 事件发给前端，已经生成的部分照样落库；后端没启动时前端给的是提示而不是 traceback

## 目录结构

```
ai_companion/
├── AI_partener.py     # Streamlit 前端（聊天界面）
├── api.py             # FastAPI 后端（会话 / 消息 / 聊天接口）
├── llm.py             # DeepSeek 调用封装（流式生成器）
├── config.py          # 配置读取（pydantic-settings + .env）
├── models.py          # SQLAlchemy 模型与建表逻辑
├── repository.py      # 数据访问层（增删查）
├── test.py            # 环境自检脚本（打印当前配置）
├── requirements.txt   # 依赖清单
├── LICENSE            # MIT
├── docs/screenshot.png
├── .env.example       # 配置模板，复制为 .env 后填写
└── .gitignore
```

## 数据表

| 表 | 字段 | 说明 |
|---|---|---|
| `sessions` | `id`、`name`、`nature`、`created_at` | 一个会话 = 一个伴侣，`nature` 是性格描述 |
| `messages` | `id`、`session_id`、`role`、`content`、`created_at` | `role` 取 `user` / `assistant`，外键级联删除 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

把 `.env.example` 复制为 `.env`，按自己的环境填写：

```ini
DB_USER=root
DB_PASSWORD=你的数据库密码
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=ai_companion
NEW_DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

`.env` 已在 `.gitignore` 中，不会被提交到仓库。

### 3. 建库建表

先在 MySQL 里建好数据库：

```sql
CREATE DATABASE ai_companion DEFAULT CHARSET utf8mb4;
```

再初始化表结构：

```bash
python -c "from models import init_db; init_db()"
```

### 4. 启动后端

```bash
uvicorn api:app --reload --port 8000
```

接口文档：<http://127.0.0.1:8000/docs>

### 5. 启动前端

```bash
streamlit run AI_partener.py
```

前端启动时会自动读取已有会话；如果一条会话都没有，界面会提示先创建。可以这样建一个：

```bash
python -c "import repository; print(repository.create_session('小雅', '温柔体贴，说话简短，偶尔撒娇'))"
```

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/sessions` | 列出所有会话 |
| GET | `/api/sessions/{session_id}/messages` | 拉取某个会话的历史消息 |
| POST | `/api/chat` | 同步聊天，返回完整回复 |
| POST | `/api/chat/stream` | 流式聊天，SSE 返回 `data: {"content": "..."}`，出错返回 `data: {"error": "..."}`，结束发送 `data: [DONE]` |

请求体：

```json
{ "session_id": 1, "prompt": "你今天心情怎么样？" }
```

两个聊天接口共用 `api.py` 里的 `build_history()` 取上下文，语义保持一致：都会把本轮提问带给模型，并按 `MAX_HISTORY_MESSAGES` 截断。

## 说明

- `test.py` 只是本地自检脚本，会打印当前读到的数据库密码和密钥，调试完记得别把输出贴到公开场合。
- 模型调用在 `llm.py` 里，只用了 `deepseek-chat`；如果想换模型或换厂商（OpenAI 兼容接口），改这里的 `base_url` 和 `model` 即可。
- 前端后端默认都跑在本机（`127.0.0.1`），`AI_partener.py` 顶部的 `API_URL` 写死了后端地址，部署时需要改。
- 目前没有登录/鉴权，`sessions` 表也没有 `user_id`，只适合本机或内网跑；要上公网得先补这两块。

## License

[MIT](LICENSE)
