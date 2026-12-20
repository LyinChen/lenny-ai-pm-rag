"""Day 12：聊天页。只做展示，回答逻辑在 chat.ask / answer.py。
运行（仓库根目录，先激活 .venv）：streamlit run src/app.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)                      # data/、chroma_db/ 都是相对路径，先切到仓库根目录再导入

import streamlit as st  # noqa: E402

import chat  # noqa: E402

NOTICE = "回答基于资料片段整理，可能有过度概括，请对照来源核对。"
EXAMPLES = [
    "Duolingo 当年是怎么把用户增长重新做起来的？",
    "老板想看个 AI 功能的 demo，我没有研发资源，怎么自己快速做出来？",
    "AI 功能要一开始就让它全自动，还是先让人把关再逐步放开？",
    "产品经理日常工作里，怎么用 AI 提高效率？",
]

st.set_page_config(page_title="Lenny AI-PM 知识库问答", page_icon="💬")
st.title("AI 产品经理知识库问答")
st.caption("基于 Lenny's Newsletter 与 Podcast 的 60 篇资料，中文提问、英文资料、附出处。")
st.info(NOTICE)

if "msgs" not in st.session_state:
    st.session_state.msgs = []      # 页面上显示的对话
    st.session_state.history = []   # 给 chat.ask 的上一轮：[{"q","a","hit_ids"}]

with st.sidebar:
    if st.button("新对话", use_container_width=True):
        st.session_state.msgs, st.session_state.history = [], []
        st.rerun()
    st.markdown("**可以这样问**")
    for i, ex in enumerate(EXAMPLES):
        if st.button(ex, key=f"ex{i}", use_container_width=True):
            st.session_state.pending = ex

for m in st.session_state.msgs:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("note"):
            st.caption(m["note"])
        if m.get("debug"):
            with st.expander("调试信息"):
                st.json(m["debug"])

pending = st.session_state.pop("pending", None)
prompt = st.chat_input("输入你的问题…") or pending
if prompt:
    st.session_state.msgs.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        if chat.A.is_chitchat(prompt):
            rec = chat.ask(prompt, st.session_state.history, log_path="data/logs/chat_log_app.jsonl")
        else:
            with st.spinner("正在检索资料并整理回答，通常需要 10–20 秒…"):
                rec = chat.ask(prompt, st.session_state.history, log_path="data/logs/chat_log_app.jsonl")
        route = rec["route"]
        text = rec["final_output"]
        st.markdown(text)
        note = NOTICE if route == "answered" else (
            "可以换个更具体的问法，或用资料里常见的说法（如 evals）再问一次。" if route.startswith("refused") else "")
        if note:
            st.caption(note)
        debug = {"路径": route, "改写后的问题": rec["standalone"], "排除的块数": rec["excluded"],
                 "最近距离": rec["best_distance"], "总耗时(秒)": rec["latency_total_sec"],
                 "token(输入/输出)": [rec["tokens_in_total"], rec["tokens_out_total"]], "错误": rec["error"]}
        with st.expander("调试信息"):
            st.json(debug)
    st.session_state.msgs.append({"role": "assistant", "content": text, "note": note, "debug": debug})
    if route == "answered":         # 只有真正回答了，才更新追问用的上文
        st.session_state.history = [{"q": prompt, "a": rec["answer_body"],
                                     "hit_ids": [h["chunk_id"] for h in rec["hits"]]}]