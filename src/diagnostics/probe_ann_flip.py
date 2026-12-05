"""单进程探针：Q19 的好块 boris-cherny-0045，在 Chroma 近似搜索的前 20 里出不出现。
一个进程只查一次；要跑多个进程（每个进程重新打开库）才看得出"换进程就翻转"。
用法（仓库根目录）：
  for i in $(seq 10); do PYTHONPATH=src python src/diagnostics/probe_ann_flip.py; done \
    | tee data/logs/ann_flip.txt
"""
import os

import numpy as np

import retrieval as R
from eval_retrieval import load_questions

q = next(x["q"] for x in load_questions() if x["id"] == "Q19")
cid = "boris-cherny-0045"

v = np.array(R.query_vector(q), dtype=float)
v /= np.linalg.norm(v)
res = R.col.query(query_embeddings=[v.tolist()], n_results=20, include=[])["ids"][0]
rank = res.index(cid) + 1 if cid in res else None
print(f"pid {os.getpid()}  Chroma 前 20 内位次: {rank if rank else '未出现'}")