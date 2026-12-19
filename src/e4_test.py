import json

import chat
from claims import flagged

base = {}
for l in open("data/logs/qa_log_baseline_v1.jsonl", encoding="utf-8"):
    if l.strip():
        r = json.loads(l)
        base[r["qid"]] = r


def H(qid):
    b = base[qid]
    return [{"q": b["question"], "a": b["answer_body"], "hit_ids": [h["chunk_id"] for h in b["hits"]]}]


CASES = [("D1", "Q16", "能举个具体的例子吗？", True),
         ("D6", "Q10", "能再详细展开说说吗？", True),
         ("D2", "Q13", "那怎么判断什么时候可以放开？", False),
         ("D3", "Q16", "AI 功能上线之后，我该用哪些指标衡量它做得好不好？", False),
         ("D4", "Q16", "谢谢", False),
         ("D5", "Q16", "那明天上海会下雨吗？", False)]
EXPECT = {"D2": {"answered"}, "D3": {"answered"}, "D4": {"chitchat"}, "D5": {"refused_distance"}}
bad, first, d1_flag = 0, {}, []
for cid, qid, follow, fresh in CASES:
    prev = {h["chunk_id"] for h in base[qid]["hits"]}
    for i in range(3):
        r = chat.ask(follow, H(qid), log_path="data/logs/chat_e4_test.jsonl")
        overlap = len({h["chunk_id"] for h in r["hits"]} & prev)
        ok = (r["excluded"] == 5 and overlap == 0 and r["route"] in ("answered", "refused_prompt")) if fresh \
            else (r["excluded"] == 0 and r["route"] in EXPECT[cid])
        bad += not ok
        if cid == "D1":
            d1_flag.append(flagged("D1", r["answer_body"]))
        if i == 0:
            first[cid] = r
        print(f"{cid} 第{i + 1}遍 {'✅' if ok else '❌'} | 路径 {r['route']} | 排除 {r['excluded']} | "
              f"与上一轮重合 {overlap}/5 | 改写后：{r['standalone']}")
print(f"\n代码判定不通过 {bad} 次（要求 0）；D1 已知说法命中 {sum(d1_flag)}/3（要求 ≤ 1）")
for cid in ("D1", "D6"):
    print(f"\n--- {cid} 第1遍回答 ---\n{first[cid]['final_output']}")