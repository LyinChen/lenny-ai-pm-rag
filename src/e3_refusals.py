from compare_runs import expect, load

base = [load(f"data/logs/{n}.jsonl") for n in ["qa_log_baseline_v1", "qa_day9_e0", "qa_day9_e0b"]]
e3 = [load(f"data/logs/qa_day9_e3_r{i}.jsonl") for i in (1, 2, 3)]
A = [q for q in sorted(base[0]) if expect[q] == "A"]
ref = lambda rows: [q for q in A if rows[q]["route"].startswith("refused")]
print("基线三遍 A档被拒:", [ref(r) for r in base])
print("e3 三遍 A档被拒:", [ref(r) for r in e3])
seen = set().union(*[set(ref(r)) for r in base])
for i, r in enumerate(e3, 1):
    print(f"e3 第{i}遍 新增被拒（基线三遍从没拒过）:", [q for q in ref(r) if q not in seen])
print("e3 三遍都拒:", sorted(set(ref(e3[0])) & set(ref(e3[1])) & set(ref(e3[2]))))