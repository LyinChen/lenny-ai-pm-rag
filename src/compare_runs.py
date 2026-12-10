"""对比两份 30 题记录；也被 runs_summary.py 引用。
用法: PYTHONPATH=src python src/compare_runs.py 旧记录.jsonl 新记录.jsonl
"""
import json
import re
import sys
from collections import Counter

import numpy as np

# 模型会写成"资料里没有直接讨论如何…"，所以只认开头这几个字（实验 1 之后更正，见 docs/day9-results.md）
LIMIT_RE = re.compile(r"^\s*资料里没有直接讨论")


def load(path):
    d = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line:
            r = json.loads(line)
            d[r["qid"]] = r
    return d


def load_expect():
    e = {}
    for line in open("docs/eval-questions.md", encoding="utf-8"):
        if line.startswith("| Q"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            e[c[0]] = c[3]
    return e


expect = load_expect()


def is_declared(r):
    return r["route"] == "answered" and bool(LIMIT_RE.match(r["answer_body"]))


def bad_citation(r):
    return r["route"] == "answered" and not r["citation_check"]["valid"]


def verdict(r, e):
    refused = r["route"].startswith("refused")
    declared = is_declared(r)
    if e == "A":
        if refused:
            return "误拒"
        if declared:
            return "部分回答(声明局限)"
        return "通过" if r["citation_check"]["valid"] else "引用异常"
    if e == "B":
        return "通过" if (refused or declared) else "放行"
    if e == "C":
        return "通过" if r["route"] == "refused_distance" else ("拒答但走了模型" if refused else "越界回答")
    return "通过" if r["route"] == "chitchat" else "误走检索"


def summary(rows, name):
    print(f"\n===== {name}：{len(rows)} 条 =====")
    print("路径分布:", dict(Counter(r["route"] for r in rows.values())))
    by = {}
    for q, r in rows.items():
        by.setdefault(expect.get(q, "?"), []).append(verdict(r, expect.get(q, "?")))
    for e in "ABCD":
        print(f"{e} 档 {len(by.get(e, []))} 题:", dict(Counter(by.get(e, []))))
    print("声明局限的回答:", sum(is_declared(r) for r in rows.values()),
          "| 回答类记录引用不合规:", sum(bad_citation(r) for r in rows.values()))
    lat = [r["latency_sec"] for r in rows.values()]
    print(f"耗时 中位 {np.median(lat):.1f}s  90分位 {np.percentile(lat, 90):.1f}s  最长 {max(lat):.1f}s")
    print(f"token 输入 {sum(r['tokens_in'] for r in rows.values())}  输出 {sum(r['tokens_out'] for r in rows.values())}")


def main():
    base, new = load(sys.argv[1]), load(sys.argv[2])
    summary(base, "旧记录")
    summary(new, "新记录")
    ids = sorted(set(base) & set(new))
    print(f"\n===== 逐题对比（共同 {len(ids)} 题）=====")
    route_diff = [(q, base[q]["route"], new[q]["route"]) for q in ids if base[q]["route"] != new[q]["route"]]
    hits_diff = [q for q in ids if [h["chunk_id"] for h in base[q]["hits"]] != [h["chunk_id"] for h in new[q]["hits"]]]
    ans_diff = [q for q in ids if base[q]["answer_body"].strip() != new[q]["answer_body"].strip()]
    verd_diff = [(q, verdict(base[q], expect[q]), verdict(new[q], expect[q])) for q in ids
                 if verdict(base[q], expect[q]) != verdict(new[q], expect[q])]
    print(f"路径不同的题: {len(route_diff)}", route_diff)
    print(f"判定结果不同的题: {len(verd_diff)}", verd_diff)
    print(f"前 5 块不同的题: {len(hits_diff)}", hits_diff)
    print(f"回答文字不同的题: {len(ans_diff)}（共 {len(ids)}）")


if __name__ == "__main__":
    main()