"""Day 10：带上文的问答入口。answer.py 不改。
ask(question, history) 始终返回记录字典，不抛异常。
history = [{"q": 上一轮问题, "a": 上一轮回答正文}]，只用最近 1 轮。
"""
import re
import retrieval as R
EXPAND = re.compile(r"例子|举例|举个|展开|详细|再说|还有吗|更多|细说")
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import answer as A
from llm import USAGE, chat_text

CHAT_LOG = Path("data/logs/chat_log_dev.jsonl")
FRIENDLY_ERROR = "服务暂时繁忙，请稍后再试一次。"
import threading
_LOCK = threading.Lock()
NO_MORE = "关于这个话题，我没有找到更多可以展开的资料。你可以换个角度问，或者把问题问得更具体一些。"

CONDENSE_SYS = (
    "你负责把用户的追问改写成一个不依赖上文、可以单独检索的中文问题。\n"
    "规则：1. 只补全指代和省略的内容，不要回答，不要添加上文没有的信息。\n"
    "2. 如果用户这一轮的话本身已经完整，或者换了一个新话题，请原样输出，不要把上一轮的话题带进来。\n"
    "3. 只输出改写后的问题，一句话，不要解释。"
)


def condense(history, question):
    last = history[-1]
    user = (f"上一轮用户问题：{last['q']}\n上一轮回答摘要：{last['a'][:300]}\n\n"
            f"用户这一轮说：{question}\n\n改写后的完整问题：")
    out = chat_text(CONDENSE_SYS, user, max_tokens=120, retries=2).strip()
    out = out.splitlines()[0].strip().strip("“”\"") if out else ""
    return out if 0 < len(out) <= 150 else question      # 输出为空或异常长，就回到原问题


def _error_record():
    return {"route": "error", "refused": False, "final_output": FRIENDLY_ERROR,
            "answer_body": FRIENDLY_ERROR, "sources": [], "hits": [], "best_distance": None,
            "citation_check": {"valid": True, "found": [], "invalid": []},
            "latency_sec": 0.0, "tokens_in": 0, "tokens_out": 0}


def ask(question, history=None, log_path=CHAT_LOG):
    t0 = time.perf_counter()
    in0, out0 = USAGE["in"], USAGE["out"]
    history = (history or [])[-1:]
    q = (question or "").strip()
    standalone, note, excl = q, None, set()
    try:
        if not q:
            raise ValueError("空问题")
        if history and not A.is_chitchat(q):
            try:
                standalone = condense(history, q)
            except Exception as e:                       # 保底：改写失败，用原问题继续
                standalone, note = q, f"condense_failed: {type(e).__name__}: {str(e)[:80]}"
            if EXPAND.search(q):                          # 要例子/展开：排除上一轮已用过的块
                excl = set(history[-1].get("hit_ids", []))
        with _LOCK:                                       # EXCLUDE 是全局变量，请求排队，避免多人串话
            R.EXCLUDE = excl
            try:
                rec = dict(A.answer(standalone, log_path=None))
            finally:
                R.EXCLUDE = set()
        if excl and rec.get("route") == "refused_prompt":
            rec["final_output"] = NO_MORE                 # 要展开却没有更多：不要说"知识库里没找到"
            rec["expand_no_more"] = True
    except Exception as e:                               # 保底：回答失败，返回友好提示
        rec, note = _error_record(), f"{type(e).__name__}: {str(e)[:100]}"
    rec.update({"asked": q, "standalone": standalone, "rewritten": standalone != q,
                "history_turns": len(history), "error": note, "excluded": len(excl),
                "latency_total_sec": round(time.perf_counter() - t0, 3),
                "tokens_in_total": USAGE["in"] - in0, "tokens_out_total": USAGE["out"] - out0,
                "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")})
    if log_path:
        p = Path(log_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps({**rec, "history": history}, ensure_ascii=False) + "\n")
    return rec