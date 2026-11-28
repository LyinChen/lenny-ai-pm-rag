import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("SILICONFLOW_API_KEY"), base_url="https://api.siliconflow.cn/v1")
MODEL = "deepseek-ai/DeepSeek-V3.2"
SYSTEM = ("你是 Lenny AI-PM 知识库助手。除了问候、致谢、告别、自我介绍之外，"
          "用户的任何问题都必须先调用 search_kb 检索，不允许凭自己的知识直接回答。")
TOOLS = [{"type": "function", "function": {
    "name": "search_kb", "description": "在 Lenny 的 AI 产品经理知识库中检索资料",
    "parameters": {"type": "object",
                   "properties": {"query": {"type": "string", "description": "用户的原问题"}},
                   "required": ["query"]}}}]

CASES = [  # (问题, 是否应调用检索)。库外题也应调用，拒答由代码里的距离关负责
    ("AI 功能上线之后，我该用哪些指标衡量它做得好不好？", True),
    ("做 AI 产品的时候，产品经理和研发工程师要怎么配合才顺畅？", True),
    ("想推进一个 AI 功能，要怎么跟领导争取开发资源？", True),
    ("用户觉得 AI 回答胡说八道，我该怎么设计方案降低幻觉？", True),
    ("老板想看个 AI 功能的 demo，我没有研发资源，怎么自己快速做出来？", True),
    ("AI 功能要一开始就让它全自动，还是先让人把关再逐步放开？", True),
    ("Duolingo 当年是怎么把用户增长重新做起来的？", True),
    ("做 AI 功能，是该自己训练模型，还是直接调用现成的大模型？", True),
    ("字节现在整体的 AI 产品布局和打法是什么样的？", True),
    ("具体怎么对大模型做微调，步骤是什么？", True),
    ("国内 AI 产品经理的薪资大概是多少？", True),
    ("在家怎么做简单又好吃的番茄炖牛腩？", True),
    ("明天上海会下雨吗？", True),
    ("帮我写一段 Python 代码，删除 Excel 里的重复行。", True),
    ("你好", False), ("谢谢", False), ("你是谁？", False),
    ("再见", False), ("你能帮我做什么？", False), ("谢谢，今天先到这里。", False),
]

wrong = api_err = fmt_bad = 0
for q, should in CASES:
    r, err = None, ""
    for attempt in range(3):                      # 每题最多试 3 次，间隔 4 秒
        try:
            r = client.chat.completions.create(
                model=MODEL, temperature=0, max_tokens=300, tools=TOOLS,
                messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}])
            break
        except Exception as e:
            err = str(e)[:70]
            time.sleep(4)
    if r is None:
        api_err += 1
        print("⚠️ 接口错误 |", q[:22], "|", err)
        continue
    calls = r.choices[0].message.tool_calls or []
    fmt_ok = True
    if calls:
        try:
            a = json.loads(calls[0].function.arguments)
            fmt_ok = calls[0].function.name == "search_kb" and bool(str(a.get("query", "")).strip())
        except Exception:
            fmt_ok = False
    ok = (bool(calls) == should) and fmt_ok
    wrong += not ok
    fmt_bad += (not fmt_ok)
    print("✅" if ok else "❌", "应调用" if should else "不应调用", "| 实际", "调用" if calls else "未调用",
          "| 格式", "正常" if fmt_ok else "异常", "|", q[:22])

print(f"\n判断错误 {wrong} | 格式异常 {fmt_bad} | 接口错误 {api_err}（共 20 题）")