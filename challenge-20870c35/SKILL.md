---
name: academic-talk-organizer
description: Organize scientific papers and research materials into audience- and time-budgeted academic presentations (.pptx) with explicit presentation goals, mathematical per-slide pacing, main-deck vs. backup-slide triage logs, claim-evidence strength calibration, overclaim & numeric-fidelity guards, 4-axis Q&A defense packs, true template inheritance, LibreOffice PDF/PNG rendering, and 15-point automated auditing.
---

# Audience- & Time-Budgeted Academic Talk Organizer (`academic-talk-organizer`)

Organize scientific papers, experimental summaries, or existing slides into stage-ready, evidence-grounded academic presentations tailored to an explicit **presentation goal**, **audience profile** (`group_meeting`, `peer_conference`, `thesis_defense`, `grant_review`, `interdisciplinary`), **talk duration**, and **target `.pptx` template**, complete with mathematical pacing, main-vs-backup triage logs, and 4-axis Q&A defense packs.

## Core Scientific & Presentation Integrity Rules (Mandatory)

1. **Read actual input files first — never invent facts, figures, or claims.** Inspect `/input/case.json`, `/input/task.md`, primary source PDF/MD/CSV files, and any `.pptx` template/starting deck before planning. Every metric and figure citation must match source materials verbatim.
2. **Strict audience & time-budget alignment.** Main slides must sum to `duration_minutes * 60` within `+/-15%` and match the audience's prior knowledge; backup slides carry `0` main-clock seconds, and every inclusion/demotion/omission decision is recorded in `selection_triage_log.json`.
3. **Evidence-strength calibration & zero overclaiming.** Tag every slide claim with calibrated `evidence_strength` and exact `source_refs`; never escalate correlation, small-N pilot data, or simulation into absolute proof (`validate_talk_plan.py` enforces overclaim & numeric guards).
4. **4-axis Q&A defense closure & non-duplicative notes.** Cover `>= 3` Q&A axes (`mechanism`, `data_stats`, `baselines`, `limitations_scope`) in `qa_defense_pack.json` linked to main/backup slides, and write distinct 3-part `speaker_notes` (`transition`, `emphasis`, `qa_backup`) with pacing timestamps.
5. **True template inheritance & visual refinement (64 requests / 900s).** Build directly onto `/input/<template.pptx>` preserving Slide Masters, Layouts, `a:clrScheme`, `a:fontScheme` (+ CJK `<a:ea>`), WCAG contrast, and footer safe zones. Persist complete deliverables under `/app/output` early, inspect `pptx_audit.json` **and** rendered `slides_png/*.png`, then fix any `FAIL` or visual/pacing defect before finalizing. Never write inside `$SKILL_DIR`.

## Quick Mode Decision Table

| Case Requirement | Primary Pipeline | Key Deliverables |
|---|---|---|
| **A. Goal/Audience/Time-Budgeted New Talk** (paper/notes + audience + duration + template) | `inspect_pptx_template.py` + `extract_paper_assets.py` -> `plan_talk_pacing.py` -> `validate_talk_plan.py` -> `build_deck.py --template --out-triage --out-qa` -> `render_and_audit_pptx.py --template --qa-pack --triage-log` | `presentation.pptx`, `presentation.pdf`, `slides_png/*.png`, `pacing_plan.json`, `slide_evidence_map.json`, `selection_triage_log.json`, `qa_defense_pack.json`, `pptx_audit.json` |
| **B. Audience / Pacing Revision on Existing Deck** (starting `.pptx`) | `inspect_pptx_template.py` -> `plan_talk_pacing.py` -> `edit_pptx.py` -> `render_and_audit_pptx.py --template` | `presentation.pptx`, `presentation.pdf`, `pacing_plan.json`, `change_log.json`, `pptx_audit.json` |

## Skill Paths

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
```

Workspace: `/app/work`. Final deliverables: `/app/output`.

---

## Step-by-Step Execution Playbook

### Step 0: Probe Environment, Input Contract, Fonts & LibreOffice

```bash
python3 "$SKILL_DIR"/scripts/env_and_input_probe.py \
  --input-dir /input \
  --work-dir /app/work \
  --output-dir /app/output \
  --out /app/work/env_probe.json
```

Read `case_id`, `output_contract`, required output filenames, audience/duration/slide constraints, input files, installed fonts, and LibreOffice availability.

### Step 1: Inspect Template, Extract Paper Evidence & Compute Pacing Plan

```bash
# 1a. Inspect target .pptx template (or starting deck)
python3 "$SKILL_DIR"/scripts/inspect_pptx_template.py \
  --pptx /input/<template.pptx> \
  --out /app/work/template_profile.json

# 1b. Extract verbatim text, headings, Figure/Table captions, native tables & images
python3 "$SKILL_DIR"/scripts/extract_paper_assets.py \
  --file /input/<source_paper.pdf> \
  --render-pages-dir /app/work/paper_pages \
  --extract-images-dir /app/work/paper_images \
  --out /app/work/paper_extracted.json

# 1c. Compute audience- & duration-calibrated section time weights & slide counts
python3 "$SKILL_DIR"/scripts/plan_talk_pacing.py \
  --audience <group_meeting|peer_conference|thesis_defense|grant_review|interdisciplinary> \
  --duration-minutes <MINUTES> \
  --goal "<Verifiable presentation goal>" \
  --paper-extracted /app/work/paper_extracted.json \
  --out /app/output/pacing_plan.json
```
*(Optional: add `--crop-box "page:x0,y0,x1,y1:fig.png"` in Step 1b to crop original vector figures at >= 200 DPI; add `--min-slides N` / `--max-slides M` in Step 1c if the prompt fixes slide counts.)*

### Step 2: Build Audience-Tailored Talk (Mode A) or Revise Existing Deck (Mode B)

#### Mode A: Author `talk_plan.json`, Validate & Build Main + Backup Deck

1. **Author `/app/work/talk_plan.json`** per [references/talk_plan_template.json](references/talk_plan_template.json) and [references/presentation_organization_rules.md](references/presentation_organization_rules.md):
   - Top-level: `case_id`, `deck_title`, `audience`, `duration_minutes`, `presentation_goal`, `slides[]`, `triage_decisions[]` (`kept_main`/`moved_backup`/`omitted` + `reason`), `qa_defense_pack[]` (`axis`: `mechanism`|`data_stats`|`baselines`|`limitations_scope`, `question`, `answer`, `linked_slide`).
   - Per slide: `deck_tier` (`main`|`backup`), `section`, `narrative_role`, `allocated_seconds` (`0` for backup), `evidence_strength`, `layout_type` (`title`, `content`, `two_column`, `figure_focus`, `table_slide`), `title`, `claim`, `<= 5` `bullets` (or `left_bullets`/`right_bullets`), optional `figure`/`table`, 3-part `speaker_notes`, and `source_refs[]`.

2. **Validate pacing budget, overclaim guard, numeric fidelity, triage & Q&A coverage** (exits `0` on warnings, `1` only on fatal errors):

```bash
python3 "$SKILL_DIR"/scripts/validate_talk_plan.py \
  --spec /app/work/talk_plan.json \
  --paper-extracted /app/work/paper_extracted.json \
  --template-profile /app/work/template_profile.json \
  --out /app/work/talk_plan_validation.json
```

3. **Build editable `.pptx` + evidence map + triage log + Q&A defense pack** (add `--backup-divider` if a backup section divider fits within slide limits):

```bash
python3 "$SKILL_DIR"/scripts/build_deck.py \
  --spec /app/work/talk_plan.json \
  --template /input/<template.pptx> \
  --out-pptx /app/output/presentation.pptx \
  --out-evidence /app/output/slide_evidence_map.json \
  --out-triage /app/output/selection_triage_log.json \
  --out-qa /app/output/qa_defense_pack.json
```

#### Mode B: Surgical Audience / Pacing Revision on an Existing Deck

Apply targeted edits (`update_title`, `update_bullets`, `replace_text`, `update_notes`, `replace_image`, `add_image`, `update_table_cell`, `insert_slide`, `add_citation_strip`, `delete_slide`, `reorder_slides`) with SHA256 changelog:

```bash
python3 "$SKILL_DIR"/scripts/edit_pptx.py \
  --input-pptx /input/<starting.pptx> \
  --ops /app/work/edit_ops.json \
  --out-pptx /app/output/presentation.pptx \
  --out-changelog /app/output/change_log.json
```

### Step 3: Render PDF/PNG Previews & Run 15-Point Pacing + Template Audit

```bash
python3 "$SKILL_DIR"/scripts/render_and_audit_pptx.py \
  --pptx /app/output/presentation.pptx \
  --template /input/<template.pptx> \
  --out-pdf /app/output/presentation.pdf \
  --out-png-dir /app/output/slides_png \
  --evidence-map /app/output/slide_evidence_map.json \
  --qa-pack /app/output/qa_defense_pack.json \
  --triage-log /app/output/selection_triage_log.json \
  --out-audit /app/output/pptx_audit.json
```

Inspect `/app/output/pptx_audit.json` **and** rendered `/app/output/slides_png/*.png` to verify zero out-of-bounds/collapsed shapes, zero distorted figures, pacing budget compliance, non-duplicative notes, and clean visual hierarchy; refine any `FAIL` or rough slides and re-run Step 3. (Report `SKIPPED` honestly if LibreOffice is absent.)

### Step 4: Assemble Contract-Safe `/app/output/result.json`

```bash
python3 "$SKILL_DIR"/scripts/build_result_json.py \
  --case-json /input/case.json \
  --status completed \
  --summary "<Truthful summary of audience/duration organization, main+backup split, Q&A defense & audit status>" \
  --editable-source /app/output/presentation.pptx \
  --export-file /app/output/presentation.pdf \
  --pacing-plan-json /app/output/pacing_plan.json \
  --evidence-map-json /app/output/slide_evidence_map.json \
  --triage-log-json /app/output/selection_triage_log.json \
  --qa-pack-json /app/output/qa_defense_pack.json \
  --audit-json /app/output/pptx_audit.json \
  --out /app/output/result.json
```
*(Omit optional flags whose files were not generated; never declare a non-existent file.)*

## References
- [references/presentation_organization_rules.md](references/presentation_organization_rules.md) — Goal-first design, main vs. backup triage, evidence calibration & Q&A structure.
- [references/audience_pacing_matrix.json](references/audience_pacing_matrix.json) — Section weights, speaking rates, jargon policies & overclaim lexicon for 5 audience types.
- [references/talk_plan_template.json](references/talk_plan_template.json) — Canonical `talk_plan.json` schema.
- [references/output_contract_guide.md](references/output_contract_guide.md) — Mandatory Harbor deliverables & `result.json` schema.
- [references/troubleshooting.md](references/troubleshooting.md) — Fixes for pacing overflow, overclaims, missing figures & rendering limits.
