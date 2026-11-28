import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("SILICONFLOW_API_KEY"), base_url="https://api.siliconflow.cn/v1")
MODEL = "deepseek-ai/DeepSeek-V3.2"
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_kb",
            "description": "在知识库中检索资料",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    }
]
Q3 = "想推进一个 AI 功能，要怎么跟领导争取开发资源？"
Q1 = "AI 功能上线之后，我该用哪些指标衡量它做得好不好？"


def try_once(label, q, tools):
    try:
        kw = {"tools": TOOLS} if tools else {}
        r = client.chat.completions.create(
            model=MODEL, temperature=0, max_tokens=100, messages=[{"role": "user", "content": q}], **kw
        )
        print(f"✅ {label}: 正常，调用工具={bool(r.choices[0].message.tool_calls)}")
    except Exception as e:
        print(f"❌ {label}: {str(e)[:70]}")


for i in range(3):
    try_once(f"第3题 带工具 第{i + 1}次", Q3, True)
    time.sleep(2)
for i in range(3):
    try_once(f"第3题 不带工具 第{i + 1}次", Q3, False)
    time.sleep(2)
for i in range(2):
    try_once(f"第1题 带工具 第{i + 1}次", Q1, True)
    time.sleep(2)