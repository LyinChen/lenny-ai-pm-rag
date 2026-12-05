"""批量跑 30 题：每题单独容错，已记录过的自动跳过，可中断后重跑。

为什么单独有这个脚本：Day 9 的实验 0 要复现 Baseline v1，answer.py 一个字都不能动，
容错只能放在外面。某题抛异常不会中断整批，半行 JSON 也不会让下一批起不来。

用法（仓库根目录，先 source .venv/bin/activate）：
  PYTHONPATH=src python src/run_batch.py data/logs/qa_day9_e0.jsonl
必须指定日志文件名，基线文件会被拒绝。
"""
import json
import sys
from pathlib import Path

import answer as A
from eval_retrieval import load_questions

if len(sys.argv) < 2:
    sys.exit("用法: python src/run_batch.py <日志文件>（必须显式指定；基线文件 qa_log.jsonl 不允许使用）")
log = Path(sys.argv[1])
if log.name in ("qa_log.jsonl", "qa_log_baseline_v1.jsonl"):
    sys.exit("拒绝写入基线文件。请换一个新文件名，例如 data/logs/qa_day9_e0.jsonl")
log.parent.mkdir(parents=True, exist_ok=True)


def done_ids():
    if not log.exists():
        return set()
    ids = set()
    for line in open(log, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:                        # 上次中断可能留下半行，跳过而不是整批起不来
            ids.add(json.loads(line)["qid"])
        except Exception:
            continue
    return ids


qs = load_questions()
for q in qs:
    if q["id"] in done_ids():
        print("跳过", q["id"], "（已有记录）")
        continue
    try:
        A.answer(q["q"], qid=q["id"], qtype=q["type"], log_path=log)
        print("完成", q["id"])
    except Exception as e:
        print("失败", q["id"], type(e).__name__, str(e)[:80])

n = len(done_ids())
print(f"已记录 {n}/{len(qs)}；不足就再运行一遍，只会补没做完的")