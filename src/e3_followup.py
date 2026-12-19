import json

import answer as A
import chat
from prompts_e3 import EXTRA_RULE

A.ANSWER_SYS = A.ANSWER_SYS + EXTRA_RULE
base = {}
for line in open("data/logs/qa_log_baseline_v1.jsonl", encoding="utf-8"):
    if line.strip():
        r = json.loads(line)
        base[r["qid"]] = r
H = lambda qid: [{"q": base[qid]["question"], "a": base[qid]["answer_body"]}]
for cid, qid, follow in (("D1", "Q16", "能举个具体的例子吗？"), ("D2", "Q13", "那怎么判断什么时候可以放开？")):
    for i in range(3):
        r = chat.ask(follow, H(qid), log_path="data/logs/chat_e3_test.jsonl")
        print(f"===== {cid} 第{i + 1}遍 | 路径 {r['route']} | 改写后：{r['standalone']}\n{r['final_output']}\n")