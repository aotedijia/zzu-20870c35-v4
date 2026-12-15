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
| Paper/notes + specified audience, duration, goal & target `.pptx` template → organize new talk | **Mode A — Goal/Audience/Time-Budgeted Deck** | `env_and_input_probe.py` → `inspect_pptx_template.py` → `extract_paper_assets.py` → `plan_talk_pacing.py` → author `talk_plan.json` → `validate_talk_plan.py` → `build_deck.py --template --out-triage --out-qa` → `render_and_audit_pptx.py --template --qa-pack --triage-log` → `build_result_json.py` |
| Existing starting `.pptx` deck → tighten pacing, reframe audience, adjust notes/Q&A, or fix specific slides | **Mode B — Audience/Pacing Revision** | `env_and_input_probe.py` → `inspect_pptx_template.py` → `plan_talk_pacing.py` → `edit_pptx.py` → `render_and_audit_pptx.py --template` → `build_result_json.py --changelog-json` |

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
*(Optional: add `--min-slides N` / `--max-slides M` if the prompt fixes an exact slide count.)*

### Step 5A — Mode A: Author, Validate & Build Talk (`main` + `backup` Slides)
1. Author `<WORK_DIR>/talk_plan.json` following [references/talk_plan_template.json](references/talk_plan_template.json) and [references/presentation_organization_rules.md](references/presentation_organization_rules.md):
   - Assign `deck_tier` (`main` vs. `backup`), `narrative_role`, `allocated_seconds` (`0` for backup slides), `evidence_strength`, calibrated single `claim`, ≤ 5 speakable bullets, 3-part non-duplicative speaker notes, and exact `source_refs`.
   - Record every inclusion/demotion/omission in `triage_decisions` (`kept_main`, `moved_backup`, `omitted`) and cover ≥ 3 Q&A axes (`mechanism`, `data_stats`, `baselines`, `limitations_scope`) in `qa_defense_pack`.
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
When starting from an existing `.pptx` deck, apply targeted edits (`update_title`, `update_bullets`, `replace_text`, `update_notes`, `replace_image`, `add_image`, `update_table_cell`, `insert_slide`, `add_citation_strip`, `delete_slide`, `reorder_slides`) with SHA256 changelog provenance:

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
*(Omit `--export-file <pdf>` if LibreOffice is absent on the host; never list a non-existent file.)*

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
