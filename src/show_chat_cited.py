import json
import sys

import retrieval as R

args = sys.argv[1:]
log = "data/logs/chat_followup_test.jsonl"
if args and args[0].endswith(".jsonl"):
    log, args = args[0], args[1:]
idx, *nums = args
rec = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()][int(idx) - 1]
print("改写后:", rec["standalone"], "| 排除块数:", rec.get("excluded"))
print("上一轮回答:", rec["history"][0]["a"][:500], "\n")
for n in nums:
    h = rec["hits"][int(n) - 1]
    c = R.BY_ID[h["chunk_id"]]
    print(f"--- [{n}] {c['title'][:50]} | {c['start_ts'] or '-'} | 距离 {h['distance']}\n{c['text']}\n")