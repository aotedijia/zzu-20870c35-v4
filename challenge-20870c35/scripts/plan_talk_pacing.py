#!/usr/bin/env python3
"""Audience- & Time-Budgeted Academic Talk Pacing Planner.

Deterministically computes a verifiable slide budget, section time allocation (in seconds),
main-deck vs. Q&A backup split, speaking-rate word/character budgets, jargon policy, and
4-axis Q&A anticipation priorities for a given audience type and talk duration.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, Optional


def load_matrix() -> Dict[str, Any]:
    p = Path(__file__).resolve().parent.parent / "references" / "audience_pacing_matrix.json"
    return json.loads(p.read_text(encoding="utf-8"))


def normalize_audience(raw: str, profiles: Dict[str, Any]) -> str:
    r = raw.strip().lower().replace("-", "_").replace(" ", "_")
    if r in profiles:
        return r
    alias_map = {
        "group": "group_meeting",
        "lab": "group_meeting",
        "组会": "group_meeting",
        "课题组": "group_meeting",
        "导师": "group_meeting",
        "conference": "peer_conference",
        "peer": "peer_conference",
        "学术会议": "peer_conference",
        "学术报告": "peer_conference",
        "大会": "peer_conference",
        "同行": "peer_conference",
        "defense": "thesis_defense",
        "thesis": "thesis_defense",
        "答辩": "thesis_defense",
        "开题": "thesis_defense",
        "中期": "thesis_defense",
        "grant": "grant_review",
        "review": "grant_review",
        "评审": "grant_review",
        "基金": "grant_review",
        "项目": "grant_review",
        "申请": "grant_review",
        "立项": "grant_review",
        "结题": "grant_review",
        "general": "interdisciplinary",
        "跨学科": "interdisciplinary",
        "交叉": "interdisciplinary",
        "科普": "interdisciplinary",
        "大众": "interdisciplinary",
        "通俗": "interdisciplinary",
    }
    for k, v in alias_map.items():
        if k in r:
            return v
    return "peer_conference"


def build_pacing_plan(
    audience_raw: str,
    duration_minutes: float,
    goal: str,
    min_slides: Optional[int] = None,
    max_slides: Optional[int] = None,
    exact_slides: Optional[int] = None,
    paper_extracted: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    matrix = load_matrix()
    profiles = matrix["audience_profiles"]
    rates = matrix["speaking_rate"]
    aud_key = normalize_audience(audience_raw, profiles)
    prof = profiles[aud_key]

    total_sec = int(round(duration_minutes * 60))
    sps_lo, sps_hi = prof["seconds_per_slide"]
    mid_sps = (sps_lo + sps_hi) / 2.0

    # Adaptive title-slide duration (15-35s) so ultra-short 3-min talks stay balanced
    title_sec = min(35, max(15, int(round(total_sec * 0.12))))
    if exact_slides is not None:
        raw_main = max(2, int(exact_slides))
    else:
        raw_main = max(4, int(round(total_sec / mid_sps)))
        if min_slides is not None:
            raw_main = max(min_slides, raw_main)
        if max_slides is not None:
            raw_main = min(max_slides, raw_main)

    # Recommend 1-3 backup Q&A slides depending on talk length (never counted in main talk clock)
    rec_backup = 1 if duration_minutes <= 6 else (2 if duration_minutes <= 15 else 3)
    if exact_slides is not None:
        slide_limit_note = (
            f"Exact main slide count fixed at {raw_main}; verify whether the prompt's slide count covers main+backup combined before adding {rec_backup} backup slide(s)."
        )
    elif max_slides is not None:
        slide_limit_note = (
            f"Hard max_slides={max_slides} set for main deck; verify whether prompt's slide limit covers main+backup combined before adding {rec_backup} backup slide(s)."
        )
    else:
        slide_limit_note = None

    weights = prof["section_time_weights"]
    sec_names = list(weights.keys())
    content_slots = max(1, raw_main - 1)

    # Exact largest-remainder slide allocation so 1 + sum(recommended_slides) == recommended_main_slides ALWAYS!
    if content_slots >= len(sec_names):
        slide_alloc = {s: 1 for s in sec_names}
        leftover = content_slots - len(sec_names)
        raw_extra = {s: leftover * float(weights[s]) for s in sec_names}
        for s in sec_names:
            slide_alloc[s] += int(math.floor(raw_extra[s]))
        rem = content_slots - sum(slide_alloc.values())
        for s in sorted(sec_names, key=lambda k: (raw_extra[k] - math.floor(raw_extra[k])), reverse=True)[:rem]:
            slide_alloc[s] += 1
    else:
        slide_alloc = {s: 0 for s in sec_names}
        for s in sorted(sec_names, key=lambda k: float(weights[k]), reverse=True)[:content_slots]:
            slide_alloc[s] = 1

    section_budgets = {}
    remaining_sec = max(60, total_sec - title_sec)
    allocated_sum = title_sec
    for idx, sname in enumerate(sec_names):
        if idx == len(sec_names) - 1:
            sec_s = max(20, total_sec - allocated_sum)
        else:
            sec_s = max(20, int(round(remaining_sec * float(weights[sname]))))
            allocated_sum += sec_s
        sec_slides = slide_alloc[sname]
        avg_s = round(sec_s / max(1, sec_slides), 1) if sec_slides > 0 else 0.0
        section_budgets[sname] = {
            "weight": weights[sname],
            "allocated_seconds": sec_s,
            "recommended_slides": sec_slides,
            "avg_seconds_per_slide": avg_s,
            "en_spoken_word_budget_per_slide": int(round(avg_s / 60.0 * rates["en_words_per_min"])),
            "zh_spoken_char_budget_per_slide": int(round(avg_s / 60.0 * rates["zh_chars_per_min"])),
        }

    source_summary = None
    if paper_extracted:
        source_summary = {
            "file": paper_extracted.get("file"),
            "page_count": paper_extracted.get("page_count"),
            "headings_detected": len(paper_extracted.get("headings") or []),
            "captions_detected": len(paper_extracted.get("captions") or []),
            "tables_detected": len(paper_extracted.get("tables") or []),
            "images_detected": len(paper_extracted.get("extracted_images") or []),
        }

    return {
        "schema_version": "1.1.0",
        "presentation_goal": goal,
        "verifiable_goal_criteria": [
            f"Align main talk narrative and evidence depth to audience '{prof['label']}' ({prof['prior_knowledge']}).",
            f"Deliver {raw_main} main slide(s) within {total_sec}s (+/-15%), backed by verbatim source references and calibrated evidence strength.",
            f"Close top Q&A axes ({', '.join(prof['priority_qa_axes'][:4])}) via speaker notes and {rec_backup} targeted backup slide(s).",
        ],
        "audience_input": audience_raw,
        "audience_profile_key": aud_key,
        "audience_label": prof["label"],
        "prior_knowledge": prof["prior_knowledge"],
        "duration_minutes": duration_minutes,
        "total_main_seconds": total_sec,
        "recommended_main_slides": raw_main,
        "recommended_backup_slides": rec_backup,
        "slide_limit_note": slide_limit_note,
        "target_seconds_per_slide_range": [sps_lo, sps_hi],
        "jargon_policy": prof["jargon_policy"],
        "triage_rule": prof["triage_rule"],
        "priority_qa_axes": prof["priority_qa_axes"],
        "speaking_rate": rates,
        "title_slide_seconds": title_sec,
        "section_budgets": section_budgets,
        "source_inventory": source_summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute audience- and duration-calibrated academic presentation pacing plan.")
    parser.add_argument("--audience", required=True, help="Audience type (group_meeting, peer_conference, thesis_defense, grant_review, interdisciplinary, or Chinese alias)")
    parser.add_argument("--duration-minutes", type=float, required=True, help="Target main presentation duration in minutes")
    parser.add_argument("--goal", required=True, help="Verifiable presentation objective")
    parser.add_argument("--min-slides", type=int, default=None, help="Optional hard minimum main slide count")
    parser.add_argument("--max-slides", type=int, default=None, help="Optional hard maximum main slide count")
    parser.add_argument("--exact-slides", type=int, default=None, help="Optional exact fixed main slide count required by the prompt")
    parser.add_argument("--paper-extracted", default="", help="Optional paper_extracted.json for source inventory context")
    parser.add_argument("--out", required=True, help="Output pacing_plan.json path")
    args = parser.parse_args()

    paper = json.loads(Path(args.paper_extracted).read_text(encoding="utf-8-sig")) if (args.paper_extracted and Path(args.paper_extracted).exists()) else None
    plan = build_pacing_plan(
        audience_raw=args.audience,
        duration_minutes=args.duration_minutes,
        goal=args.goal,
        min_slides=args.min_slides,
        max_slides=args.max_slides,
        exact_slides=args.exact_slides,
        paper_extracted=paper,
    )
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": "ok",
        "audience_profile": plan["audience_profile_key"],
        "duration_minutes": plan["duration_minutes"],
        "recommended_main_slides": plan["recommended_main_slides"],
        "recommended_backup_slides": plan["recommended_backup_slides"],
        "out": str(out_p),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
