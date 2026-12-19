"""批量跑 30 题：每题单独容错，已记录过的自动跳过，可中断后重跑。
必须显式指定日志文件；基线文件会被拒绝。回答逻辑（提示词、拒答）不在这里改。
用法（仓库根目录，先 source .venv/bin/activate）：
  PYTHONPATH=src python src/run_batch.py data/logs/qa_day9_e2_r1.jsonl
可选环境变量：
  PROMPT_VARIANT=e1   实验 1 的提示词
  RETRIEVAL=rerank    实验 2：先取 POOL 个，用重排序挑前 5（默认 base）
  POOL=20             候选池大小
  ONLY=Q06,Q23        只跑指定题目
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import answer as A
from eval_retrieval import load_questions

if len(sys.argv) < 2:
    sys.exit("用法: python src/run_batch.py <日志文件>（必须显式指定；基线文件不允许使用）")
log = Path(sys.argv[1])
if log.name in ("qa_log.jsonl", "qa_log_baseline_v1.jsonl"):
    sys.exit("拒绝写入基线文件。请换一个新文件名，例如 data/logs/qa_day9_e2_r1.jsonl")
log.parent.mkdir(parents=True, exist_ok=True)

variant = os.getenv("PROMPT_VARIANT", "base")
if variant in ("e1", "e3"):
    import importlib
    A.ANSWER_SYS = A.ANSWER_SYS + importlib.import_module(f"prompts_{variant}").EXTRA_RULE
elif variant != "base":
    sys.exit(f"未知的 PROMPT_VARIANT: {variant}")

retrieval = os.getenv("RETRIEVAL", "base")
if retrieval not in ("base", "rerank"):
    sys.exit(f"未知的 RETRIEVAL: {retrieval}")
if retrieval == "rerank":
    if variant != "base":
        sys.exit("实验 2 只改检索，提示词必须是 base")
    os.environ.setdefault("RETRIEVAL_LOG", str(log) + ".retr.jsonl")
only = {x for x in os.getenv("ONLY", "").split(",") if x}


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


meta = {"variant": variant,
        "retrieval": retrieval,
        "pool": os.getenv("POOL", "20") if retrieval == "rerank" else None,
        "prompt_sha1": hashlib.sha1(A.ANSWER_SYS.encode("utf-8")).hexdigest()[:12],
        "commit": sh("git", "log", "-1", "--format=%h"),
        "uncommitted_src": sh("git", "status", "-s", "src")}
Path(str(log) + ".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
print("提示词版本:", variant, "| 检索方式:", retrieval, "| 提示词末尾:", A.ANSWER_SYS[-40:].replace("\n", " "))
print("代码提交:", meta["commit"], "| 未提交的 src 改动:", meta["uncommitted_src"] or "无")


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


qs = [q for q in load_questions() if not only or q["id"] in only]
failed = []
for q in qs:
    if q["id"] in done_ids():
        print("跳过", q["id"], "（已有记录）")
        continue
    try:
        A.answer(q["q"], qid=q["id"], qtype=q["type"], log_path=log)
        print("完成", q["id"])
    except Exception as e:
        failed.append(q["id"])
        print("失败", q["id"], type(e).__name__, str(e)[:80])

n = len(done_ids() & {q["id"] for q in qs})
print(f"已记录 {n}/{len(qs)}；失败 {failed or '无'}；不足就再运行一遍，只会补没做完的")