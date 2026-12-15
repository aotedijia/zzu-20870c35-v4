#!/usr/bin/env python3
"""End-to-end self-test suite for academic-talk-organizer (challenge-20870c35).

Synthesizes all binary test fixtures (.pptx institutional template) inside tempfile.TemporaryDirectory()
so the skill package remains 100% pure UTF-8 text / zero-binary.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List


SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
EXAMPLES_DIR = SKILL_ROOT / "examples" / "minimal_audience_talk_example"


def run_cmd(args: List[str], expect_ok: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(args, capture_output=True, text=True, check=False)
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"Command failed (rc={proc.returncode}): {' '.join(args)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def test_package_integrity() -> None:
    required = [
        SKILL_ROOT / "SKILL.md",
        SKILL_ROOT / "SUBMISSION.md",
        SKILL_ROOT / "README.md",
        SKILL_ROOT / "GITHUB_URL.txt",
        SKILL_ROOT / "references" / "audience_pacing_matrix.json",
        SKILL_ROOT / "references" / "presentation_organization_rules.md",
        SKILL_ROOT / "references" / "talk_plan_template.json",
        SKILL_ROOT / "references" / "output_contract_guide.md",
        SKILL_ROOT / "references" / "troubleshooting.md",
        EXAMPLES_DIR / "sample_paper.md",
        EXAMPLES_DIR / "sample_talk_plan.json",
        EXAMPLES_DIR / "sample_output_result_example.json",
        EXAMPLES_DIR / "sample_qa_defense_example.json",
    ]
    for p in required:
        assert p.exists(), f"Missing required package file: {p}"

    sub_txt = (SKILL_ROOT / "SUBMISSION.md").read_text(encoding="utf-8")
    for heading in ("好任务", "好作品", "好效果"):
        assert heading in sub_txt, f"SUBMISSION.md missing section: {heading}"

    for ex_out in (EXAMPLES_DIR / "sample_output_result_example.json", EXAMPLES_DIR / "sample_qa_defense_example.json"):
        doc = json.loads(ex_out.read_text(encoding="utf-8"))
        assert "ILLUSTRATIVE SYNTHETIC EXAMPLE" in str(doc.get("_example_notice", "")), f"Missing synthetic label in {ex_out}"

    binary_exts = {".pptx", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".docx", ".xlsx", ".zip", ".pyc", ".whl"}
    files = [p for p in SKILL_ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    assert len(files) <= 50, f"Too many files in skill package: {len(files)} > 50"
    total_bytes = 0
    for f in files:
        assert not f.is_symlink(), f"Symlink disallowed: {f}"
        assert f.suffix.lower() not in binary_exts, f"Binary disallowed in skill package: {f}"
        sz = f.stat().st_size
        assert sz <= 500 * 1024, f"File exceeds 500 KB: {f}"
        total_bytes += sz
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"ghp_[A-Za-z0-9_]{10,}", text), f"Token leak in {f}"
    assert total_bytes <= 2 * 1024 * 1024, f"Package exceeds 2 MB: {total_bytes}"
    print(f"[PASS] Package integrity: {len(files)} UTF-8 text files, {total_bytes / 1024:.1f} KB total, zero binaries.")


def test_cli_flag_parity() -> None:
    skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```bash\s*(.*?)```", skill_md, flags=re.S)
    checked = 0
    for blk in blocks:
        joined = re.sub(r"\\\s*\n", " ", blk)
        for line in joined.splitlines():
            m = re.search(r"scripts/([a-zA-Z0-9_]+\.py)\b(.*)", line)
            if not m:
                continue
            script_name, rest = m.group(1), m.group(2)
            flags = re.findall(r"(--[a-z0-9][a-z0-9-]*)", rest)
            help_out = run_cmd([sys.executable, str(SCRIPTS_DIR / script_name), "--help"]).stdout
            for fl in flags:
                assert fl in help_out, f"SKILL.md references unknown flag {fl} for {script_name}"
            checked += 1
    assert checked >= 9, f"Expected >=9 CLI invocations checked in SKILL.md, got {checked}"
    print(f"[PASS] CLI flag parity: verified {checked} command invocations in SKILL.md against --help.")


def make_custom_institutional_template(path: Path) -> None:
    from pptx import Presentation  # type: ignore
    from pptx.util import Inches  # type: ignore

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    master = prs.slide_masters[0]
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    ET.register_namespace("a", ns)
    for rel in master.part.rels.values():
        if "theme" in rel.reltype:
            root = ET.fromstring(rel.target_part.blob)
            clr = root.find(f".//{{{ns}}}clrScheme")
            for tag, hexv in {"dk2": "1D3557", "accent1": "457B9D", "accent2": "E63946", "accent3": "2A9D8F"}.items():
                node = clr.find(f"{{{ns}}}{tag}") if clr is not None else None
                if node is not None:
                    srgb = node.find(f"{{{ns}}}srgbClr")
                    if srgb is not None:
                        srgb.attrib["val"] = hexv
            fscheme = root.find(f".//{{{ns}}}fontScheme")
            if fscheme is not None:
                for blk_name in ("majorFont", "minorFont"):
                    blk = fscheme.find(f"{{{ns}}}{blk_name}")
                    if blk is not None:
                        lat = blk.find(f"{{{ns}}}latin")
                        if lat is not None:
                            lat.attrib["typeface"] = "Arial"
            rel.target_part._blob = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            break

    sample = prs.slides.add_slide(prs.slide_layouts[0])
    if sample.shapes.title:
        sample.shapes.title.text = "TEMPLATE SAMPLE — REMOVE"
    prs.save(str(path))


def main() -> int:
    test_package_integrity()
    test_cli_flag_parity()

    with tempfile.TemporaryDirectory(prefix="ch2087_selftest_") as td:
        tmp = Path(td)
        tmpl_pptx = tmp / "institutional_template.pptx"
        make_custom_institutional_template(tmpl_pptx)

        case_json = tmp / "case.json"
        case_json.write_text(
            json.dumps({
                "case_id": "SELFTEST_CH_20870C35",
                "output_contract": {"required_fields": ["case_id", "status", "summary", "editable_source", "exports", "organization_and_pacing", "provenance_and_changes", "audit_summary"]},
            }),
            encoding="utf-8",
        )

        # Step 1 & 2: Probe & Inspect template
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "env_and_input_probe.py"),
            "--input-dir", str(tmp), "--work-dir", str(tmp / "work"), "--output-dir", str(tmp / "out"),
            "--out", str(tmp / "work" / "env_probe.json"),
        ])
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "inspect_pptx_template.py"),
            "--pptx", str(tmpl_pptx), "--out", str(tmp / "work" / "tmpl_profile.json"),
        ])

        # Step 3: Extract manuscript evidence
        paper_json = tmp / "work" / "paper_extracted.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "extract_paper_assets.py"),
            "--file", str(EXAMPLES_DIR / "sample_paper.md"),
            "--out", str(paper_json),
        ])

        # Step 4: Verify Audience & Duration Differentiation (5-min grant_review vs 15-min group_meeting)
        p_grant = tmp / "out" / "pacing_grant_5m.json"
        p_group = tmp / "work" / "pacing_group_15m.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "plan_talk_pacing.py"),
            "--audience", "grant_review", "--duration-minutes", "5",
            "--goal", "Demonstrate feasibility and risk boundaries",
            "--paper-extracted", str(paper_json), "--out", str(p_grant),
        ])
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "plan_talk_pacing.py"),
            "--audience", "组会", "--duration-minutes", "15",
            "--goal", "Debug experimental setup and error bars",
            "--paper-extracted", str(paper_json), "--out", str(p_group),
        ])
        g5 = json.loads(p_grant.read_text(encoding="utf-8"))
        g15 = json.loads(p_group.read_text(encoding="utf-8"))
        assert g5["audience_profile_key"] == "grant_review" and g15["audience_profile_key"] == "group_meeting"
        assert g5["recommended_main_slides"] < g15["recommended_main_slides"]
        assert 1 + sum(v["recommended_slides"] for v in g5["section_budgets"].values()) == g5["recommended_main_slides"], f"Exact slide sum failed on g5: {g5}"
        assert 1 + sum(v["recommended_slides"] for v in g15["section_budgets"].values()) == g15["recommended_main_slides"], f"Exact slide sum failed on g15: {g15}"
        assert g5["section_budgets"]["opening_problem"]["weight"] > g15["section_budgets"]["opening_problem"]["weight"]
        assert g15["section_budgets"]["method_setup"]["weight"] > g5["section_budgets"]["method_setup"]["weight"]
        print("[PASS] Audience & Duration Differentiation + Exact Largest-Remainder Slide Sum.")

        # Negative guard: inject overclaim + fabricated number + time-budget blowout -> MUST catch all 3!
        bad_plan = json.loads((EXAMPLES_DIR / "sample_talk_plan.json").read_text(encoding="utf-8"))
        bad_plan["slides"][2]["claim"] = "ATAS proves conclusively 99.4% perfection and completely solves cooling"
        bad_plan["slides"][2]["allocated_seconds"] = 450  # pushes 5-min talk to 640s (> +100% blowout!)
        bad_plan_p = tmp / "work" / "bad_talk_plan.json"
        bad_plan_p.write_text(json.dumps(bad_plan, ensure_ascii=False, indent=2), encoding="utf-8")
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "validate_talk_plan.py"),
            "--spec", str(bad_plan_p), "--paper-extracted", str(paper_json),
            "--out", str(tmp / "work" / "bad_val.json"),
        ])
        bv = json.loads((tmp / "work" / "bad_val.json").read_text(encoding="utf-8"))
        assert len(bv["metrics"]["overclaim_warnings"]) >= 1, f"Failed to flag overclaim: {bv}"
        assert any("99.4%" in x for x in bv["metrics"]["unverified_numbers"]), f"Failed to flag fabricated 99.4%: {bv}"
        assert bv["metrics"]["time_budget_delta_pct"] > 0.15, f"Failed to flag time blowout: {bv}"
        print("[PASS] Negative guard: caught overclaim ('proves conclusively'), fabricated '99.4%', and time-budget blowout.")

        # Mode A: Clean validation + Build Deck (4 main + 1 backup) + 15-Point Audit
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "validate_talk_plan.py"),
            "--spec", str(EXAMPLES_DIR / "sample_talk_plan.json"),
            "--paper-extracted", str(paper_json),
            "--template-profile", str(tmp / "work" / "tmpl_profile.json"),
            "--out", str(tmp / "work" / "clean_val.json"),
        ])
        cv = json.loads((tmp / "work" / "clean_val.json").read_text(encoding="utf-8"))
        assert cv["status"] == "PASS", f"Expected clean talk plan to PASS with 0 warnings: {cv}"

        out_pptx = tmp / "out" / "grant_pitch.pptx"
        out_ev = tmp / "out" / "slide_evidence_map.json"
        out_tr = tmp / "out" / "selection_triage_log.json"
        out_qa = tmp / "out" / "qa_defense_pack.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "build_deck.py"),
            "--spec", str(EXAMPLES_DIR / "sample_talk_plan.json"),
            "--template", str(tmpl_pptx),
            "--out-pptx", str(out_pptx),
            "--out-evidence", str(out_ev),
            "--out-triage", str(out_tr),
            "--out-qa", str(out_qa),
        ])
        ev_doc = json.loads(out_ev.read_text(encoding="utf-8"))
        assert ev_doc["main_slide_count"] == 4 and ev_doc["backup_slide_count"] == 1
        assert ev_doc["total_allocated_main_seconds"] == 300
        assert any(s.get("template_placeholder_reused") for s in ev_doc["slides"][1:]), f"Expected native placeholder reuse on Mode A content slides: {ev_doc['slides']}"

        # Verify pacing timestamp + matched Q&A defense embedded in Slide 3 notes and BACKUP tag in Slide 5 notes
        from pptx import Presentation as _Prs  # type: ignore

        built_prs = _Prs(str(out_pptx))
        s3_notes = built_prs.slides[2].notes_slide.notes_text_frame.text
        assert "[Pacing: 110s" in s3_notes and "[Q&A Anticipated (data_stats)]" in s3_notes, f"Missing pacing or Q&A injection in Slide 3 notes: {s3_notes}"
        assert "BACKUP Q&A SLIDE" in built_prs.slides[4].notes_slide.notes_text_frame.text

        audit_p = tmp / "out" / "pptx_audit.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "render_and_audit_pptx.py"),
            "--pptx", str(out_pptx), "--template", str(tmpl_pptx),
            "--evidence-map", str(out_ev), "--qa-pack", str(out_qa), "--triage-log", str(out_tr),
            "--out-audit", str(audit_p),
        ])
        aud = json.loads(audit_p.read_text(encoding="utf-8"))
        assert aud["overall_status"] == "PASS", f"15-point audit failed: {json.dumps(aud['checks'], indent=2)}"
        assert aud["checks"]["pacing_and_qa_closure"]["status"] == "PASS"
        assert aud["checks"]["template_master_inheritance"]["status"] == "PASS"
        print("[PASS] Mode A (4-main + 1-backup Template Build + Pacing Notes + Triage/Q&A Pack + 15-point audit PASS).")

        # Mode B: Targeted audience revision via edit_pptx.py (incl. verifying update_bullets does NOT clobber Key Claim banner!)
        ops_p = tmp / "work" / "ops.json"
        ops_p.write_text(json.dumps({"operations": [
            {"action": "update_title", "slide_number": 2, "new_title": "Passive Cooling Caps Handheld Raman Throughput"},
            {"action": "update_bullets", "slide_number": 2, "bullets": ["Revised bullet 1 for panel", "Revised bullet 2 for panel"]},
        ]}), encoding="utf-8")
        out_pptx_v2 = tmp / "out" / "grant_pitch_v2.pptx"
        clog_p = tmp / "out" / "change_log.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "edit_pptx.py"),
            "--input-pptx", str(out_pptx), "--ops", str(ops_p),
            "--out-pptx", str(out_pptx_v2), "--out-changelog", str(clog_p),
        ])
        v2_s2_txts = [sh.text_frame.text for sh in _Prs(str(out_pptx_v2)).slides[1].shapes if sh.has_text_frame]
        assert any("Key Claim" in t for t in v2_s2_txts) and any("Revised bullet 1" in t for t in v2_s2_txts), f"update_bullets clobbered Key Claim banner: {v2_s2_txts}"

        # v2 Regression checks: Chinese audience aliases + verifiable_goal_criteria + ZH fig ref + QA slide bounds + structural num exemption
        p_zh = tmp / "work" / "pacing_zh.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "plan_talk_pacing.py"),
            "--audience", "导师组会", "--duration-minutes", "10", "--goal", "汇报方法进展与风险",
            "--max-slides", "8", "--out", str(p_zh),
        ])
        pz = json.loads(p_zh.read_text(encoding="utf-8"))
        assert pz["audience_profile_key"] == "group_meeting" and pz.get("verifiable_goal_criteria") and pz.get("slide_limit_note")

        v2_plan = json.loads((EXAMPLES_DIR / "sample_talk_plan.json").read_text(encoding="utf-8"))
        v2_plan["slides"][1].setdefault("left_bullets", v2_plan["slides"][1].get("bullets", [])).append("见图9与Section 3.2及Eq. 2.1 (16:9)")
        v2_plan["qa_defense_pack"].append({"axis": "baselines", "supporting_slide": 99, "anticipated_question": "Out of bounds?", "recommended_response": "Test."})
        v2_plan_p = tmp / "work" / "v2_plan.json"
        v2_plan_p.write_text(json.dumps(v2_plan, ensure_ascii=False, indent=2), encoding="utf-8")
        v2_val_p = tmp / "work" / "v2_val.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "validate_talk_plan.py"),
            "--spec", str(v2_plan_p), "--paper-extracted", str(paper_json), "--out", str(v2_val_p),
        ])
        v2_val = json.loads(v2_val_p.read_text(encoding="utf-8"))
        assert any("图9" in x for x in v2_val["metrics"]["unverified_fig_refs"]), f"Missed Chinese fig ref 见图9: {v2_val}"
        assert any("supporting_slide out of range" in w for w in v2_val["warnings"]), f"Missed QA slide bounds warning: {v2_val['warnings']}"
        assert not any(tok in str(v2_val["metrics"]["unverified_numbers"]) for tok in ("3.2", "2.1", "16:9")), f"False numeric alarm on structural refs: {v2_val['metrics']['unverified_numbers']}"

        # Verify --backup-divider passes full 15-point audit cleanly (no false batch_consistency or evidence_map WARN)
        div_pptx, div_ev, div_tr, div_qa, div_aud = tmp / "out" / "div.pptx", tmp / "out" / "div_ev.json", tmp / "out" / "div_tr.json", tmp / "out" / "div_qa.json", tmp / "out" / "div_aud.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "build_deck.py"),
            "--spec", str(EXAMPLES_DIR / "sample_talk_plan.json"), "--template", str(tmpl_pptx), "--backup-divider",
            "--out-pptx", str(div_pptx), "--out-evidence", str(div_ev), "--out-triage", str(div_tr), "--out-qa", str(div_qa),
        ])
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "render_and_audit_pptx.py"),
            "--pptx", str(div_pptx), "--template", str(tmpl_pptx),
            "--evidence-map", str(div_ev), "--qa-pack", str(div_qa), "--triage-log", str(div_tr),
            "--out-audit", str(div_aud),
        ])
        da = json.loads(div_aud.read_text(encoding="utf-8"))
        assert da["overall_status"] == "PASS", f"--backup-divider 15-point audit failed: {da['checks']}"
        print("[PASS] v2 Regressions (placeholder reuse + Key Claim preserved + ZH aliases/fig/QA-bounds + --backup-divider 15-pt PASS).")

        # Assemble contract-safe result.json
        res_p = tmp / "out" / "result.json"
        run_cmd([
            sys.executable, str(SCRIPTS_DIR / "build_result_json.py"),
            "--case-json", str(case_json), "--status", "completed",
            "--summary", "Organized 5-min grant review talk (4 main + 1 Q&A backup) with 4-axis Q&A defense pack and 15-point audit PASS.",
            "--editable-source", str(out_pptx_v2),
            "--pacing-plan-json", str(p_grant),
            "--evidence-map-json", str(out_ev),
            "--triage-log-json", str(out_tr),
            "--qa-pack-json", str(out_qa),
            "--changelog-json", str(clog_p),
            "--audit-json", str(audit_p),
            "--out", str(res_p),
        ])
        res = json.loads(res_p.read_text(encoding="utf-8"))
        assert res["status"] == "completed" and res["output_contract_check"]["missing_keys"] == []
        assert len(res["organization_and_pacing"]["qa_axes_covered"]) == 4
        print("[PASS] Mode B + Contract-Safe result.json verified.")

    print("\nALL SELF-TESTS PASSED SUCCESSFULLY!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
