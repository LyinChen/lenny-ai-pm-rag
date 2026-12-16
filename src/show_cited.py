import json
import sys

import retrieval as R

args = sys.argv[1:]
log = "data/logs/qa_log_baseline_v1.jsonl"
if args and args[0].endswith(".jsonl"):
    log, args = args[0], args[1:]
qid, *nums = args
rec = [r for r in map(json.loads, (l for l in open(log, encoding="utf-8") if l.strip())) if r["qid"] == qid][-1]
for n in nums:
    h = rec["hits"][int(n) - 1]
    c = R.BY_ID[h["chunk_id"]]
    print(f"--- [{n}] {c['title'][:50]} | {c['start_ts'] or '-'} | 距离 {h['distance']}\n{c['text']}\n")