import json

import retrieval as R

rows = [json.loads(l) for l in open("data/logs/qa_log.jsonl", encoding="utf-8")]
diff_ids = 0
maxd = 0.0
for r in rows:
    if not r["hits"]:
        continue                      # 闲聊题没有检索记录
    new = R.dense(r["question"], 5)
    old = [(h["chunk_id"], h["distance"]) for h in r["hits"]]
    if {c for c, _ in new} != {c for c, _ in old}:
        diff_ids += 1
        print("❌ 前 5 不同:", r["qid"])
    maxd = max(maxd, max(abs(a[1] - b[1]) for a, b in zip(new, old)))
print(f"前 5 块不同的题: {diff_ids}；距离最大差: {maxd:.6f}")

q19 = next(r["question"] for r in rows if r["qid"] == "Q19")
print("Q19 前 8:", [(c.split("-")[-1], round(d, 3)) for c, d in R.dense(q19, 8)])