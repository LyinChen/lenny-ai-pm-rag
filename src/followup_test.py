"""Day 10 追问测试。上文用基线日志里记录的回答，保证每次相同。
用法（仓库根目录）：PYTHONPATH=src python src/followup_test.py 2>&1 | tee data/logs/followup_test.txt
"""
import json
import re

import answer as A
import chat

base = {}
for line in open("data/logs/qa_log_baseline_v1.jsonl", encoding="utf-8"):
    line = line.strip()
    if line:
        r = json.loads(line)
        base[r["qid"]] = r


def H(qid):
    return [{"q": base[qid]["question"], "a": base[qid]["answer_body"]}]


DUO = r"Duolingo|多邻国"
CASES = [
    ("D1", "指代追问", "Q16", "能举个具体的例子吗？", {"must": DUO, "routes": {"answered"}}),
    ("D2", "追问时机", "Q13", "那怎么判断什么时候可以放开？",
     {"must": r"自主|放开|放权|全自动|人工", "routes": {"answered", "refused_prompt"}}),
    ("D3", "换话题", "Q16", "AI 功能上线之后，我该用哪些指标衡量它做得好不好？",
     {"must_not": DUO, "routes": {"answered", "refused_prompt"}}),
    ("D4", "致谢", "Q16", "谢谢", {"routes": {"chitchat"}, "zero_tokens": True}),
    ("D5", "库外追问", "Q16", "那明天上海会下雨吗？", {"must_not": DUO, "routes": {"refused_distance"}}),
]
RUNS = 3
bad_groups, errors, extra_sec, extra_tok, first = 0, 0, [], [], {}

for cid, name, qid, follow, rule in CASES:
    oks = []
    for i in range(RUNS):
        r = chat.ask(follow, H(qid), log_path="data/logs/chat_followup_test.jsonl")
        good = r["route"] in rule["routes"] and r["route"] != "error"
        if "must" in rule:
            good = good and bool(re.search(rule["must"], r["standalone"]))
        if "must_not" in rule:
            good = good and not re.search(rule["must_not"], r["standalone"])
        if rule.get("zero_tokens"):
            good = good and r["tokens_in_total"] == 0 and r["tokens_out_total"] == 0
        errors += r["route"] == "error"
        oks.append(good)
        if r["rewritten"] or r["history_turns"]:
            extra_sec.append(r["latency_total_sec"] - r["latency_sec"])
            extra_tok.append(r["tokens_in_total"] + r["tokens_out_total"] - r["tokens_in"] - r["tokens_out"])
        print(f"{cid} {name} 第{i + 1}遍 {'✅' if good else '❌'} | 路径 {r['route']} | "
              f"改写后：{r['standalone']} | 最近距离 {r['best_distance']} | 总耗时 {r['latency_total_sec']}s | "
              f"错误：{r['error']}")
        if i == 0:
            first[cid] = r
    bad_groups += (not all(oks))

print(f"\n通过线 1：{15 - 3 * bad_groups if bad_groups == 0 else '有不通过的组'}；不通过的组数 {bad_groups}（要求 0）")
print(f"通过线 2：15 次里错误路径 {errors} 次（要求 0）")
print(f"通过线 5：改写额外耗时平均 {sum(extra_sec) / max(len(extra_sec), 1):.2f}s 最长 {max(extra_sec, default=0):.2f}s；"
      f"额外 token 平均 {sum(extra_tok) / max(len(extra_tok), 1):.0f}")

# 通过线 3：保底自测（用桩替换真实调用，不花钱）
real_answer, real_condense = A.answer, chat.condense
stub = {"route": "answered", "refused": False, "final_output": "stub", "answer_body": "stub",
        "best_distance": 0.3, "hits": [], "sources": [], "latency_sec": 0, "tokens_in": 0, "tokens_out": 0,
        "citation_check": {"valid": True, "found": [], "invalid": []}}
A.answer = lambda q, **kw: dict(stub)
chat.condense = lambda h, q: (_ for _ in ()).throw(RuntimeError("模拟改写失败"))
r1 = chat.ask("能举个例子吗？", H("Q16"), log_path=None)
ok1 = r1["route"] != "error" and r1["standalone"] == "能举个例子吗？" and "condense_failed" in (r1["error"] or "")
chat.condense = real_condense


def boom(q, **kw):
    raise RuntimeError("模拟回答失败")


A.answer = boom
chat.condense = lambda h, q: q
r2 = chat.ask("能举个例子吗？", H("Q16"), log_path=None)
ok2 = r2["route"] == "error" and r2["final_output"] == chat.FRIENDLY_ERROR
A.answer, chat.condense = real_answer, real_condense
print(f"通过线 3：改写失败 → 用原问题继续 {'✅' if ok1 else '❌'}；回答失败 → 友好提示且不抛异常 {'✅' if ok2 else '❌'}")

print("\n通过线 4（人读第 1 遍回答）：")
for cid in ("D1", "D2"):
    print(f"--- {cid} 改写后：{first[cid]['standalone']}\n{first[cid]['final_output']}\n")