# Lenny AI-PM RAG

给初级产品经理用的「AI 产品」问答知识库：中文提问，检索 Lenny's Podcast / Newsletter 的英文访谈稿，
用中文回答，并附来源（标题 + 嘉宾 + 日期 + 时间戳）。

不做"又一个知识库"，而是做一个**会自己判断"要不要查资料"的助手**（Agentic RAG）——
检索只是 Agent 手里的一个工具，不是产品本身。

当前实现（Day 8）：单轮先用固定流程——闲聊分流 → 距离拒答 → 取前 5 块生成 → 引用检查。
实测下来，单轮里"让模型自己决定要不要检索"没有带来额外收益，所以暂不接 Agent 决策；
Day 9 先做检索侧的单变量实验（实验 0/1/2），**多轮追问 + 工具调用失败自动回退**排在 Day 10。

## 进度（Day 1–8）

| 环节 | 状态 |
|---|---|
| 需求与边界规则（PRD） | ✅ 库内作答 / 库外明确拒答 / 闲聊不检索 |
| 数据勘察（60 篇全量） | ✅ 规模、字段覆盖、链接覆盖 |
| 清洗 + 切块 | ✅ 2,806 个带元数据的块，清洗可审计 |
| 向量索引 | ✅ bge-m3（1024 维）+ Chroma，余弦距离 |
| 检索（MVP） | ✅ 中文原问题单路向量检索，Day 8 起改为精确检索（不再走 Chroma 近似） |
| 提问改写 / BM25 / RRF | ⚠️ 已实现并评测过，**不启用**（见 `docs/day5-summary.md`） |
| 精排（rerank） | ⚠️ 已实现并做过零评审体检，**Day 7 不接**（触发条件见 `docs/devlog/day-06.md`） |
| 检索稳定性 | ⚠️ 近似检索会间歇漏块：同一进程内一致，换进程会翻转（10 个进程 4 次查到、6 次查不到，见 `data/logs/ann_flip.txt`）；**成因未明**，已改精确检索绕开 |
| 回答生成（Day 7 单轮固定流程） | ✅ 闲聊分流 → 距离拒答 → 取前 5 块生成 → 引用检查；6 题试跑 6/6 走对路线 |
| 30 题基线（Day 8） | ✅ Baseline v1：行为通过 25/30，构成、归因与局限见 `docs/day8-results.md` |
| 工具调用（模型自己决定要不要查库） | ⚠️ 实测不稳（同一题两次跑结果不同），**未启用**，作 Day 10 目标 |
| 界面 | ⬜ 未做 |

现状一句话：**检索 + 引用 + 拒答，单轮链路已通、30 题基线已立（行为通过 25/30）；多轮追问与工具调用降级仍在开发，界面还没做。**

## 关键数字（截至 Day 8）

- 数据：60 篇（50 播客 + 10 newsletter），原始统计 866,202 词，清洗前正文 863,301 词（两个口径差 2,901 词）
- token：**估算，非账单实测**。按 1.57 token/词反推，清洗前约 136 万、清洗后约 128 万；早期"词数÷0.75"的 115 万口径已废弃
- 清洗：863,301 → 816,864 词（-5.4%）；其中赞助商口播 5 家 28 段 4,149 词，其余为转写噪音与文末推广
- 切块：2,806 块，中位 315 词（70–398），目标 300 / 上限 375 / 重叠 ≤80
- 无原文链接：767 块，占 27.3%（引用降级为"标题 + 嘉宾 + 日期 + 时间戳"）
- 检索（Day 5，A 版＝原问题单路向量）：Hit@5 60%（20 道库内题，块级口径、v2 标准），距 80% 目标差 20 个百分点；v2 标准未做人工抽检，此数字只作内部参考
- 精排（Day 6）：池 20 位移体检，15/20 已知相关块保住、6/10 已知无关块被清出；但新进前 5 的 46 个块未评，"新块更好"未证明。每题约 9,500 token、0.48 秒
- 进池率（Day 6，8 个已知好块）：池 20 = 5/8、30 = 5/8、50 = 6/8、100 = 7/8（8 个块为看过排名后挑选，有选择偏差，只作体检）
- 稳定性（Day 6）：同题重算 8 次、同一向量查库 5 次，位次稳定在第 5–6 名（余弦最小 0.999959）；"100 名外"的成因未明（Day 8 复现为"换进程会翻转"，见 `data/logs/ann_flip.txt`），已改精确检索绕开
- 问答（Day 7）：6 题试跑全通；输入 7,478 / 输出 409 token；纯检索与距离拒答约 0.3 秒，生成 10.6–21.5 秒（超过 PRD 的 <10 秒目标）
- 30 题基线（Day 8，Baseline v1）：路径 19 回答 / 6 提示词拒答 / 3 距离拒答 / 2 闲聊；行为通过 25/30（A 档 20 题误拒 3：Q02、Q06、Q19；B 档 5 题放行 2：Q23、Q25）
- 基线耗时与用量（Day 8）：中位 11.2 秒、90 分位 18.5 秒；输入 63,712 / 输出 3,658 token；25 道调用模型的题里 19 道超过 10 秒

## 已知问题（下一步要解决的）

1. **检索准度不够**：Hit@5 60%，距 80% 差 20 个百分点；Q01 / Q07 / Q08 / Q14 / Q19 五道题在所有方案下都没有"能直接用的块"。
2. **半相关挡不住**：Q21–Q25 的最近距离（0.386–0.440）与库内题（0.299–0.414）重叠，光靠 0.47 阈值拒不了，需要第二道判断。该阈值仅基于 28 个样本，是临时值。
3. **引用体验不齐**：27.3% 的块没有原文链接，只能降级到"标题 + 嘉宾 + 日期 + 时间戳"，不能拼链接。
4. **近似检索间歇漏块，成因未明**：现象是"同一进程内连查一致，换进程结果翻转"——10 个独立进程 4 次在前 20 里查到好块、6 次完全查不到（`data/logs/ann_flip.txt`）；重建索引、改线程数都试过，无效（临时进程，输出未保存）。已改精确检索绕开，成因不再追。
5. **生成耗时超目标**：Day 7 试跑里 `Q01` 10.6 秒、`Q16` 21.5 秒，超过 PRD 的 `<10 秒`；纯检索与距离拒答只要约 0.3 秒，瓶颈在生成。
6. **工具调用不稳**：同一道天气题，一次跑出"2 次调用 / 1 次不调用"，另一次 3 次全不调用，都不编天气但行为不固定；所以不启用，Day 10 接的时候必须带"出错自动回退固定流程"。

## 目录

```
docs/
  PRD.md                      需求定义、边界规则、验收指标
  data-profile.md             数据画像（全量核查）
  cleaning-report.md          清洗 + 切块报告（脚本自动生成）
  eval-questions.md           30 道评测题单（A/B/C/D 期望行为）
  day5-summary.md             Day 5 评测口径、结论与决定
  day5-results-v1.md / v2.md  两轮评测结果（口径不同，不可直接比）
  day6-results.md             Day 6 精排位移体检（零评审；Day 8 已在顶部加更正块，保留为历史）
  day8-results.md             Day 8 30 题基线（Baseline v1）：路径分布、分档、归因、局限
  devlog/day-01~08.md         每日开发日志
src/
  explore_data.py             数据勘察
  check_fields.py             字段覆盖核查
  check_links.py              链接覆盖核查
  prepare_data.py             清洗 + 切块（含广告识别）
  validate_chunks.py          质量校验（规则一改就整跑）
  build_index.py              bge-m3 向量化入库 Chroma（断点续跑）
  retrieval.py                检索（精确检索 dense / 近似 dense_ann 保留 / 改写+BM25+RRF）
  rerank.py                   精排打分（Day 7 备选，不接主线）
  pool_rate.py                进池率（只查向量，不花钱）
  rank_check.py               位移体检（零评审，写 docs/day9-rerank-exact.md，不再覆盖 Day 6）
  check_exact_dense.py        精确检索与旧记录对照（前 5 是否变、距离差多少）
  check_jitter.py             稳定性探针（8 次重算 + 5 次同向量）
  check_rank_consistency.py   位次口径对照（前 100 / 前 300）
  debug_steps.py              四步对照，排除 import / 缓存 / 探针
  debug_q19.py                Q19 专项排查
  eval_retrieval.py           评测 + 生成抽检材料（写 docs/eval-retrieval-latest.md、judge-spotcheck-latest.md）
  llm.py                      模型调用封装（chat_json / chat_text）
  answer.py                   Day 7 单轮问答主流程（分流 / 拒答 / 生成 / 引用检查 / 记账）
  run_batch.py                批量跑 30 题：每题容错、已跑过的跳过、可中断重跑（不改 answer.py）
  day7_smoke.py               Day 7 六道代表题试跑
  check_claims.py             免费关键词核查（防瞎编）
  toolcall_test.py / toolcall_diag.py / weather_peek.py  工具调用稳定性测试与诊断
  diagnostics/                一次性排查与探针（含 check_ann*.py 位次对照、probe_ann_flip.py 漏块探针）
```

`data/`、`chroma_db/`、`.env` 均不入库；`docs/judge-spotcheck.md`、`docs/judge-spotcheck-latest.md`、
`docs/retrieval-check-day4.md` 含访谈原文片段，同样不入库，由脚本本地再生成。

## 数据来源与版权

免费 starter pack，来自
[LennysNewsletter/lennys-newsletterpodcastdata](https://github.com/LennysNewsletter/lennys-newsletterpodcastdata)：
10 篇 newsletter + 50 期播客转写稿，纯 markdown。
完整版（373 篇 newsletter / 322 期播客）见 [lennysdata.com](https://www.lennysdata.com)。

本仓库**不转存原数据**：`data/raw` 是原仓库的克隆，已在 `.gitignore` 中排除；
需要复现时自行 clone，用法见原仓库 README。

## 复现

```bash
# 1. 环境（Python 3.11+，本地用的是 3.13）
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. 密钥
echo 'SILICONFLOW_API_KEY=sk-xxx' > .env

# 3. 原始数据
git clone https://github.com/LennysNewsletter/lennys-newsletterpodcastdata.git data/raw

# 4. 清洗 + 切块 → data/processed/chunks.jsonl、docs/cleaning-report.md
python src/prepare_data.py
python src/validate_chunks.py

# 5. 建库 → chroma_db/（约 256 万 token，可中断后重跑）
python src/build_index.py

# 6. 评测（会产生 API 费用，约 10 万 token / 一轮；输出写 docs/eval-retrieval-latest.md）
python src/eval_retrieval.py

# 7. 问答批量（Day 8 起；每题容错、可中断重跑）
PYTHONPATH=src python src/run_batch.py data/logs/qa_log.jsonl

# 8. 检索体检（Day 6/9；不花钱、不调评审）
python src/pool_rate.py                             # 8 个已知好块的位次与进池率
python src/check_jitter.py Q19 boris-cherny-0045    # 稳定性：8 次重算 + 5 次同向量
python src/rank_check.py                            # 位移体检（写 docs/day9-rerank-exact.md）
```

**所有命令都在仓库根目录执行**——`chroma_db` 是相对路径，在 `src/` 里跑会报 `collection does not exist`。

模型：对话 `deepseek-ai/DeepSeek-V3.2`，向量 `BAAI/bge-m3`（1024 维），精排 `BAAI/bge-reranker-v2-m3`，均走硅基流动。

## 评测口径（重要）

Day 5 跑过两套"相关"标准，数字**不可混用**：

| | v1 | v2 |
|---|---|---|
| 标准 | 段落能直接回答问题 | 入门 PM 读完能拿到可直接用的做法或明确结论 |
| Hit@5（A→B） | 60% → 60% | 60% → 50% |
| 严格 P@5 | 22% → 21% | 20% → 20% |
| MRR | 0.44 → 0.42 | 0.43 → 0.34 |

- A = 中文原问题 + 向量检索；B = 改写 3 个英文问法 + 向量 + BM25 + RRF
- 结论：B 没赢，且一次改了三个变量无法归因 → MVP 回到 A
- 没有标注口径的块级数字只作内部参考，不对外引用；验收以回答级行为通过率为准
