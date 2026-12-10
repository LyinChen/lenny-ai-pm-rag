"""汇总多遍运行。
用法: PYTHONPATH=src python src/runs_summary.py 基线=文件1,文件2,文件3 e1=文件4,文件5,文件6
"""
import sys

import numpy as np

from compare_runs import bad_citation, expect, is_declared, load, verdict

groups = {}
for arg in sys.argv[1:]:
    name, files = arg.split("=", 1)
    groups[name] = [load(f) for f in files.split(",")]

for name, runs in groups.items():
    print(f"\n######## {name}（{len(runs)} 遍）########")
    for i, rows in enumerate(runs, 1):
        v = {k: [verdict(r, expect[q]) for q, r in rows.items() if expect[q] == k] for k in "ABCD"}
        lat = [r["latency_sec"] for r in rows.values()]
        print(f"第{i}遍 | 条数 {len(rows)} | A档 误拒 {v['A'].count('误拒')} "
              f"声明局限 {v['A'].count('部分回答(声明局限)')} 通过 {v['A'].count('通过')} | "
              f"B档 放行 {v['B'].count('放行')} | C档 {v['C'].count('通过')}/3 D档 {v['D'].count('通过')}/2 | "
              f"回答类引用不合规 {sum(bad_citation(r) for r in rows.values())} | "
              f"耗时中位 {np.median(lat):.1f}s p90 {np.percentile(lat, 90):.1f}s | "
              f"token 输入 {sum(r['tokens_in'] for r in rows.values())} "
              f"输出 {sum(r['tokens_out'] for r in rows.values())}")
    qids = sorted(runs[0])
    A = [q for q in qids if expect[q] == "A"]
    always = [q for q in A if all(is_declared(rr[q]) for rr in runs)]
    never = [q for q in A if not any(is_declared(rr[q]) for rr in runs)]
    flips = [q for q in qids if len({rr[q]["route"] for rr in runs}) > 1]
    print("A档：每一遍都声明局限的题:", len(always), always)
    print("A档：每一遍都没声明的题:", len(never), never)
    print("回答/拒答在几遍之间变过的题:", len(flips), flips)