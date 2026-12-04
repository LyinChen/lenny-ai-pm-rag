import retrieval as R

cid = "boris-cherny-0045"
variants = {
    "题单原文": "做 AI 功能，是该自己训练模型，还是直接调用现成的大模型？",
    "多一个空格": "做 AI 功能，是该自己训练模型，还是直接调用现成的大 模型？",
    "去掉标点": "做 AI 功能是该自己训练模型还是直接调用现成的大模型",
    "换说法": "做 AI 产品，应该自己训练模型还是调用现成的大模型 API",
}
for name, q in variants.items():
    ids = [c for c, _ in R.dense(q, 200)]
    print(f"{name:8s} | Boris 位次: {ids.index(cid) + 1 if cid in ids else 'None(前200外)'}")