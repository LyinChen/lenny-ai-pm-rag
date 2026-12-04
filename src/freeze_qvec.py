import json
from pathlib import Path
from eval_retrieval import load_questions
import retrieval as R

out = {}
for q in load_questions():
    out[q["q"]] = R.query_vector(q["q"])

Path("data/eval").mkdir(parents=True, exist_ok=True)
Path("data/eval/qvec_frozen.json").write_text(json.dumps(out), encoding="utf-8")
print("已冻结", len(out), "条查询向量")