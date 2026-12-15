# Output Contract & Verification Guide (`challenge-20870c35`)

Every Harbor run writes actual verified deliverables under `/app/output/` and assembles `/app/output/result.json` via `scripts/build_result_json.py`.

## Mandatory Deliverables
1. **Editable `.pptx` Presentation** (`/app/output/<talk>.pptx`): Inherits the target template's Slide Master, Layouts, `a:clrScheme`, `a:fontScheme`, WCAG contrast headers, and footer safe zones; embeds per-slide pacing timestamps and Q&A defense notes in speaker notes, plus optional Backup Q&A slides separated by a clear divider.
2. **Rendered Visual Previews** (when LibreOffice `soffice` is installed): `/app/output/<talk>.pdf` + `/app/output/slides_png/slide_01.png ...`. Mark `SKIPPED` honestly if `soffice` is unavailable.
3. **Structured Organization & Provenance Artifacts**:
   - `pacing_plan.json` — Audience profile, section time weights, slide count & speaking-rate budgets.
   - `slide_evidence_map.json` — Per-slide `deck_tier`, `narrative_role`, `allocated_seconds`, `evidence_strength`, claim, and exact `source_refs`.
   - `selection_triage_log.json` — Auditable record of what source items were `kept_main`, `moved_backup`, or `omitted` and why.
   - `qa_defense_pack.json` — Structured 4-axis Q&A anticipation & response guide (`mechanism`, `data_stats`, `baselines`, `limitations_scope`).
4. **15-Point Audit Report (`pptx_audit.json`) & Contract-Safe `result.json`**:
   - Must verify every declared artifact on disk (size + SHA256), preserve `case_id` and all `output_contract` fields, and downgrade `status` to `partial` if any declared output file is missing.
