#!/usr/bin/env python3
"""Comprehensive Talk-Plan Validator: Pacing Budget, Overclaim Guard, Numeric/Figure Fidelity & Q&A Coverage.

Checks:
  1. Fatal schema & missing figure paths (exit 1).
  2. Main-deck time-budget alignment (sum of main slide allocated_seconds vs duration_minutes * 60 within +/-15%).
  3. Per-slide speaking-rate budget (checks transition + emphasis length vs allocated_seconds).
  4. Evidence-strength calibration & Overclaim Guard (flags absolute wording not verbatim in source).
  5. Numeric & Figure-ID cross-check against paper_extracted.json & optional raw CSV/JSON data files.
  6. Auditable triage_decisions and 4-axis qa_defense_pack completeness.

Exits 0 on warnings (non-blocking for DeepSeek Harness unless --strict is passed), 1 only on fatal errors.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


FIG_REF_RE = re.compile(r"(?i)(?:\b((?:Fig(?:ure)?\.?|Table|Tab\.?)\s*[A-Za-z]?\d+[A-Za-z]?)\b|((?:图|表)\s*[A-Za-z]?\d+[A-Za-z]?))")
SCI_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])(\d+\.\d+%?|\d+%)(?![A-Za-z0-9_])")
EXEMPT_NUM_CTX_RE = re.compile(r"(?i)(?:Section|Sec\.|Eq\.|Equation|Fig(?:ure|\.)?|Table|Tab\.|Slide|Step|v)\s*\d+(?:\.\d+)?|\b(?:16:9|4:3)\b")


def normalize_fig_label(raw: str) -> str:
    s = raw.lower().replace("figure", "fig").replace("table", "tab").replace(".", "")
    s = s.replace("图", "fig").replace("表", "tab")
    return re.sub(r"\s+", "", s)


def has_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def tokenize(text: str) -> Set[str]:
    return set(re.findall(r"[a-z0-9]{2,}", text.lower())) | set(re.findall(r"[\u4e00-\u9fff]{2}", text))


def jaccard(a: str, b: str) -> float:
    ta, tb = tokenize(a), tokenize(b)
    return round(len(ta & tb) / max(1, len(ta | tb)), 3) if (ta and tb) else 0.0


def flatten_notes(notes_field: Any) -> str:
    if isinstance(notes_field, str):
        return notes_field.strip()
    if isinstance(notes_field, dict):
        return " ".join(str(v).strip() for v in notes_field.values() if v and str(v).strip())
    return ""


def spoken_script_units(notes_field: Any) -> tuple[int, bool]:
    """Return spoken length (CJK chars if Chinese, else English words) of transition+emphasis."""
    if isinstance(notes_field, dict):
        spoken = " ".join(str(notes_field.get(k) or "") for k in ("transition", "emphasis")).strip()
    else:
        spoken = str(notes_field or "").strip()
    if has_cjk(spoken):
        return len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", spoken)), True
    return len(spoken.split()), False


def collect_source_corpus(paper_extracted: Optional[Dict[str, Any]], data_files: List[Path]) -> str:
    chunks: List[str] = []
    if paper_extracted:
        for pg in paper_extracted.get("pages") or []:
            chunks.append(str(pg.get("text") or ""))
        for cap in paper_extracted.get("captions") or []:
            chunks.append(str(cap.get("text") or ""))
        for tbl in paper_extracted.get("tables") or []:
            chunks.append(json.dumps(tbl, ensure_ascii=False))
    for df in data_files:
        if df.exists():
            chunks.append(df.read_text(encoding="utf-8-sig", errors="replace"))
    return "\n".join(chunks)


def extract_numbers_set(text: str) -> Set[str]:
    nums: Set[str] = set()
    for m in SCI_NUM_RE.finditer(text):
        raw = m.group(1)
        nums.add(raw)
        nums.add(raw.rstrip("%"))
        try:
            nums.add(f"{float(raw.rstrip('%')):g}")
        except Exception:
            pass
    return nums


def validate_talk_plan(
    spec: Dict[str, Any],
    paper_extracted: Optional[Dict[str, Any]] = None,
    template_profile: Optional[Dict[str, Any]] = None,
    data_files: Optional[List[Path]] = None,
) -> Dict[str, Any]:
    ref_p = Path(__file__).resolve().parent.parent / "references" / "audience_pacing_matrix.json"
    matrix = json.loads(ref_p.read_text(encoding="utf-8")) if ref_p.exists() else {}
    limits = matrix.get("density_limits") or {}
    rates = matrix.get("speaking_rate") or {"en_words_per_min": 130, "zh_chars_per_min": 225}
    overclaims = [p.lower() for p in (matrix.get("overclaim_phrases") or [])]

    max_bullets = int(limits.get("max_bullets_per_slide", 5))
    max_words = int(limits.get("max_words_per_bullet", 22))
    max_title = int(limits.get("max_title_chars", 76))
    max_jaccard = float(limits.get("max_notes_slide_jaccard", 0.62))
    time_tol = float(limits.get("time_budget_tolerance_pct", 0.15))

    errors: List[str] = []
    warnings: List[str] = []

    slides = spec.get("slides")
    if not isinstance(slides, list) or not slides:
        return {"status": "FAIL", "errors": ["'slides' must be a non-empty list."], "warnings": []}
    if not str(spec.get("presentation_goal") or "").strip():
        warnings.append("Missing explicit verifiable 'presentation_goal' in talk_plan.json.")

    known_figs: Set[str] = set()
    if paper_extracted:
        for c in paper_extracted.get("captions") or []:
            if c.get("label"):
                known_figs.add(normalize_fig_label(str(c["label"])))

    corpus = collect_source_corpus(paper_extracted, data_files or [])
    corpus_lower = corpus.lower()
    source_nums = extract_numbers_set(corpus) if corpus.strip() else set()
    max_layout_idx = (template_profile.get("layout_count", 99) - 1) if template_profile else 99

    main_slides = [s for s in slides if str(s.get("deck_tier") or "main").lower() != "backup"]
    backup_slides = [s for s in slides if str(s.get("deck_tier") or "main").lower() == "backup"]

    total_main_alloc = sum(int(s.get("allocated_seconds") or 0) for s in main_slides)
    target_sec = int(round(float(spec.get("duration_minutes") or 0) * 60))
    time_delta_pct = round(abs(total_main_alloc - target_sec) / max(1, target_sec), 3) if target_sec > 0 else 0.0
    if target_sec > 0 and total_main_alloc > 0 and time_delta_pct > time_tol:
        warnings.append(
            f"Main-deck allocated time ({total_main_alloc}s) deviates {time_delta_pct:.1%} from target duration ({target_sec}s, tol <= {time_tol:.0%})."
        )
    elif target_sec > 0 and total_main_alloc == 0:
        warnings.append("Main slides lack per-slide 'allocated_seconds' pacing tags.")

    overclaim_hits: List[str] = []
    pacing_overflow_slides: List[str] = []
    unverified_fig_refs: List[str] = []
    unverified_numbers: List[str] = []
    high_overlap_slides: List[int] = []
    sourced_slides = 0
    notes_present = 0
    strength_declared = 0

    for idx, sl in enumerate(slides, start=1):
        if not isinstance(sl, dict):
            errors.append(f"Slide {idx} is not a JSON object.")
            continue
        title = str(sl.get("title") or "").strip()
        if not title:
            errors.append(f"Slide {idx} missing non-empty 'title'.")
        elif len(title) > max_title:
            warnings.append(f"Slide {idx} title is {len(title)} chars (> {max_title}).")

        if sl.get("layout_index") is not None:
            li = int(sl["layout_index"])
            if li < 0 or li > max_layout_idx:
                errors.append(f"Slide {idx} layout_index={li} out of range [0, {max_layout_idx}].")

        if sl.get("evidence_strength"):
            strength_declared += 1
        elif str(sl.get("section") or "").lower() != "title":
            warnings.append(f"Slide {idx} lacks 'evidence_strength' tag.")

        bullets = list(sl.get("bullets") or []) + list(sl.get("left_bullets") or []) + list(sl.get("right_bullets") or [])
        if len(bullets) > max_bullets + (2 if (sl.get("left_bullets") and sl.get("right_bullets")) else 0):
            warnings.append(f"Slide {idx} has {len(bullets)} bullets (recommended <= {max_bullets}).")
        for bi, b in enumerate(bullets, start=1):
            if len(str(b).split()) > max_words or len(str(b)) > 145:
                warnings.append(f"Slide {idx} bullet {bi} is verbose; condense for spoken delivery.")

        figs_list: List[Dict[str, Any]] = []
        if isinstance(sl.get("figure"), dict):
            figs_list.append(sl["figure"])
        if isinstance(sl.get("figures"), list):
            figs_list.extend(f for f in sl["figures"] if isinstance(f, dict))
        for fobj in figs_list:
            if fobj.get("image_path") and not Path(str(fobj["image_path"])).exists():
                errors.append(f"Slide {idx} references missing figure image: {fobj['image_path']}")

        claim_str = str(sl.get("claim") or "")
        tbl_blob = " ".join(str(x) for row in ((sl.get("table") or {}).get("rows") or []) for x in row) if isinstance(sl.get("table"), dict) else ""
        slide_body = " ".join([title, str(sl.get("subtitle") or ""), claim_str, *(str(b) for b in bullets), tbl_blob])

        # Overclaim Guard: flag absolute wording not verbatim in source text
        check_blob_l = f"{title} {claim_str} {' '.join(str(b) for b in bullets)}".lower()
        for phrase in overclaims:
            if phrase in check_blob_l and (not corpus_lower or phrase not in corpus_lower):
                overclaim_hits.append(f"Slide {idx}: overclaim phrase '{phrase}' not grounded in source")

        # Speaking-rate check for main slides
        notes_str = flatten_notes(sl.get("speaker_notes"))
        if notes_str:
            notes_present += 1
            if str(sl.get("section") or "").lower() != "title":
                if jaccard(slide_body, notes_str) > max_jaccard:
                    high_overlap_slides.append(idx)
            alloc_s = int(sl.get("allocated_seconds") or 0)
            if alloc_s > 0 and str(sl.get("deck_tier") or "main").lower() != "backup":
                n_units, is_zh = spoken_script_units(sl.get("speaker_notes"))
                rate = rates["zh_chars_per_min"] if is_zh else rates["en_words_per_min"]
                max_units = int(round((alloc_s / 60.0) * rate * 1.25))
                if n_units > max(45, max_units):
                    pacing_overflow_slides.append(f"Slide {idx} ({n_units} {'chars' if is_zh else 'words'} > {max_units} budget for {alloc_s}s)")
        else:
            warnings.append(f"Slide {idx} has empty speaker_notes.")

        refs = sl.get("source_refs") or []
        if refs:
            sourced_slides += 1
        elif str(sl.get("section") or "").lower() != "title":
            warnings.append(f"Slide {idx} lacks 'source_refs'.")

        if known_figs:
            cap_blob = " ".join(str(fobj.get("caption", "")) for fobj in figs_list)
            scan = slide_body + " " + cap_blob + " " + " ".join(str(r.get("figure_or_table", "")) for r in refs if isinstance(r, dict))
            for m in FIG_REF_RE.finditer(scan):
                tok_f = m.group(1) or m.group(2) or ""
                if tok_f and normalize_fig_label(tok_f) not in known_figs:
                    unverified_fig_refs.append(f"Slide {idx}: '{tok_f}'")

        if source_nums:
            cleaned_body = EXEMPT_NUM_CTX_RE.sub(" ", slide_body)
            for m in SCI_NUM_RE.finditer(cleaned_body):
                raw_n = m.group(1)
                stripped = raw_n.rstrip("%")
                try:
                    g_form = f"{float(stripped):g}"
                except Exception:
                    g_form = stripped
                if raw_n not in source_nums and stripped not in source_nums and g_form not in source_nums:
                    unverified_numbers.append(f"Slide {idx}: '{raw_n}'")

    # Triage & Q&A Defense checks
    triage = spec.get("triage_decisions") or []
    qa_pack = spec.get("qa_defense_pack") or []
    qa_axes = sorted({str(q.get("axis") or "").lower() for q in qa_pack if isinstance(q, dict) and q.get("axis")})
    bad_qa_slides = []
    for qi, q in enumerate(qa_pack, start=1):
        if isinstance(q, dict) and q.get("supporting_slide") is not None:
            try:
                qs = int(q["supporting_slide"])
                if qs < 1 or qs > len(slides):
                    bad_qa_slides.append(f"Q{qi}->slide {qs} (total {len(slides)})")
            except Exception:
                bad_qa_slides.append(f"Q{qi}->invalid '{q.get('supporting_slide')}'")
    if bad_qa_slides:
        warnings.append(f"qa_defense_pack supporting_slide out of range: {bad_qa_slides[:6]}")
    if not triage:
        warnings.append("Missing 'triage_decisions' logging what source content was kept_main, moved_backup, or omitted.")
    if len(qa_axes) < 3:
        warnings.append(f"'qa_defense_pack' covers only {len(qa_axes)} axis/axes ({qa_axes}); recommend >= 3 (mechanism, data_stats, baselines, limitations_scope).")
    if overclaim_hits:
        warnings.append(f"Potential overclaims exceeding source evidence strength: {overclaim_hits[:6]}")
    if pacing_overflow_slides:
        warnings.append(f"Speaker notes exceed slide time budget: {pacing_overflow_slides[:6]}")
    if high_overlap_slides:
        warnings.append(f"Slides {high_overlap_slides} have speaker notes closely duplicating on-slide bullets.")
    if unverified_fig_refs:
        warnings.append(f"Unverified figure/table refs: {sorted(set(unverified_fig_refs))[:8]}")
    if unverified_numbers:
        warnings.append(f"Unverified scientific numbers (check precision/no fabrication): {sorted(set(unverified_numbers))[:10]}")

    status = "FAIL" if errors else ("PASS_WITH_WARNINGS" if warnings else "PASS")
    return {
        "schema_version": "1.2.0",
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "total_slides": len(slides),
            "main_slides": len(main_slides),
            "backup_slides": len(backup_slides),
            "target_main_seconds": target_sec,
            "allocated_main_seconds": total_main_alloc,
            "time_budget_delta_pct": time_delta_pct,
            "evidence_strength_declared": strength_declared,
            "triage_decision_count": len(triage),
            "qa_axes_covered": qa_axes,
            "overclaim_warnings": overclaim_hits,
            "pacing_overflow_slides": pacing_overflow_slides,
            "source_coverage": round(sourced_slides / len(slides), 4),
            "notes_coverage": round(notes_present / len(slides), 4),
            "unverified_fig_refs": sorted(set(unverified_fig_refs)),
            "unverified_numbers": sorted(set(unverified_numbers)),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate talk_plan.json (time budget, overclaim guard, numeric fidelity, triage & Q&A).")
    parser.add_argument("--spec", required=True, help="Path to talk_plan.json / deck_spec.json")
    parser.add_argument("--paper-extracted", default="", help="Optional paper_extracted.json")
    parser.add_argument("--data-file", action="append", default=[], help="Optional raw CSV/TSV/JSON data file(s)")
    parser.add_argument("--template-profile", default="", help="Optional template_profile.json")
    parser.add_argument("--out", default="", help="Optional validation JSON output path")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on warnings too")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8-sig"))
    paper = json.loads(Path(args.paper_extracted).read_text(encoding="utf-8-sig")) if args.paper_extracted else None
    tmpl = json.loads(Path(args.template_profile).read_text(encoding="utf-8-sig")) if args.template_profile else None
    report = validate_talk_plan(spec, paper_extracted=paper, template_profile=tmpl, data_files=[Path(p) for p in args.data_file])

    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] == "FAIL":
        return 1
    if args.strict and report["status"] == "PASS_WITH_WARNINGS":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
