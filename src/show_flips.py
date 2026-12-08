import json
import sys


def load(p):
    d = {}
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line:
            r = json.loads(line)
            d[r["qid"]] = r
    return d


a = load("data/logs/qa_log_baseline_v1.jsonl")
b = load("data/logs/qa_day9_e0.jsonl")
for q in sys.argv[1:]:
    for name, d in (("基线", a), ("重跑", b)):
        r = d[q]
        print(f"===== {q} {name} | {r['route']} | 最近距离 {r['best_distance']} =====")
        print(r["answer_body"], "\n")