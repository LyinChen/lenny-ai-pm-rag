import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
c = OpenAI(api_key=os.getenv("SILICONFLOW_API_KEY"), base_url="https://api.siliconflow.cn/v1")
SYSTEM = ("你是 Lenny AI-PM 知识库助手。除了问候、致谢、告别、自我介绍之外，"
          "用户的任何问题都必须先调用 search_kb 检索，不允许凭自己的知识直接回答。")
TOOLS = [{"type": "function", "function": {
    "name": "search_kb", "description": "在 Lenny 的 AI 产品经理知识库中检索资料",
    "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                   "required": ["query"]}}}]
for i in range(3):
    r = c.chat.completions.create(model="deepseek-ai/DeepSeek-V3.2", temperature=0, max_tokens=200,
                                  tools=TOOLS, messages=[{"role": "system", "content": SYSTEM},
                                                         {"role": "user", "content": "明天上海会下雨吗？"}])
    m = r.choices[0].message
    print(f"第{i + 1}次 调用工具={bool(m.tool_calls)} | 内容: {(m.content or '')[:120]}")