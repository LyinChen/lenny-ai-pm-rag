from collections import Counter, defaultdict
import json
import numpy as np
from eval_retrieval import load_questions
import retrieval as R

rows = [json.loads(line) for line in open("data/logs/qa_log.jsonl", encoding="utf-8")]

# 优先从 load_questions() 读取期望档位，不足时再从 markdown 表格补充
expect = {q["id"]: q.get("type", "").strip()[:1] for q in load_questions() if q.get("type")}
for line in open("docs/eval-questions.md", encoding="utf-8"):
    if line.startswith("| Q"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) > 3 and c[3] in ("A", "B", "C", "D"):
            expect[c[0]] = c[3]

print(f"记录数 {len(rows)}（应为 30）  路径分布：{dict(Counter(r['route'] for r in rows))}\n")


def verdict(r, e):
    refused = r["route"].startswith("refused")
    if e == "A":
        if refused:
            return "误拒"
        return "通过" if r["citation_check"]["valid"] else "引用异常"
    if e == "B":
        return "通过" if refused else "放行（可能编造，要读原文）"
    if e == "C":
        return "通过" if r["route"] == "refused_distance" else ("拒答但走了模型" if refused else "越界回答")
    if e == "D":
        return "通过" if r["route"] == "chitchat" else "误走检索"
    return "?"


table = []
for r in rows:
    e = expect.get(r["qid"], "?")
    v = verdict(r, e)
    table.append((r["qid"], e, r["route"], r["best_distance"], v, r["latency_sec"]))
    print(f"{r['qid']} | 期望 {e} | {r['route']:17s} | 距离 {r['best_distance']} | {v} | {r['latency_sec']}s")

by = defaultdict(list)
for t in table:
    by[t[1]].append(t[4])

print("\n=== 分档 ===")
for e in ("A", "B", "C", "D"):
    c = Counter(by[e])
    print(f"{e} 档 {len(by[e])} 题：{dict(c)}")

ok = sum(1 for t in table if t[4] == "通过")
print(f"\n行为通过 {ok}/{len(table)}（A 档“通过”仅代表走了生成且引用编号合规，内容对不对须人读）")

lat = [r["latency_sec"] for r in rows]
tin = [r["tokens_in"] for r in rows]
tout = [r["tokens_out"] for r in rows]
gen = [r for r in rows if r["route"] in ("answered", "refused_prompt")]
print(
    f"\n耗时：中位 {np.median(lat):.2f}s，90 分位 {np.percentile(lat, 90):.2f}s，最大 {max(lat):.2f}s；"
    f"调用模型的 {len(gen)} 题里 >10s 的有 {sum(r['latency_sec'] > 10 for r in gen)} 题"
)
print(f"token：输入合计 {sum(tin)}，输出合计 {sum(tout)}")

print("\n=== 好块位置（Day 6 已知好块体检，存在选择偏差；其余题未检查）===")
try:
    from pool_rate import probe_ids
    rowmap = {r["qid"]: r for r in rows}
    for qid, cid, note in probe_ids():
        r = rowmap.get(qid)
        if not r:
            continue
        top5 = [h["chunk_id"] for h in r["hits"]]
        deep = [c for c, _ in R.dense(r["question"], 100)]
        pos = deep.index(cid) + 1 if cid in deep else None
        where = "前5" if cid in top5 else ("6-20" if pos and pos <= 20 else ("21-100" if pos else "100外"))
        print(f"{qid} | {note} | 位次 {pos} | {where}")
except Exception as ex:
    print(f"跳过好块位置体检（{ex}）")