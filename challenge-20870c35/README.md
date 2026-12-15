# Audience- & Time-Budgeted Academic Talk Organizer (`challenge-20870c35`)

A pure UTF-8 text, zero-binary, Harbor-compatible Agent Skill for organizing scientific papers and research materials into stage-ready, template-inheriting academic `.pptx` presentations calibrated to a specific **presentation goal**, **audience profile**, and **time budget**, with auditable triage logs, evidence-strength / overclaim guards, and 4-axis Q&A defense packs.

## Guard Matrix

| Failure Mode Prevented | Mechanism | Verification Gate |
|---|---|---|
| **Copying paper TOC regardless of audience or clock** | `plan_talk_pacing.py` computes audience-specific section weights, main vs. backup slide counts, jargon policy, and speaking-rate budgets (`pacing_plan.json`). | `time_budget_delta_pct <= 0.15`, `pacing_and_qa_closure == PASS` |
| **Unverifiable content trade-offs** | Explicit `triage_decisions` (`kept_main`, `moved_backup`, `omitted`) exported to `selection_triage_log.json`; backup slides carry `0` main-clock seconds. | `selection_triage_log.json`, `main_slide_count` + `backup_slide_count` |
| **Overclaiming & misquoted numbers/figures** | Mandatory `evidence_strength` tag + `validate_talk_plan.py` overclaim lexicon check + regex numeric & figure-ID cross-check against extracted source text. | `overclaim_warnings == []`, `unverified_numbers == []`, `unverified_fig_refs == []` |
| **Unprepared for tough Q&A follow-ups** | Structured `qa_defense_pack.json` covering `mechanism`, `data_stats`, `baselines`, and `limitations_scope` linked directly to main/backup slides + speaker notes. | `qa_axes_covered >= 3`, `speaker_notes_quality == PASS` |
| **Broken template master, contrast, footer collision or PDF drift** | Real `a:clrScheme`/`a:fontScheme` (+ CJK) inheritance, WCAG auto-contrast headers, clamped placeholders, LibreOffice PDF/PNG export + 15-point audit with PPTX↔PDF page parity. | `render_and_audit_pptx.py --template` (`overall_status == PASS`) |

## Script & Resource Inventory

| Path | Role | Dependencies | Usage Stage |
|---|---|---|---|
| `SKILL.md` | Agent entrypoint, Mode A/B decision table & exact CLI workflow | None | Always loaded |
| `SUBMISSION.md` | Competition submission overview (好任务 / 好作品 / 好效果) | None | Evaluation metadata |
| `scripts/env_and_input_probe.py` | Runtime dependency, LibreOffice, font & `/input` probe | Stdlib | Step 1 |
| `scripts/inspect_pptx_template.py` | Extracts Slide Masters, Layouts, placeholders, `a:clrScheme`, `a:fontScheme`, `footer_top_in` | `python-pptx >= 0.6.23` | Step 2 |
| `scripts/extract_paper_assets.py` | Extracts PDF/MD/CSV text, headings, captions, native tables, images & ≥200 DPI crops | `PyMuPDF` (for PDF) | Step 3 |
| `scripts/plan_talk_pacing.py` | Audience- & duration-calibrated mathematical pacing planner (`pacing_plan.json`) | Stdlib | Step 4 |
| `scripts/validate_talk_plan.py` | Validates time budget, speaking rate, overclaims, numeric/figure fidelity, triage & Q&A | Stdlib | Step 5A |
| `scripts/build_deck.py` | Builds editable `.pptx` (`main` + `backup` slides, pacing notes) + evidence map, triage log & Q&A pack | `python-pptx`, `Pillow` | Step 5A |
| `scripts/edit_pptx.py` | 11-op surgical in-place editor (incl. CJK auto-font, `insert_slide`, `add_image`, `update_table_cell`) | `python-pptx`, `Pillow` | Step 5B |
| `scripts/render_and_audit_pptx.py` | LibreOffice PDF/PNG renderer + 15-point pacing, Q&A, template, WCAG & cross-format audit | `python-pptx`, `Pillow`, `numpy`; optional `soffice`, `PyMuPDF` | Step 6 |
| `scripts/build_result_json.py` | Disk SHA256 artifact verifier & contract-safe `result.json` builder | Stdlib | Step 7 |
| `references/*` | Audience pacing matrix, organization rules, `talk_plan` template, contract & troubleshooting | JSON / Markdown | Reference |
| `examples/minimal_audience_talk_example/` | Synthetic manuscript, 5-min grant review `talk_plan.json` + labeled synthetic output examples | Zero binaries | Walkthrough & smoke test |
| `tests/run_self_test.py` | Automated end-to-end test suite synthesizing real templates & fixtures in temp dir | `python-pptx`, `Pillow`, `numpy` | Verification |

## Installation & Quick Verification

```bash
pip install python-pptx Pillow numpy pymupdf
python tests/run_self_test.py
```

*(Install LibreOffice `soffice` optionally for PDF/PNG rendering; all 13 structural, template, WCAG, and pacing audits run completely even without `soffice`.)*

## Scope & Limitations
- Does **not** conduct external literature reviews, invent missing experimental plots, or recompute underlying statistical tests.
- When `soffice` is unavailable, `pdf_export_sanity` and `png_visual_sanity` are transparently reported as `SKIPPED`.
