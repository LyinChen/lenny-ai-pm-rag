"""实验 2（精排）对照通过线的报告。只读日志，不调用任何接口。
用法（仓库根目录）：PYTHONPATH=src python src/e2_report.py 2>&1 | tee data/logs/e2_report.txt
"""
import json
import re
import sys

import numpy as np

import retrieval as R
from compare_runs import bad_citation, expect, load, verdict
from eval_retrieval import load_questions
from pool_rate import probe_ids

BASE = ["data/logs/qa_log_baseline_v1.jsonl", "data/logs/qa_day9_e0.jsonl", "data/logs/qa_day9_e0b.jsonl"]
E2 = [f"data/logs/qa_day9_e2_r{i}.jsonl" for i in (1, 2, 3)]
base = [load(p) for p in BASE]
e2 = [load(p) for p in E2]
for i, rows in enumerate(e2, 1):
    if len(rows) != 30:
        sys.exit(f"e2 第{i}遍只有 {len(rows)} 条，不是 30，先补跑再出报告")
QS = {q["id"]: q["q"] for q in load_questions()}
ok = lambda b: "✅" if b else "❌"


def retr(path):
    d = {}
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                d[r["question"]] = r          # 同一问题有多条时取最后一条
    except FileNotFoundError:
        pass
    return d


rts = [retr(p + ".retr.jsonl") for p in E2]

print("== 通过线 1：Q02、Q06、Q19 × 3 遍 ==")
KEY, tot = ["Q02", "Q06", "Q19"], 0
for q in KEY:
    routes = [rows[q]["route"] for rows in e2]
    n = routes.count("answered")
    tot += n
    print(f"{q} e2 三遍路径 {routes} → 回答 {n}/3 | 基线三遍回答 {sum(r[q]['route'] == 'answered' for r in base)}/3")
print(f"合计回答 {tot}/9（线 ≥ 7，基线 4/9）{ok(tot >= 7)}；还要读回答，不能只数\n")


def stats(rows):
    by = {k: [verdict(r, expect[q]) for q, r in rows.items() if expect[q] == k] for k in "ABCD"}
    return {"A误拒": by["A"].count("误拒"), "B放行": by["B"].count("放行"),
            "C通过": by["C"].count("通过"), "D通过": by["D"].count("通过"),
            "引用不合规": sum(bad_citation(r) for r in rows.values())}


bs, es = [stats(r) for r in base], [stats(r) for r in e2]
print("== 通过线 2：副作用 ==")
for name, s in zip(["基线 v1", "基线 e0", "基线 e0b", "e2 第1遍", "e2 第2遍", "e2 第3遍"], bs + es):
    print(f"{name:9s}", s)
c2a = all(s["B放行"] <= max(x["B放行"] for x in bs) for s in es) and \
    sum(s["B放行"] for s in es) <= sum(x["B放行"] for x in bs)
c2b = all(s["A误拒"] <= max(x["A误拒"] for x in bs) for s in es)
c2c = all(s["C通过"] == 3 and s["D通过"] == 2 and s["引用不合规"] == 0 for s in es)
dist_base = {q for q, r in base[0].items() if r["route"] == "refused_distance"}
c2d = all({q for q, r in rows.items() if r["route"] == "refused_distance"} == dist_base for rows in e2)
print(f"B 档放行（每遍 ≤ {max(x['B放行'] for x in bs)}，合计 ≤ {sum(x['B放行'] for x in bs)}）{ok(c2a)} | "
      f"A 档误拒不高于基线最大值 {ok(c2b)} | C/D/引用 {ok(c2c)} | 距离关拒答的题与基线相同 {ok(c2d)}\n")

print("== 通过线 3：前 5 变化 ≥ 3 块、两边都回答了的题（对照 e0b 与 e2 第 1 遍）==")
chg = {}
for q in sorted(e2[0]):
    a = [h["chunk_id"] for h in base[2][q]["hits"]]
    b = [h["chunk_id"] for h in e2[0][q]["hits"]]
    if a and b:
        chg[q] = 5 - len(set(a) & set(b))
print("前 5 变了几块的题数分布:", {k: list(chg.values()).count(k) for k in range(6)})
cand = [q for q, n in chg.items() if n >= 3 and base[2][q]["route"] == "answered"
        and e2[0][q]["route"] == "answered"][:8]
path_diff = [(q, base[2][q]["route"], e2[0][q]["route"]) for q in e2[0] if base[2][q]["route"] != e2[0][q]["route"]]
print("要人读的题（最多 8 题）:", cand)
print("路径变了的题（e0b → e2 第 1 遍）:", path_diff)
print("读法: for q in " + " ".join(cand) + "; do python src/show_answers.py $q "
      "data/logs/qa_day9_e0b.jsonl data/logs/qa_day9_e2_r1.jsonl; done\n")

print("== 记录项：目标块有没有进前 5 ==")
pr = probe_ids()
targets = {"Q02": [c for q, c, _ in pr if q == "Q02"],
           "Q19": [c for q, c, _ in pr if q == "Q19"],
           "Q06": [c["chunk_id"] for c in R.CHUNKS if c["doc_id"].startswith("beyond-vibe-checks")
                   and re.search(r"hallucination detection", c["text"], re.I)]}
for q in KEY:
    rec = rts[0].get(QS[q])
    if not rec or "pool" not in rec:
        print(q, "第 1 遍没有重排记录")
        continue
    pool = [c for c, _ in rec["pool"]]
    ranked = [c for c, _ in rec.get("reranked", [])]
    for t in targets[q]:
        print(f"{q} {t.split('-')[-1]:>4s} 向量位次 {pool.index(t) + 1 if t in pool else '池外'}"
              f" → 重排后 {ranked.index(t) + 1 if t in ranked else '—'} | 进前 5: {'是' if t in rec['top'] else '否'}")

print("\n== 通过线 4：重排耗时 ==")
secs = [r["rerank_sec"] for rt in rts for r in rt.values() if "rerank_sec" in r]
skipped = sum(1 for rt in rts for r in rt.values() if r.get("skipped"))
if secs:
    print(f"调用重排 {len(secs)} 次，跳过 {skipped} 次；平均 {np.mean(secs):.2f}s p90 {np.percentile(secs, 90):.2f}s "
          f"最长 {max(secs):.2f}s（线：平均 ≤ 1.0）{ok(np.mean(secs) <= 1.0)}")
    print("重排输入 token 合计:", sum(r.get("rerank_tokens", 0) for rt in rts for r in rt.values()))
else:
    print("没有重排记录")

print("\n== 整体耗时与 token（只比第 1 遍；后两遍会命中缓存）==")
for name, rows in [("基线 v1", base[0]), ("基线 e0", base[1]), ("基线 e0b", base[2]), ("e2 第1遍", e2[0])]:
    lat = [r["latency_sec"] for r in rows.values()]
    print(f"{name:8s} 中位 {np.median(lat):.1f}s p90 {np.percentile(lat, 90):.1f}s 最长 {max(lat):.1f}s | "
          f"token 输入 {sum(r['tokens_in'] for r in rows.values())} 输出 {sum(r['tokens_out'] for r in rows.values())}")
print("\n通过线 3（人读）和通过线 1 里的'读回答'需要人工完成，本脚本不判定。")