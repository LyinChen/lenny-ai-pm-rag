import json
import sys

import retrieval as R

qid, *nums = sys.argv[1:]
rec = [r for r in map(json.loads, open("data/logs/qa_log.jsonl", encoding="utf-8")) if r["qid"] == qid][-1]
for n in nums:
    h = rec["hits"][int(n) - 1]
    c = R.BY_ID[h["chunk_id"]]
    print(f"--- [{n}] {c['title'][:50]} | {c['start_ts'] or '-'} | 距离 {h['distance']}\n{c['text']}\n")