import json
import sys

qid, files = sys.argv[1], sys.argv[2:]
for f in files:
    for line in open(f, encoding="utf-8"):
        line = line.strip()
        if line:
            r = json.loads(line)
            if r["qid"] == qid:
                print(f"===== {qid} | {f.split('/')[-1]} | {r['route']} =====\n{r['answer_body']}\n")