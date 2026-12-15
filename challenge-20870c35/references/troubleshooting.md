# Troubleshooting Guide (`academic-talk-organizer`)

| Issue | Root Cause | Exact Remediation |
|---|---|---|
| **Main-deck time budget mismatch (`time_budget_delta > 15%`)** | Too many or too few main slides relative to `duration_minutes`. | Re-run `plan_talk_pacing.py`, move secondary ablations/tables to `deck_tier: "backup"` (0 main seconds), log the move in `triage_decisions`, and rebalance `allocated_seconds`. |
| **Overclaim warning in `validate_talk_plan.py`** | Claim uses absolute wording (`"proves conclusively"`, `"guarantees"`, `"彻底解决"`) unsupported by source evidence strength. | Replace with calibrated scientific wording matching the source (`"reduces peak temperature by 11.4 C under 4 chamber workloads"`) and set accurate `evidence_strength`. |
| **Speaker notes too dense for allocated seconds** | A 45-second slide carries 250+ spoken words. | Condense `transition` and `emphasis` to speakable cues within `allocated_seconds * speaking_rate`, placing detailed backup stats under `qa_backup` or `qa_defense_pack`. |
| **Unverified number or figure ID warning** | Rounded or misquoted metric or non-existent Figure/Table label. | Cross-check `unverified_numbers` / `unverified_fig_refs` against `paper_extracted.json` and restore exact source precision. |
| **Source paper lacks figures or uses low-res bitmaps** | Manuscript is text-only or contains raster-only scans. | Build clean native editable PPTX tables or two-column conceptual contrasts grounded in source text; never fabricate synthetic plots; record the limitation in `uncertainties`. |
| **LibreOffice unavailable on host** | `soffice` missing from PATH. | `render_and_audit_pptx.py` marks `pdf_export_sanity`/`png_visual_sanity` as `SKIPPED` while running all 13 structural, template, WCAG, and pacing checks; omit non-existent PDF from `build_result_json.py`. |
