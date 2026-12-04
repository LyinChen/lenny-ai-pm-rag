import json
import os
import re
import numpy as np

import chromadb
from dotenv import load_dotenv
from llama_index.embeddings.siliconflow import SiliconFlowEmbedding
from rank_bm25 import BM25Okapi

from llm import chat_json

load_dotenv()
emb = SiliconFlowEmbedding(model="BAAI/bge-m3", api_key=os.getenv("SILICONFLOW_API_KEY"))
col = chromadb.PersistentClient(path="chroma_db").get_collection("lenny_chunks")
CHUNKS = [json.loads(l) for l in open("data/processed/chunks.jsonl", encoding="utf-8")]
BY_ID = {c["chunk_id"]: c for c in CHUNKS}

STOP = set("the a an and or of to in on for is are was were be been it that this with as at by "
           "from i you we they he she not but so if do does did have has had can will would "
           "just like".split())


def tokenize(text):
    text = re.sub(r"\(\d\d:\d\d:\d\d\)", " ", text.lower())      # 去掉时间戳
    return [t for t in re.findall(r"[a-z0-9]+", text) if t not in STOP]


BM25 = BM25Okapi([tokenize(c["text"]) for c in CHUNKS])

REWRITE_SYS = (
    "You write search queries for a knowledge base of English interviews and articles about "
    "product management and AI products. Given a user's question (it may be in Chinese), write "
    "3 different English search queries that would retrieve passages answering it. Use the "
    "vocabulary practitioners actually use, including synonyms and related phrasings. "
    'Return JSON only: {"queries": ["...", "...", "..."]}')


def rewrite(question):
    out = chat_json(REWRITE_SYS, question)
    qs = [q for q in out.get("queries", []) if isinstance(q, str) and q.strip()]
    return qs[:3] or [question]


QVEC = {}   # 同一次运行里，同一个问题只算一次坐标
import json as _json, os as _os
if _os.path.exists("data/eval/qvec_frozen.json"):
    QVEC.update(_json.load(open("data/eval/qvec_frozen.json", encoding="utf-8")))


def query_vector(text, verify=True):
    if text in QVEC:
        return QVEC[text]
    v = np.array(emb.get_query_embedding(text), dtype=np.float32)
    if verify:                      # 算两次对一下，防"坏坐标"
        v2 = np.array(emb.get_query_embedding(text), dtype=np.float32)
        cos = float(v @ v2 / (np.linalg.norm(v) * np.linalg.norm(v2)))
        if cos < 0.999:
            print(f"[warn] 坐标异常 cos={cos:.4f}，改用第二次")
            v = v2
    QVEC[text] = v.tolist()
    return v.tolist()


def dense_ann(query, n=20):
    """旧的近似检索，保留用于复现 Day 6 的历史记录，不再作为判据。"""
    r = col.query(query_embeddings=[query_vector(query)], n_results=n,
                  include=["distances"])
    return list(zip(r["ids"][0], r["distances"][0]))


_QIDS, _QE = None, None


def _exact_matrix():
    global _QIDS, _QE
    if _QE is None:
        got = col.get(include=["embeddings"])
        E = np.array(got["embeddings"], dtype=np.float32)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        _QIDS, _QE = got["ids"], E
    return _QIDS, _QE


def dense(query, n=20):
    """精确余弦检索：同一个问题在任何进程都是同一个结果。
    2,806 条语料全量比较约 1.7 毫秒；语料涨到两万条以上再考虑换回 dense_ann。"""
    ids, E = _exact_matrix()
    v = np.asarray(query_vector(query), dtype=np.float32)
    v = v / np.linalg.norm(v)
    sims = E @ v
    order = np.argsort(-sims, kind="stable")[:n]
    return [(ids[i], float(1.0 - sims[i])) for i in order]




def bm25(query, n=20):
    scores = BM25.get_scores(tokenize(query))
    top = sorted(range(len(scores)), key=lambda i: -scores[i])[:n]
    return [(CHUNKS[i]["chunk_id"], float(scores[i])) for i in top if scores[i] > 0]


def rrf(rank_lists, k=60, top=5):
    score = {}
    for lst in rank_lists:
        for rank, cid in enumerate(lst, 1):
            score[cid] = score.get(cid, 0) + 1 / (k + rank)
    return sorted(score, key=lambda c: -score[c])[:top]


def baseline(question, top=5):
    """改进前：原问题直接做向量检索（Day 4 的做法）"""
    res = dense(question, top)
    return {"ids": [c for c, _ in res], "best_distance": res[0][1]}


def pipeline(question, top=5):
    """改进后：改写成 3 个英文问法，每个问法做向量+关键词两路检索，再合并"""
    qs = rewrite(question)
    lists, best = [], 9.0
    for q in qs:
        d = dense(q)
        best = min(best, d[0][1])
        lists += [[c for c, _ in d], [c for c, _ in bm25(q)]]
    return {"queries": qs, "ids": rrf(lists, top=top), "best_distance": best}