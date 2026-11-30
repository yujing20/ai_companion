from openai import OpenAI
from config import settings

client = OpenAI(
    api_key=settings.NEW_DEEPSEEK_API_KEY, 
    base_url=settings.DEEPSEEK_BASE_URL
)

def get_streaming_response(messages, name, nature):
    system_prompt = f"你叫{name}，性格是{nature}。每次回复1条消息。"
    
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "system", "content": system_prompt}] + messages,
        stream=True
    )
    
    for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content