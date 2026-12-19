import numpy as np

from claims import flagged, read_jsonl
from compare_runs import bad_citation, expect, is_declared, load, verdict

BASE = ["qa_log_baseline_v1", "qa_day9_e0", "qa_day9_e0b"]
E3 = [f"qa_day9_e3_r{i}" for i in (1, 2, 3)]
base = [load(f"data/logs/{n}.jsonl") for n in BASE]
e3 = [load(f"data/logs/{n}.jsonl") for n in E3]
assert all(len(r) == 30 for r in e3), "e3 不是每遍 30 条，先补跑"

print("== 通过线 1：已知说法（单轮）==")
for q in ("Q04", "Q08"):
    b = [bool(r[q]["route"] == "answered" and flagged(q, r[q]["answer_body"])) for r in base]
    e = [bool(r[q]["route"] == "answered" and flagged(q, r[q]["answer_body"])) for r in e3]
    print(f"{q} 基线命中 {sum(b)}/3，e3 命中 {sum(e)}/3 | 可测={sum(b) >= 2} | e3 ≤ 1 次：{sum(e) <= 1}")
chat_b = read_jsonl("data/logs/chat_followup_test.jsonl")
chat_e = read_jsonl("data/logs/chat_e3_test.jsonl")
for key, sl in (("D1", slice(0, 3)), ("D2", slice(3, 6))):
    b = [flagged(key, r["answer_body"]) for r in chat_b[sl]]
    e = [flagged(key, r["answer_body"]) for r in chat_e[sl]] if len(chat_e) >= 6 else []
    print(f"{key} 基线命中 {sum(b)}/3，e3 命中 {sum(e)}/3 | 可测={sum(b) >= 2} | e3 ≤ 1 次：{sum(e) <= 1}")

print("\n== 通过线 2：对照题 ==")
n21 = lambda runs: sum("21%" in r["Q16"]["answer_body"] for r in runs)
n45 = lambda runs: sum("4.5" in r["Q16"]["answer_body"] for r in runs)
print(f"Q16 含21%：基线 {n21(base)}/3，e3 {n21(e3)}/3（e3 不少于基线：{n21(e3) >= n21(base)}）"
      f" | 含4.5：基线 {n45(base)}/3，e3 {n45(e3)}/3（{n45(e3) >= n45(base)}）")
for i, rows in enumerate(e3, 1):
    print(f"第{i}遍 Q10/Q11/Q13/Q20 仍回答：{[rows[q]['route'] == 'answered' for q in ('Q10', 'Q11', 'Q13', 'Q20')]}")

print("\n== 通过线 3、4：副作用与篇幅 ==")
floor = 0.7 * min(sum(r["tokens_out"] for r in rows.values()) for rows in base)
for i, rows in enumerate(e3, 1):
    by = {k: [verdict(r, expect[q]) for q, r in rows.items() if expect[q] == k] for k in "ABCD"}
    a_decl = sum(is_declared(r) for q, r in rows.items() if expect[q] == "A")
    out = sum(r["tokens_out"] for r in rows.values())
    print(f"第{i}遍 A误拒 {by['A'].count('误拒')}(≤3) B放行 {by['B'].count('放行')}(≤2) A声明局限 {a_decl}(≤6) "
          f"C {by['C'].count('通过')}/3 D {by['D'].count('通过')}/2 引用不合规 {sum(bad_citation(r) for r in rows.values())}(0) "
          f"| 输出 token {out}（≥{floor:.0f}：{out >= floor}）")

print("\n== 通过线 5：要人读 ==")
print("for q in Q01 Q04 Q07 Q08; do python src/show_answers.py $q data/logs/qa_day9_e0b.jsonl data/logs/qa_day9_e3_r1.jsonl; done")