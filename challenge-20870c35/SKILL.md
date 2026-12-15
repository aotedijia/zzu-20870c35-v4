---
name: academic-talk-organizer
description: Organize scientific papers and research materials into audience- and time-budgeted academic presentations (.pptx) with explicit presentation goals, mathematical per-slide pacing, main-deck vs. backup-slide triage logs, claim-evidence strength calibration, overclaim & numeric-fidelity guards, 4-axis Q&A defense packs, true template inheritance, LibreOffice PDF/PNG rendering, and 15-point automated auditing.
---

# Audience- & Time-Budgeted Academic Talk Organizer

Use this skill to turn scientific papers, experimental summaries, or existing slides into stage-ready, evidence-grounded academic presentations tailored to a specific **presentation goal**, **audience profile** (`group_meeting`, `peer_conference`, `thesis_defense`, `grant_review`, `interdisciplinary`), **talk duration**, and **target `.pptx` template**, complete with auditable triage logs and 4-axis Q&A defense preparation.

## Quick Mode Decision Table

Inspect `/input/case.json`, `/input/task.md`, and source materials first, then pick the matching path:

| Case Requirement | Mode | Primary Script Chain |
|---|---|---|
| Paper/notes (or starting deck moving to a *new* target `.pptx` template / full structural rebuild) → organize audience- & time-budgeted talk | **Mode A — Goal/Audience/Time-Budgeted Deck** | `env_and_input_probe.py` → `inspect_pptx_template.py` → `extract_paper_assets.py` → `plan_talk_pacing.py` → author `talk_plan.json` → `validate_talk_plan.py` → `build_deck.py --template --out-triage --out-qa` → `render_and_audit_pptx.py --template --qa-pack --triage-log` → `build_result_json.py` |
| Existing starting `.pptx` deck keeping its own Slide Master/Layouts → tighten pacing, reframe audience, reorder/trim slides, inject pacing/Q&A notes | **Mode B — In-Place Audience/Pacing Revision** | `env_and_input_probe.py` → `inspect_pptx_template.py` → `plan_talk_pacing.py` → `edit_pptx.py` + write `selection_triage_log.json` & `qa_defense_pack.json` → `render_and_audit_pptx.py --template --qa-pack --triage-log` → `build_result_json.py --changelog-json --triage-log-json --qa-pack-json` |

---

## Step-by-Step Execution Workflow

All commands run relative to `<SKILL_DIR>` (e.g. `/skills/weekly-skill` in Harbor).
- **Harbor Runtime Paths**: Read original inputs from `/input/case.json` and `/input/task.md` (plus actual `.pdf`/`.pptx`/`.csv` files under `/input`); keep scratch artifacts in `/app/work`; write final deliverables (`.pptx`, `.pdf`, `slides_png/`, `pacing_plan.json`, `slide_evidence_map.json`, `selection_triage_log.json`, `qa_defense_pack.json`, `pptx_audit.json`, `result.json`) under `/app/output`. Never write inside `<SKILL_DIR>`.
- **Budget Discipline**: Finish Steps 1–6 cleanly to persist valid deliverables under `/app/output` early, then spend remaining turns resolving any `FAIL` or high-impact audit warnings.

### Step 1 — Probe Runtime Environment & Input Files
```bash
python <SKILL_DIR>/scripts/env_and_input_probe.py \
  --input-dir <INPUT_DIR> \
  --work-dir <WORK_DIR> \
  --output-dir <OUTPUT_DIR> \
  --out <WORK_DIR>/env_probe.json
```

### Step 2 — Inspect Target Template (and Starting Deck if Present)
```bash
python <SKILL_DIR>/scripts/inspect_pptx_template.py \
  --pptx <TARGET_TEMPLATE_PPTX> \
  --out <WORK_DIR>/template_profile.json
```

### Step 3 — Extract Source Material Evidence
Extract verbatim text, headings, figure/table captions, native PDF tables, embedded images, and (if cropping original figures) ≥200 DPI panels (`--crop-box "page:x0,y0,x1,y1:fig.png"`):

```bash
python <SKILL_DIR>/scripts/extract_paper_assets.py \
  --file <SOURCE_PAPER_PDF_OR_MD> \
  --render-pages-dir <WORK_DIR>/paper_pages \
  --extract-images-dir <WORK_DIR>/paper_images \
  --out <WORK_DIR>/paper_extracted.json
```

### Step 4 — Compute Audience- & Duration-Calibrated Pacing Plan
Compute exact section time weights, main-slide count, backup-slide count, speaking-rate budgets, jargon policy, and priority Q&A axes:

```bash
python <SKILL_DIR>/scripts/plan_talk_pacing.py \
  --audience <group_meeting|peer_conference|thesis_defense|grant_review|interdisciplinary> \
  --duration-minutes <MINUTES> \
  --goal "<Verifiable presentation goal>" \
  --paper-extracted <WORK_DIR>/paper_extracted.json \
  --out <OUTPUT_DIR>/pacing_plan.json
```
*(Optional: add `--exact-slides N` when the prompt mandates a fixed slide count, or `--min-slides N` / `--max-slides M` for range bounds.)*

### Step 5A — Mode A: Author, Validate & Build Talk (`main` + `backup` Slides)
1. Author `<WORK_DIR>/talk_plan.json` matching the prompt language (`build_deck.py` auto-localizes Chinese vs. English claim/backup/citation labels and binds `<a:ea>` CJK fonts). Full schema in [references/talk_plan_template.json](references/talk_plan_template.json); core keys:
   - Top-level: `case_id`, `deck_title`, `presentation_goal`, `audience_type`, `audience`, `duration_minutes`, `sources[]`, `triage_decisions[]` (`item`, `decision`: `kept_main|moved_backup|omitted`, `target_slide`, `reason`), `slides[]`, `qa_defense_pack[]` (`axis`: `mechanism|data_stats|baselines|limitations_scope`, `anticipated_question`, `recommended_response`, `supporting_slide`, `source_ref`, `boundary_caveat`), `uncertainties[]`.
   - Per slide: `deck_tier` (`main|backup`), `section`, `narrative_role`, `layout_type` (`title|content|two_column|figure_focus|table_slide|comparison|summary_limitations`), `allocated_seconds` (`0` for backup), `evidence_strength` (`direct_quantitative|ablation_or_control|mechanistic_inference|contextual_background|limitation_boundary`), `title` (narrative takeaway), `claim` (calibrated quantitative/scope statement complementing—not repeating—`title`), `bullets` (or `left_bullets`/`right_bullets`, ≤ 5 speakable items) / `figure` / `table`, `speaker_notes` (`{transition, emphasis, qa_backup}`), `source_refs[]`.
2. Validate pacing budget, speaking rate, **overclaim guard**, **numeric/figure fidelity**, triage log, and Q&A coverage (exits `0` on warnings, `1` only on fatal schema/missing-asset errors):

```bash
python <SKILL_DIR>/scripts/validate_talk_plan.py \
  --spec <WORK_DIR>/talk_plan.json \
  --paper-extracted <WORK_DIR>/paper_extracted.json \
  --template-profile <WORK_DIR>/template_profile.json \
  --out <WORK_DIR>/talk_plan_validation.json
```

3. Build the editable `.pptx` directly on `<TARGET_TEMPLATE_PPTX>` (embedding cumulative pacing timestamps & matched Q&A defense notes into speaker notes, and emitting evidence map, triage log & Q&A pack; add `--backup-divider` if an explicit backup section divider slide is desired within slide limits):

```bash
python <SKILL_DIR>/scripts/build_deck.py \
  --spec <WORK_DIR>/talk_plan.json \
  --template <TARGET_TEMPLATE_PPTX> \
  --out-pptx <OUTPUT_DIR>/presentation.pptx \
  --out-evidence <OUTPUT_DIR>/slide_evidence_map.json \
  --out-triage <OUTPUT_DIR>/selection_triage_log.json \
  --out-qa <OUTPUT_DIR>/qa_defense_pack.json
```

### Step 5B — Mode B: Surgical Audience / Pacing Revision on an Existing Deck
When adapting a starting `.pptx` while preserving its own Slide Master/Layouts, apply targeted ops (`update_title`, `update_bullets`, `replace_text`, `update_notes`, `replace_image`, `add_image`, `update_table_cell`, `insert_slide`, `add_citation_strip`, `delete_slide`, `reorder_slides`) with SHA256 changelog provenance:
- **Index Safety**: Put in-place content/notes edits first (injecting `[Pacing: Xs | Cumulative MM:SS]` and `[Q&A Anticipated]` into `update_notes`), apply `delete_slide` in descending slide-number order, and run `reorder_slides` / `insert_slide` last so slide indices never drift.
- **Organization Closure**: Also write `<OUTPUT_DIR>/selection_triage_log.json` (`main_slide_count`, `backup_slide_count`, `decisions[]`) and `<OUTPUT_DIR>/qa_defense_pack.json` (`axes_covered[]`, `qa_items[]`) so Step 6 auditing and Step 7 `result.json` report full triage and 4-axis Q&A closure.

```bash
python <SKILL_DIR>/scripts/edit_pptx.py \
  --input-pptx <STARTING_PPTX> \
  --ops <WORK_DIR>/edit_ops.json \
  --out-pptx <OUTPUT_DIR>/presentation.pptx \
  --out-changelog <OUTPUT_DIR>/change_log.json
```

### Step 6 — Render PDF/PNG Previews & Run 15-Point Pacing + Template Audit
```bash
python <SKILL_DIR>/scripts/render_and_audit_pptx.py \
  --pptx <OUTPUT_DIR>/presentation.pptx \
  --template <TARGET_TEMPLATE_PPTX> \
  --out-pdf <OUTPUT_DIR>/presentation.pdf \
  --out-png-dir <OUTPUT_DIR>/slides_png \
  --evidence-map <OUTPUT_DIR>/slide_evidence_map.json \
  --qa-pack <OUTPUT_DIR>/qa_defense_pack.json \
  --triage-log <OUTPUT_DIR>/selection_triage_log.json \
  --out-audit <OUTPUT_DIR>/pptx_audit.json
```
*(After auditing, review `pptx_audit.json`—and spot-check rendered `slides_png/slide_*.png` when LibreOffice and image viewing are available—then fix any `FAIL`, collapsed shape, overflow, or overlap before finalizing.)*

### Step 7 — Assemble Contract-Safe `result.json`
```bash
python <SKILL_DIR>/scripts/build_result_json.py \
  --case-json <CASE_JSON> \
  --status completed \
  --summary "<Truthful summary of audience/duration organization, main+backup split, Q&A defense & audit status>" \
  --editable-source <OUTPUT_DIR>/presentation.pptx \
  --export-file <OUTPUT_DIR>/presentation.pdf \
  --pacing-plan-json <OUTPUT_DIR>/pacing_plan.json \
  --evidence-map-json <OUTPUT_DIR>/slide_evidence_map.json \
  --triage-log-json <OUTPUT_DIR>/selection_triage_log.json \
  --qa-pack-json <OUTPUT_DIR>/qa_defense_pack.json \
  --audit-json <OUTPUT_DIR>/pptx_audit.json \
  --out <OUTPUT_DIR>/result.json
```
*(Omit `--export-file <pdf>` if LibreOffice is absent; pass `--changelog-json` in Mode B, and `--extra-fields-json` if `case.json` `output_contract` requires custom top-level keys.)*

---

## Non-Negotiable Quality Gates
1. **Audience & Time-Budget Fit**: Main slides must align with `duration_minutes * 60` within ±15% and match the audience's prior knowledge; backup slides carry `0` main-clock seconds and all content trade-offs are recorded in `selection_triage_log.json`.
2. **Evidence-Strength Calibration & Zero Overclaiming**: Every claim carries `evidence_strength` and verbatim source numbers/figures; never escalate correlation/simulation into absolute proof.
3. **4-Axis Q&A Defense Closure**: Prepare consistent spoken defenses for `mechanism`, `data_stats`, `baselines`, and `limitations_scope` linked directly to main or backup slides.
4. **Template Inheritance & Honest Rendering**: Inherit `a:clrScheme`, `a:fontScheme` (+ CJK fallback), WCAG header contrast, and footer safe zones; verify PDF/PNG rendering via LibreOffice when installed and mark `SKIPPED` honestly when absent.

## Reference Guides
- [references/presentation_organization_rules.md](references/presentation_organization_rules.md) — Goal-first design, main vs. backup triage, evidence calibration & Q&A structure.
- [references/audience_pacing_matrix.json](references/audience_pacing_matrix.json) — Section weights, speaking rates, jargon policies & overclaim lexicon for 5 audience types.
- [references/talk_plan_template.json](references/talk_plan_template.json) — Canonical `talk_plan.json` schema.
- [references/output_contract_guide.md](references/output_contract_guide.md) — Mandatory Harbor deliverables & `result.json` schema.
- [references/troubleshooting.md](references/troubleshooting.md) — Fixes for pacing overflow, overclaims, missing figures & rendering limits.
