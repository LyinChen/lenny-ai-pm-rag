"""Day 8 的一次性核查：30 题的前 5，精确 / Chroma / 日志三者是否一致。
Day 8 起 dense() 已是精确检索，"精确 vs Chroma"这一路恒等，保留作历史记录。
用法：PYTHONPATH=src python src/diagnostics/check_ann_all.py
"""
import json

import numpy as np

import retrieval as R
from eval_retrieval import load_questions

got = R.col.get(include=["embeddings"])
ids = got["ids"]
E = np.array(got["embeddings"], dtype=float)
E /= np.linalg.norm(E, axis=1, keepdims=True)

logged = {}
for l in open("data/logs/qa_log.jsonl", encoding="utf-8"):
    r = json.loads(l)
    logged[r["qid"]] = [h["chunk_id"] for h in r["hits"]]

diff = 0
for q in load_questions():
    if q["type"].startswith("闲聊"):
        continue
    v = np.array(R.query_vector(q["q"]), dtype=float)
    v /= np.linalg.norm(v)
    exact5 = [ids[i] for i in np.argsort(-(E @ v))[:5]]
    chroma5 = [c for c, _ in R.dense(q["q"], 5)]
    lg = logged.get(q["id"], [])
    ok = set(exact5) == set(chroma5) == set(lg)
    diff += (not ok)
    if not ok:
        print(f"{q['id']} ❌ 精确与 Chroma 差 {len(set(exact5) - set(chroma5))} 块，"
              f"精确与日志差 {len(set(exact5) - set(lg))} 块")
print(f"\n28 题（不含闲聊）中前 5 不一致的有 {diff} 题")

cid = "boris-cherny-0045"
q19 = next(x["q"] for x in load_questions() if x["id"] == "Q19")
v = np.array(R.query_vector(q19), dtype=float)
sims = E @ (v / np.linalg.norm(v))
print("Q19 Boris 精确位次:", int((sims > sims[ids.index(cid)]).sum()) + 1)
for n in (5, 10, 20, 50, 100, 150, 200, 300):
    res = R.col.query(query_embeddings=[R.query_vector(q19)], n_results=n, include=[])["ids"][0]
    print(f"Chroma 取前 {n:3d}: ", res.index(cid) + 1 if cid in res else None)