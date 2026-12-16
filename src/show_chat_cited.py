import json
import sys

import retrieval as R

idx, *nums = sys.argv[1:]
rows = [json.loads(l) for l in open("data/logs/chat_followup_test.jsonl", encoding="utf-8") if l.strip()]
rec = rows[int(idx) - 1]
print("改写后:", rec["standalone"])
for n in nums:
    h = rec["hits"][int(n) - 1]
    c = R.BY_ID[h["chunk_id"]]
    print(f"--- [{n}] {c['title'][:50]} | {c['start_ts'] or '-'} | 距离 {h['distance']}\n{c['text']}\n")