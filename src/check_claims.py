import json
import sys
import retrieval as R

path, qid, *kws = sys.argv[1:]
rec = [r for r in (json.loads(l) for l in open(path, encoding="utf-8")) if r["qid"] == qid][-1]
print("问题:", rec["question"])
for h in rec["hits"]:
    text = R.BY_ID[h["chunk_id"]]["text"].lower()
    print(f"[{h['rank']}] {h['chunk_id']} 含关键词:", [k for k in kws if k.lower() in text] or "无")