from answer import answer
from eval_retrieval import load_questions

PICK = ["Q16", "Q01", "Q21", "Q26", "Q29", "Q30"]  # 稳检索、弱检索、半相关、无关、两道闲聊
qs = {q["id"]: q for q in load_questions()}

for qid in PICK:
    q = qs[qid]
    print("=" * 60)
    print(f"[{qid}] ({q['type']}) {q['q']}")
    r = answer(q["q"], qid=qid, qtype=q["type"], log_path="data/logs/day7_smoke.jsonl")
    print(
        f"路径 {r['route']} | 最近距离 {r['best_distance']} | 拒答 {r['refused']} | "
        f"引用检查 {r['citation_check']} | {r['latency_sec']} 秒 | "
        f"token 输入 {r['tokens_in']} 输出 {r['tokens_out']}"
    )
    print("-" * 60)
    print(r["final_output"])