import answer as A
import chat
import retrieval as R

stub = {"route": "refused_prompt", "refused": True, "final_output": "知识库里没找到相关内容。",
        "answer_body": "知识库里没找到相关内容。", "best_distance": 0.3, "hits": [], "sources": [],
        "latency_sec": 0, "tokens_in": 0, "tokens_out": 0,
        "citation_check": {"valid": True, "found": [], "invalid": []}}
seen = {}


def fake(q, **kw):
    seen["exclude"] = set(R.EXCLUDE)
    return dict(stub)


A.answer = fake
chat.condense = lambda h, q: q
H = [{"q": "x", "a": "y", "hit_ids": ["a-1", "b-2"]}]
r1 = chat.ask("能举个例子吗？", H, log_path=None)
ok1 = r1["final_output"] == chat.NO_MORE and seen["exclude"] == {"a-1", "b-2"} and R.EXCLUDE == set()
r2 = chat.ask("为什么？", H, log_path=None)
ok2 = r2["final_output"] == "知识库里没找到相关内容。" and seen["exclude"] == set()
print("要展开且没有更多 → 友好提示，且排除后已清空", "✅" if ok1 else "❌")
print("不是要展开 → 保持原来的拒答文字，不排除", "✅" if ok2 else "❌")