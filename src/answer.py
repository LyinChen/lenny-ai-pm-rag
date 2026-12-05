import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import retrieval as R
from llm import USAGE, chat_text

THRESHOLD = 0.47  # 临时距离警戒线（超过这个数就说明库里没找到）
DEFAULT_LOG = Path("data/logs/qa_log_dev.jsonl")

# 前台分拣词库：问候、道谢、告别、自我介绍
_GREET = r"(你好|您好|哈喽|嗨|早上好|下午好|晚上好|在吗|hi|hello|hey)"
_THANKS = r"(谢谢|多谢|感谢|辛苦了|thanks|thankyou)"
_BYE = r"(再见|拜拜|bye|今天先到这里|先这样|就这样|到此为止)"
_SELF = r"(你是谁|你是什么|你叫什么|你能做什么|你能帮我做什么|你可以做什么|你有什么功能|你会什么)"
_CLAUSE = re.compile(rf"^({_GREET}|{_THANKS}|{_BYE}|{_SELF})$", re.I)

# 给撰写助手（大模型）的“紧箍咒”
ANSWER_SYS = (
    "你是面向 0–2 年经验产品经理的 AI 知识库助手。请严格根据下方提供的 5 条英文访谈/文章片段回答用户的中文问题。\n"
    "必须遵守以下硬性规则：\n"
    "1. 只能使用给定片段中的信息作答，严禁使用你自己的背景知识补充或推测。\n"
    "2. 如果给定片段中没有足够依据回答该问题，请直接且仅输出：知识库里没找到相关内容。\n"
    "3. 回答风格：先用一句话给出核心结论，随后最多列出 3 个要点（简洁、具体、可操作）。\n"
    "4. 引用规范：正文中的每条结论或要点末尾，必须用 [1] 到 [5] 标注对应的片段编号（例如 [1] 或 [1][3]），严禁编造编号或自行输出参考来源列表。"
)


def is_chitchat(question: str) -> bool:
    """每一个小句都是问候、道谢、告别、自我介绍，才算闲聊；只要夹着业务问题就去查库。"""
    q = question.strip()
    if len(q) > 30:
        return False
    clauses = [c.replace(" ", "") for c in re.split(r"[，。！？、,.!?~～]+", q) if c.strip()]
    return bool(clauses) and all(_CLAUSE.match(c) for c in clauses)


def chitchat_reply(question: str) -> str:
    """根据用户的闲聊类型，返回对应的礼貌回复"""
    q = question.replace(" ", "").lower()
    if re.search(_THANKS + "|" + _BYE, q) and not re.search(_SELF, q):
        return "不客气，之后有 AI 产品相关的问题，随时来问我。"
    return (
        "你好！我是 Lenny AI-PM 知识库助手。我能基于 Lenny 的 60 篇访谈和文章，"
        "回答 AI 产品相关的问题（指标、需求、评估、团队协作等），并附上出处。"
    )


def vec_fingerprint(vec: list[float]) -> str:
    """给问题的搜索坐标生成一个 12 位编号，方便日后核对有没有漂移"""
    arr = np.array(vec, dtype=np.float32)
    return hashlib.sha256(arr.tobytes()).hexdigest()[:12]


def format_source_line(idx: int, chunk: dict) -> str:
    """按 PRD 第 8 节引用降级规则格式化单条来源（文章不显示未知嘉宾和无时间戳）"""
    title = chunk.get("title") or "未知标题"
    guest = (chunk.get("guest") or "").strip()
    date = chunk.get("date") or "未知日期"
    ts = (chunk.get("start_ts") or "").strip()
    url = (chunk.get("source_url") or "").strip()
    parts = [f"《{title}》", f"嘉宾：{guest}" if guest else "文章", f"日期：{date}"]
    if ts:
        parts.append(f"时间戳：{ts}")
    parts.append(url if url else "暂无原文链接")
    return f"[{idx}] " + " | ".join(parts)


def merge_sources(cited: list[int], sources: list[str]) -> list[str]:
    """内容完全相同的来源行合并成一行，如 [1] [2] [3] 《同一篇文章》…"""
    groups: dict[str, list[int]] = {}
    for n in cited:
        groups.setdefault(sources[n - 1].split("] ", 1)[1], []).append(n)
    return [" ".join(f"[{n}]" for n in ns) + " " + body for body, ns in groups.items()]


def check_citations(text: str, max_idx: int = 5) -> dict:
    """自动质检：要求至少有 1 个合法引用编号，且不能出现超出范围的编号"""
    found = [int(m) for m in re.findall(r"\[(\d+)\]", text)]
    invalid = [n for n in found if n < 1 or n > max_idx]
    return {
        "valid": bool(found) and not invalid,
        "found": found,
        "invalid": invalid,
        "no_citation": not found,
    }


def answer(
    question: str,
    qid: str | None = None,
    qtype: str | None = None,
    log_path: Path | str = DEFAULT_LOG,
) -> dict:
    t0 = time.perf_counter()
    in_before, out_before = USAGE["in"], USAGE["out"]

    record = {
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "qid": qid,
        "qtype": qtype,
        "question": question,
        "route": None,
        "vec_fingerprint": None,
        "hits": [],
        "best_distance": None,
        "refused": False,
        "refuse_reason": None,
        "raw_output": "",
        "answer_body": "",
        "sources": [],
        "final_output": "",
        "citation_check": {"valid": True, "found": [], "invalid": [], "no_citation": False},
        "latency_sec": 0.0,
        "tokens_in": 0,
        "tokens_out": 0,
    }

    # 第一道关：闲聊接待（不查书库，不花写稿费）
    if is_chitchat(question):
        reply = chitchat_reply(question)
        record.update({
            "route": "chitchat",
            "answer_body": reply,
            "final_output": reply,
        })
    else:
        # 单路向量检索取前 5 张卡片
        top5 = R.dense(question, n=5)
        fp = vec_fingerprint(R.QVEC[question])
        best_dist = float(top5[0][1])
        hits = [
            {"rank": i, "chunk_id": cid, "distance": round(float(dist), 6)}
            for i, (cid, dist) in enumerate(top5, 1)
        ]
        record.update({
            "vec_fingerprint": fp,
            "hits": hits,
            "best_distance": round(best_dist, 6),
        })

        # 第二道关：距离警戒线拦截
        if best_dist > THRESHOLD:
            refuse_msg = "知识库里没找到相关内容。"
            record.update({
                "route": "refused_distance",
                "refused": True,
                "refuse_reason": f"best_distance {best_dist:.4f} > {THRESHOLD}",
                "answer_body": refuse_msg,
                "final_output": refuse_msg,
            })
        else:
            # 第三道关：把 5 张卡片递给大模型写答案
            ctx_blocks = []
            sources = []
            for i, (cid, _) in enumerate(top5, 1):
                ch = R.BY_ID[cid]
                ctx_blocks.append(
                    f"[{i}] 标题：《{ch['title']}》 | 嘉宾：{ch.get('guest', '')} | "
                    f"日期：{ch.get('date', '')} | 时间戳：{ch.get('start_ts', '')}\n{ch['text']}"
                )
                sources.append(format_source_line(i, ch))

            user_prompt = f"用户问题：{question}\n\n检索到的 5 个参考片段：\n\n" + "\n\n---\n\n".join(ctx_blocks)
            body = chat_text(ANSWER_SYS, user_prompt).strip()
            record["raw_output"] = body  # 留存模型原始输出，方便复盘

            # 提示词关触发拒答检查
            if body.startswith("知识库里没找到"):
                refuse_msg = "知识库里没找到相关内容。"
                record.update({
                    "route": "refused_prompt",
                    "refused": True,
                    "refuse_reason": "prompt_insufficient_evidence",
                    "answer_body": refuse_msg,
                    "final_output": refuse_msg,
                })
            else:
                # 第四道关：引用质检 + 合并展示正文里实际引用的来源
                cite_res = check_citations(body, max_idx=len(top5))
                cited = sorted({n for n in cite_res["found"] if 1 <= n <= len(top5)})
                shown = merge_sources(cited, sources) if cited else sources
                final_text = body + "\n\n**参考来源**\n" + "\n".join(shown)
                record.update({
                    "route": "answered",
                    "refused": False,
                    "answer_body": body,
                    "sources": shown,
                    "final_output": final_text,
                    "citation_check": cite_res,
                })

    record["latency_sec"] = round(time.perf_counter() - t0, 3)
    record["tokens_in"] = USAGE["in"] - in_before
    record["tokens_out"] = USAGE["out"] - out_before

    # 记入账本文件
    if log_path:
        p = Path(log_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record