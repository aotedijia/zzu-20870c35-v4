# SUBMISSION — Audience- & Time-Budgeted Academic Presentation Organizer (`academic-talk-organizer`)

## 1. 好任务（Problem & Motivation）

同一份科研成果在组会、国际会议短报告、学位答辩、基金评审和跨学科交流中，听众先验知识、时长约束、关注焦点与追问压力截然不同。基础 Agent 在组织学术汇报时普遍出现五类高频失真：
- 按论文目录逐节把摘要与 Results 整段粘进幻灯片，缺乏面向特定听众与目标的取舍逻辑；
- 页数与讲述时长严重脱节（如 5 分钟报告塞进 16 页，或一页备注写满 500 字却只分配 30 秒）；
- 主张措辞超出源材料证据强度（将相关性或模拟结果夸大为“彻底证明/普适最优”），且数字/图号与源材料错位；
- 忽视模板母版、配色、字体与页脚约束，且未核验导出 PDF/PNG 的实际渲染质量；
- 缺少系统化的 Q&A 追问预判与答问备用页（Backup Slides），现场被追问机制、对照或局限时毫无准备。

## 2. 好作品（Skill Architecture, Usage & Applicability）

本作品交付一个独立可运行、纯 UTF-8 文本、零二进制的 Agent Skill（入口 [SKILL.md](SKILL.md)，脚本位于 `scripts/`，听众配速矩阵与规范位于 `references/`），将学术汇报内容组织闭环拆解为五个可复核阶段：
1. **环境与模板画像**（`env_and_input_probe.py`、`inspect_pptx_template.py`）：提取目标 `.pptx` 的 Slide Master、Layouts、占位符几何、`a:clrScheme`、`a:fontScheme` 与页脚安全区。
2. **源材料证据抽取**（`extract_paper_assets.py`）：从 PDF/MD/CSV 抽取全文、章节标题、图注、结构化表格与 ≥200 DPI 原图裁切，作为一切论断的唯一事实锚点。
3. **听众-时长数学配速器**（`plan_talk_pacing.py`）：依据指定听众类型（`group_meeting` / `peer_conference` / `thesis_defense` / `grant_review` / `interdisciplinary`）、报告目标与时长（如 5/10/15/20 分钟），确定性计算各板块时间占比、主讲页数预算、单页语速字数上限、术语解释深度及重点防质疑维度，输出 `pacing_plan.json`。
4. **内容取舍校验与夸大越界拦截**（`validate_talk_plan.py`）：对 `talk_plan.json` 同步校验：（a）主讲页累计时长与目标时长误差（≤ ±12%）、（b）单页备注字数与配速匹配度、（c）数字/图号与源材料一致性、（d）证据强度（`direct_quantitative` / `ablation_or_control` / `mechanistic_inference` / `limitation_boundary`）与夸大措辞检测（`overclaim_warnings`）、（e）机制/数据/对照/局限四维 Q&A 覆盖度，以及可复核的取舍记录 `selection_triage_log.json`。
5. **模板保真建稿（主讲页+备用页）与 15 项审计**（`build_deck.py`、`edit_pptx.py`、`render_and_audit_pptx.py`、`build_result_json.py`）：在真实目标模板上生成含主讲页与可选 Q&A Backup 分节页的可编辑 `.pptx`（备注内嵌逐页配速时间戳、过渡语、口头强调与 Q&A 备答），导出 `slide_evidence_map.json`、`selection_triage_log.json`、`qa_defense_pack.json`，经 LibreOffice 渲染与 15 项审计（含 `pacing_and_qa_closure`）汇总为契约校验的 `result.json`。

- **适用条件**：从已有科研论文、实验记录或初始 `.pptx` 出发，按给定听众、时长、页数与目标模板组织可上台讲解的学术演示文稿、讲稿备注、取舍记录与 Q&A 备答包。
- **能力边界**：不替代研究者开展文献综述、不伪造或重算底层统计检验、不编造源材料中不存在的实验图像或对照数据。

## 3. 好效果（Verification & Comparative Evidence）

- **公平对照原则**：正式 3 案例 × 3 次重复的 Baseline Agent vs. Skill Agent 评分由 Harbor 平台在固定案例上统一运行产出，本提交不含任何预制答案或编造基准分数。
- **确定性增益机制**：通过 `plan_talk_pacing.py` 数学配速矩阵、`selection_triage_log.json` 透明取舍记录、`validate_talk_plan.py` 数值与夸大越界守卫及 `qa_defense_pack.json` 四维备答，确保相同源材料在不同听众与时长约束下均能输出节奏紧凑、论断克制、证据可查且可直接上台的演示交付包。
- **本地自动化自测**：`tests/run_self_test.py` 在临时沙箱动态合成自定义机构模板与真实图件，端到端实测同一篇合成论文在「5 分钟基金评审 (`grant_review`)」与「15 分钟组会深挖 (`group_meeting`)」两种听众/时长配置下的差异化配速规划、主讲页+备用页生成、夸大措辞与超时负例拦截、原地编修及 15 项审计全部 PASS。
