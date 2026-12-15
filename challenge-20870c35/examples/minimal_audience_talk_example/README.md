# Minimal Synthetic Audience- & Duration-Budgeted Talk Example

Pure UTF-8 text synthetic files (zero binaries) demonstrating end-to-end organization of a **5-minute grant review pitch** (`4 main slides = 300s + 1 Q&A backup slide`) with **explicitly labeled synthetic illustrative outputs**.

## Contents
- **Synthetic Inputs**: `sample_paper.md`, `sample_talk_plan.json`
- **Labeled Synthetic Illustrative Outputs**: `sample_output_result_example.json`, `sample_qa_defense_example.json` (stamped with `_example_notice`; not formal benchmark results).

## Minimal Walkthrough Commands
```bash
# 1. Extract source manuscript evidence
python ../../scripts/extract_paper_assets.py --file sample_paper.md --out /tmp/talk_work/paper_extracted.json

# 2. Compute 5-min grant review pacing plan
python ../../scripts/plan_talk_pacing.py \
  --audience grant_review --duration-minutes 5 \
  --goal "Demonstrate feasibility and risk boundaries to a 5-min grant panel" \
  --paper-extracted /tmp/talk_work/paper_extracted.json \
  --out /tmp/talk_work/pacing_plan.json

# 3. Validate talk plan (time budget, speaking rate, overclaim guard, numeric fidelity, Q&A)
python ../../scripts/validate_talk_plan.py \
  --spec sample_talk_plan.json --paper-extracted /tmp/talk_work/paper_extracted.json \
  --out /tmp/talk_work/talk_val.json

# 4. Build editable PPTX (4 main + 1 backup slide) + evidence map, triage log & Q&A pack
python ../../scripts/build_deck.py \
  --spec sample_talk_plan.json \
  --out-pptx /tmp/talk_work/grant_pitch.pptx \
  --out-evidence /tmp/talk_work/slide_evidence_map.json \
  --out-triage /tmp/talk_work/selection_triage_log.json \
  --out-qa /tmp/talk_work/qa_defense_pack.json

# 5. Run 15-point pacing, template & rendering audit
python ../../scripts/render_and_audit_pptx.py \
  --pptx /tmp/talk_work/grant_pitch.pptx \
  --evidence-map /tmp/talk_work/slide_evidence_map.json \
  --qa-pack /tmp/talk_work/qa_defense_pack.json \
  --triage-log /tmp/talk_work/selection_triage_log.json \
  --out-audit /tmp/talk_work/pptx_audit.json
```

Run the full automated verification suite (comparing 5-min grant review vs. 15-min group meeting pacing, testing overclaim/time-budget negative guards, institutional template inheritance, and 15-point audit):
```bash
python ../../tests/run_self_test.py
```
