from claims import flagged, read_jsonl

GROUPS = {
    "基线（同检索同提示词）": ["qa_log_baseline_v1", "qa_day9_e0", "qa_day9_e0b"],
    "e2（换了检索）": ["qa_day9_e2_r1", "qa_day9_e2_r2", "qa_day9_e2_r3"],
    "e1（声明局限提示词）": ["qa_day9_e1_r1", "qa_day9_e1_r2", "qa_day9_e1_r3"],
}
for g, names in GROUPS.items():
    for qid in ("Q04", "Q08"):
        hit = []
        for n in names:
            rows = {r["qid"]: r for r in read_jsonl(f"data/logs/{n}.jsonl")}
            r = rows.get(qid)
            hit.append(bool(r and r["route"] == "answered" and flagged(qid, r["answer_body"])))
        print(f"{g} | {qid} | 命中 {sum(hit)}/3 {hit}")

chat = read_jsonl("data/logs/chat_followup_test.jsonl")
for key, rows in (("D1", chat[0:3]), ("D2", chat[3:6])):
    hit = [flagged(key, r["answer_body"]) for r in rows]
    print(f"追问测试 | {key} | 命中 {sum(hit)}/3 {hit}")