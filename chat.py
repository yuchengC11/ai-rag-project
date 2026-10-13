import os
import httpx
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DASHSCOPE_API_KEY")

URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

messages = [{"role": "system", "content": "你是一个有用的AI助手，回答简短一些。"}]

print("🤖 AI已启动，输入 exit 退出")

while True:
    user_input = input("👤 你: ")
    if user_input.lower() in ["exit", "quit"]:
        print("再见！")
        break
    if not user_input.strip():
        continue

    messages.append({"role": "user", "content": user_input})

    try:
        r = httpx.post(URL, json={
            "model": "qwen3.8-flash",
            "messages": messages,
            "temperature": 0.7
        }, headers=headers, timeout=30)
        r.raise_for_status()
        reply = r.json()["choices"][0]["message"]["content"]
        print(f"🤖 AI: {reply}\n")
        messages.append({"role": "assistant", "content": reply})
    except Exception as e:
        print(f"❌ 出错: {e}\n")