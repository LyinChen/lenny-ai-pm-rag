import json
import os

os.environ["RETRIEVAL"] = "base"
import retrieval as R

rows = [json.loads(l) for l in open("data/logs/qa_log_baseline_v1.jsonl", encoding="utf-8")]
n = bad = 0
for r in rows:
    if not r["hits"]:
        continue
    top, gate = R.retrieve(r["question"], gate=0.47)
    n += 1
    if [c for c, _ in top] != [h["chunk_id"] for h in r["hits"]] or abs(gate - r["best_distance"]) > 1e-5:
        bad += 1
        print("❌", r["qid"])
print(f"base 模式与基线记录对比：{n} 题，不一致 {bad} 题")