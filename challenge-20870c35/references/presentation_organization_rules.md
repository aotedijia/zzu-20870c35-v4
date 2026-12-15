# Evidence-Based Academic Presentation Organization Rules

## 1. Goal-First & Audience-Driven Organization (Never Copy Paper TOC)
Before drafting any slide, lock four explicit parameters via `plan_talk_pacing.py`:
1. **Presentation Goal**: State the single verifiable outcome of the talk (e.g., persuade grant reviewers of feasibility; align collaborators on experimental bottlenecks; defend thesis novelty boundaries).
2. **Audience Profile**: Select `group_meeting`, `peer_conference`, `thesis_defense`, `grant_review`, or `interdisciplinary` to govern background proportion, jargon definitions, and evidence depth.
3. **Time Budget & Main vs. Backup Split**: Main slides (`deck_tier: "main"`) must sum to `duration_minutes * 60` within ±15%. Supporting tables, extra ablations, and mathematical derivations move to `deck_tier: "backup"` (excluded from main talk clock) and are logged explicitly in `selection_triage_log.json` (`kept_main`, `moved_backup`, `omitted`, with rationale).
4. **Speaking-Rate Calibration**: Every main slide's `allocated_seconds` determines a realistic speaker-notes budget (~130 words/min EN or ~225 chars/min ZH) so presenters never run out of time or read dense paragraphs.

## 2. Claim-Evidence Strength Calibration (Zero Overclaiming)
Every content slide must carry:
- **One Unique Claim** (`claim`) + **Explicit Evidence Strength** (`evidence_strength`: `direct_quantitative`, `ablation_or_control`, `mechanistic_inference`, `contextual_background`, or `limitation_boundary`).
- **Source Traceability (`source_refs`)**: Exact filename, page/section, and figure/table ID from `/input`.
- **Overclaim Discipline**: Never use absolute language (`"proves conclusively"`, `"guarantees"`, `"彻底解决"`) when the source only shows emulation, correlation, single-dataset gains, or bounded conditions.

## 3. Systematic 4-Axis Q&A Defense Preparation
Every presentation must prepare a structured `qa_defense_pack` covering up to four reviewer skepticism axes:
1. `mechanism` — Why does the method work / what physical or algorithmic assumption holds?
2. `data_stats` — Sample size (`n`), variance/error bars, statistical significance, or measurement noise.
3. `baselines` — Fairness of baseline comparisons, compute/hardware parity, or missing SOTA baselines.
4. `limitations_scope` — Failure modes, out-of-distribution boundaries, and unvalidated future work.

Each Q&A entry links to a concrete slide number (or backup slide number), a concise spoken defense consistent with on-slide claims, and its exact source anchor.

## 4. Template Fidelity & Rendered Preview Verification
Always inherit the supplied `.pptx` template's Slide Master, Layouts, `a:clrScheme`, `a:fontScheme` (+ CJK `<a:ea>` fallback), WCAG contrast headers, and footer safe zones, and verify exported PDF/PNG rendering + pacing closure via `render_and_audit_pptx.py --template <template.pptx> --evidence-map <slide_evidence_map.json> --qa-pack <qa_defense_pack.json> --triage-log <selection_triage_log.json>`.
