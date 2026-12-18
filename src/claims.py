import json
import re

CLAIMS = {
    "Q04": r"第一步.{0,20}(评估|evals)|(评估|evals).{0,20}第一步|更能应对|(替代|代替)\s*PRD",
    "Q08": r"法律|财务",
    "D1": r"(连续|streak).{0,60}(3\s*倍|三倍)|社交竞争|旨在|关键手段",
}


def flagged(key, text):
    if key == "D2":      # "提出异议"和"自主"同时出现，就是上次那种套用
        return bool(re.search(r"异议|反驳|push ?back", text)) and "自主" in text
    return bool(re.search(CLAIMS[key], text))


def read_jsonl(path):
    out = []
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line:
                out.append(json.loads(line))
    except FileNotFoundError:
        pass
    return out