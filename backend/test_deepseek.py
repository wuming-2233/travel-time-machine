"""Test DeepSeek API call with timeout"""
import os, asyncio
os.environ['DEEPSEEK_API_KEY'] = 'sk-317aef0fe6344d049bb700c679ddb249'
from openai import AsyncOpenAI

async def test():
    client = AsyncOpenAI(
        api_key=os.environ['DEEPSEEK_API_KEY'],
        base_url='https://api.deepseek.com',
        timeout=90.0
    )
    try:
        resp = await client.chat.completions.create(
            model='deepseek-chat',
            messages=[{'role': 'user', 'content': '用JSON格式返回杭州2天旅行行程，包含景点和美食'}],
            temperature=0.7,
            max_tokens=2000
        )
        print(f'OK: {resp.choices[0].message.content[:300]}')
    except Exception as e:
        print(f'FAIL [{type(e).__name__}]: {e}')

asyncio.run(test())
