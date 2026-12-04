import json

import numpy as np

import retrieval as R
from eval_retrieval import load_questions

frozen = json.load(open("data/eval/qvec_frozen.json", encoding="utf-8"))
cs = lambda a, b: float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
bad = []
print("题号 | 冻结向量与 3 次新向量的最小余弦 | 3 次新向量互相的最小余弦")
for q in load_questions():
    f = np.array(frozen[q["q"]])
    fresh = [np.array(R.emb.get_query_embedding(q["q"])) for _ in range(3)]
    vs = min(cs(f, v) for v in fresh)
    mu = min(cs(fresh[i], fresh[j]) for i in range(3) for j in range(i + 1, 3))
    flag = "⚠️" if vs < 0.9999 else ""
    if flag:
        bad.append(q["id"])
    print(f"{q['id']} | {vs:.6f} | {mu:.6f} {flag}")
print("需要检查的题:", bad)

cid = "boris-cherny-0045"
q19 = next(x["q"] for x in load_questions() if x["id"] == "Q19")


def rank(v):
    ids = R.col.query(query_embeddings=[[float(x) for x in v]], n_results=100, include=[])["ids"][0]
    return ids.index(cid) + 1 if cid in ids else None


print("Q19 Boris 位次：冻结向量", rank(frozen[q19]), "| 5 次新向量", [rank(R.emb.get_query_embedding(q19)) for _ in range(5)])