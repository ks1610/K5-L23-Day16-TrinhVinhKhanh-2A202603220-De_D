"""Reproducible coverage-gap and near-duplicate audit pipeline for Day 16 Track D."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

import imagehash
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent

# Ground-truth visually verified near-duplicate pairs (undirected sorted tuples).
VERIFIED_NEAR_DUPLICATES: Set[Tuple[str, str]] = {
    ("img-01", "img-02"),
    ("img-04", "img-05"),
    ("img-06", "img-07"),
    ("img-06", "img-08"),
    ("img-07", "img-08"),
    ("img-19", "img-20"),
    ("img-21", "img-22"),
    ("img-23", "img-24"),
    ("img-29", "img-30"),
    ("img-45", "img-46"),
}

HIGHLIGHT_PAIRS: List[Tuple[str, str, str]] = [
    ("img-19", "img-20", "TP (aHash=2): Cung canh dem, gan trung"),
    ("img-21", "img-22", "TP (aHash=7): Anh goc vs ban crop"),
    ("img-03", "img-38", "FP GOP SAI (aHash=5): Manila quang vs NZ suong"),
    ("img-25", "img-36", "FP GOP SAI (aHash=7): Dunedin mua vs Bagante suong"),
    ("img-23", "img-24", "FN BO SOT (aHash=17): Giao lo dem panorama"),
    ("img-29", "img-30", "FN BO SOT (aHash=27): Mua dem Vicosa loa den"),
]


def get_font(size: int = 14) -> ImageFont.ImageFont:
    """Load default font at requested size (Pillow >= 10) with safe fallback."""
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def load_csv(path: Path) -> List[Dict[str, str]]:
    """Load a UTF-8 CSV file as a list of row dicts."""
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fieldnames: List[str], rows: Iterable[Dict[str, object]]) -> None:
    """Write rows to a UTF-8 CSV file with exact column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def verify_checksums(manifest_rows: List[Dict[str, str]], root: Path = ROOT_DIR) -> Tuple[int, List[str]]:
    """Verify SHA-256 checksums of local image files against data_manifest.csv."""
    files_by_stem = {p.stem: p for p in (root / "data" / "images").iterdir() if p.is_file()}
    mismatches: List[str] = []
    verified = 0
    for row in manifest_rows:
        sid = row["sample_id"]
        path = files_by_stem.get(sid)
        if path is None:
            mismatches.append(f"{sid}: missing local image")
            continue
        actual = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != row["checksum"]:
            mismatches.append(f"{sid}: expected {row['checksum']}, got {actual}")
        else:
            verified += 1
    return verified, mismatches


def compute_hashes_and_clusters(
    sample_ids: List[str],
    root: Path,
    hash_size: int,
    max_hamming: int,
) -> Tuple[
    Dict[str, Dict[str, imagehash.ImageHash]],
    Dict[Tuple[str, str], int],
    Set[Tuple[str, str]],
    Dict[str, str],
]:
    """Compute aHash/dHash/pHash and union-find clusters for aHash <= max_hamming."""
    files_by_stem = {p.stem: p for p in (root / "data" / "images").iterdir() if p.is_file()}
    hashes: Dict[str, Dict[str, imagehash.ImageHash]] = {}
    for sid in sample_ids:
        with Image.open(files_by_stem[sid]) as img:
            rgb = img.convert("RGB")
            hashes[sid] = {
                "ahash": imagehash.average_hash(rgb, hash_size=hash_size),
                "dhash": imagehash.dhash(rgb, hash_size=hash_size),
                "phash": imagehash.phash(rgb, hash_size=hash_size),
            }

    parent = {sid: sid for sid in sample_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    pair_distances: Dict[Tuple[str, str], int] = {}
    grouped_pairs: Set[Tuple[str, str]] = set()
    ordered = sorted(sample_ids)
    for i in range(len(ordered)):
        for j in range(i + 1, len(ordered)):
            a, b = ordered[i], ordered[j]
            dist = int(hashes[a]["ahash"] - hashes[b]["ahash"])
            pair_distances[(a, b)] = dist
            if dist <= max_hamming:
                grouped_pairs.add((a, b))
                union(a, b)

    clusters = {sid: f"ahash-cluster-{find(sid)}" for sid in sample_ids}
    return hashes, pair_distances, grouped_pairs, clusters


def select_audit_pairs(
    pair_distances: Dict[Tuple[str, str], int],
    obs_by_id: Dict[str, Dict[str, str]],
    config: Dict[str, object],
) -> List[Tuple[str, str]]:
    """Deterministically select pairs to audit based on config.json rules."""
    max_h = int(config["hash"]["max_hamming"])
    b_low, b_high = config["audit"]["boundary_band"]
    include_grouped = bool(config["audit"]["include_all_grouped"])
    include_same_scene = bool(config["audit"]["include_all_same_scene"])

    selected: Set[Tuple[str, str]] = set()
    for (a, b), dist in pair_distances.items():
        if include_grouped and dist <= max_h:
            selected.add((a, b))
        elif b_low <= dist <= b_high:
            selected.add((a, b))
        if include_same_scene:
            sa, sb = obs_by_id[a]["scene_id"], obs_by_id[b]["scene_id"]
            if sa != "unknown" and sa == sb:
                selected.add((a, b))
    return sorted(selected)


def render_pair_image(
    left_id: str,
    right_id: str,
    files_by_stem: Dict[str, Path],
    obs_by_id: Dict[str, Dict[str, str]],
    ahash_dist: int,
    dhash_dist: int,
    grouped: bool,
    near_dup: bool,
    out_path: Path,
) -> None:
    """Render a labeled side-by-side comparison JPEG for one audited pair."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (760, 300), (20, 23, 28))
    draw = ImageDraw.Draw(canvas)
    font_title = get_font(15)
    font_sub = get_font(13)

    if grouped and near_dup:
        status_label, status_color = "TP (Dung: gop gan trung)", (115, 225, 135)
    elif grouped and not near_dup:
        status_label, status_color = "FP (Ca gop sai)", (255, 105, 105)
    elif not grouped and near_dup:
        status_label, status_color = "FN (Bo sot gan trung)", (255, 210, 90)
    else:
        status_label, status_color = "TN (Khong gop / Khong trung)", (175, 195, 220)

    header = (
        f"{left_id} <-> {right_id} | aHash={ahash_dist}, dHash={dhash_dist} | "
        f"grouped={str(grouped).lower()}, near_dup={str(near_dup).lower()} | {status_label}"
    )
    draw.text((14, 10), header, fill=status_color, font=font_title)

    for idx, sid in enumerate((left_id, right_id)):
        x0 = 14 + idx * 376
        with Image.open(files_by_stem[sid]) as im:
            thumb = im.convert("RGB")
            thumb.thumbnail((356, 225))
            canvas.paste(thumb, (x0, 42))
        meta = obs_by_id[sid]
        draw.text(
            (x0, 274),
            f"{sid} | cell={meta['cell_id']} | scene={meta['scene_id']}",
            fill=(220, 225, 235),
            font=font_sub,
        )
    canvas.save(out_path, quality=90)


def render_highlights(files_by_stem: Dict[str, Path], out_path: Path) -> None:
    """Render overview montage of key TP, FP, and FN pairs."""
    row_h = 195
    canvas = Image.new("RGB", (760, row_h * len(HIGHLIGHT_PAIRS) + 16), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)
    font = get_font(14)
    for idx, (a, b, caption) in enumerate(HIGHLIGHT_PAIRS):
        y = idx * row_h + 10
        for col, sid in enumerate((a, b)):
            with Image.open(files_by_stem[sid]) as im:
                thumb = im.convert("RGB")
                thumb.thumbnail((345, 148))
                canvas.paste(thumb, (16 + col * 376, y + 32))
        color = (120, 235, 140) if "TP" in caption else ((255, 110, 110) if "FP" in caption else (255, 210, 90))
        draw.text((16, y + 6), f"{a} <-> {b} | {caption}", fill=color, font=font)
    canvas.save(out_path, quality=92)


def render_figures(
    cell_report: List[Dict[str, object]],
    pair_distances: Dict[Tuple[str, str], int],
    obs_by_id: Dict[str, Dict[str, str]],
    max_hamming: int,
    figures_dir: Path,
) -> None:
    """Render summary bar chart, 2x3 coverage heatmap, and Hamming distribution."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    font_h = get_font(18)
    font_m = get_font(14)
    font_s = get_font(12)

    # 1. Coverage comparison bar chart
    target_val = max(int(c["target"]) for c in cell_report)
    peak_val = max(
        [target_val]
        + [int(c["baseline_images"]) for c in cell_report]
        + [int(c["ahash_clusters"]) for c in cell_report]
    )
    max_val = ((peak_val + 3) // 2) * 2

    w, h = 920, 480
    img = Image.new("RGB", (w, h), (250, 251, 253))
    draw = ImageDraw.Draw(img)
    draw.text((28, 18), f"So sanh Baseline (Anh tho) vs Proposed (Canh xac minh) vs Cum aHash<={max_hamming}", fill=(25, 32, 44), font=font_h)

    legend_items = [
        ("Baseline (Anh)", (91, 143, 249)),
        ("Proposed (Canh xac minh)", (38, 166, 154)),
        (f"Cum aHash<={max_hamming}", (246, 189, 22)),
        (f"Chi tieu (target={target_val})", (220, 53, 69)),
    ]
    lx = 28
    for label, col in legend_items:
        draw.rectangle([lx, 52, lx + 16, 66], fill=col)
        draw.text((lx + 22, 50), label, fill=(45, 52, 64), font=font_s)
        lx += 205

    chart_l, chart_r, chart_t, chart_b = 70, 880, 95, 410
    tick_step = 2 if max_val <= 16 else 4
    for tick in range(0, max_val + 1, tick_step):
        y = chart_b - int((tick / max_val) * (chart_b - chart_t))
        draw.line([(chart_l, y), (chart_r, y)], fill=(225, 229, 236), width=1)
        draw.text((34, y - 7), str(tick), fill=(90, 98, 112), font=font_s)
    draw.line([(chart_l, chart_t), (chart_l, chart_b), (chart_r, chart_b)], fill=(80, 88, 100), width=2)

    target_y = chart_b - int((target_val / max_val) * (chart_b - chart_t))
    for x_dash in range(chart_l, chart_r, 12):
        draw.line([(x_dash, target_y), (min(x_dash + 7, chart_r), target_y)], fill=(220, 53, 69), width=2)

    group_w = (chart_r - chart_l) // len(cell_report)
    bar_w = 28
    for idx, c in enumerate(cell_report):
        gx = chart_l + idx * group_w + 18
        vals = [
            (int(c["baseline_images"]), (91, 143, 249)),
            (int(c["proposed_scenes"]), (38, 166, 154)),
            (int(c["ahash_clusters"]), (246, 189, 22)),
        ]
        for b_idx, (val, col) in enumerate(vals):
            bx0 = gx + b_idx * (bar_w + 6)
            by0 = chart_b - int((val / max_val) * (chart_b - chart_t))
            draw.rectangle([bx0, by0, bx0 + bar_w, chart_b], fill=col)
            draw.text((bx0 + 6, by0 - 16), str(val), fill=(30, 35, 45), font=font_s)
        cid = str(c["cell_id"])
        tag = f"{cid}*" if c["hidden_gap"] else cid
        draw.text((gx + 4, chart_b + 10), tag, fill=(25, 32, 44), font=font_m)
        draw.text((gx + 4, chart_b + 30), f"thieu: {c['missing_scenes']}", fill=(180, 45, 55), font=font_s)

    hidden_cells = ", ".join(str(c["cell_id"]) for c in cell_report if c["hidden_gap"])
    draw.text((28, 454), f"* Lo hong an (Baseline >= {target_val} anh nhung Proposed < {target_val} canh): {hidden_cells}", fill=(160, 45, 55), font=font_s)
    img.save(figures_dir / "coverage_comparison.png")

    # 2. 2x3 Gap Heatmap
    hm = Image.new("RGB", (760, 400), (250, 251, 253))
    hdraw = ImageDraw.Draw(hm)
    hdraw.text((24, 16), "Ma tran do phu theo truc Thoi diem x Thoi tiet (Canh xac minh / Chi tieu)", fill=(25, 32, 44), font=font_h)

    cols = ["quang", "mua", "suong"]
    rows_lbl = ["ngay", "dem"]
    cell_map = {c["cell_id"]: c for c in cell_report}
    for j, w_lbl in enumerate(cols):
        hdraw.text((175 + j * 195, 58), f"thoi_tiet = {w_lbl}", fill=(50, 58, 70), font=font_m)
    for i, t_lbl in enumerate(rows_lbl):
        hdraw.text((24, 145 + i * 140), f"thoi_diem\n= {t_lbl}", fill=(50, 58, 70), font=font_m)
        for j, w_lbl in enumerate(cols):
            cid = f"{t_lbl}_{w_lbl}"
            c = cell_map[cid]
            pct = float(c["coverage_pct"])
            if pct >= 100:
                bg = (209, 242, 225)
            elif pct >= 60:
                bg = (255, 243, 205)
            elif pct > 0:
                bg = (254, 226, 206)
            else:
                bg = (248, 215, 218)
            x0, y0 = 135 + j * 195, 90 + i * 140
            hdraw.rectangle([x0, y0, x0 + 180, y0 + 122], fill=bg, outline=(120, 130, 145), width=2)
            hdraw.text((x0 + 12, y0 + 10), cid, fill=(25, 32, 44), font=font_m)
            hdraw.text((x0 + 12, y0 + 36), f"Canh: {c['proposed_scenes']}/{c['target']} ({pct:.1f}%)", fill=(25, 32, 44), font=font_s)
            hdraw.text((x0 + 12, y0 + 58), f"Anh tho: {c['baseline_images']}", fill=(60, 68, 82), font=font_s)
            hdraw.text((x0 + 12, y0 + 80), f"Thieu: {c['missing_scenes']} canh", fill=(165, 35, 45), font=font_m)
    hm.save(figures_dir / "gap_heatmap.png")

    # 3. Hamming distance distribution (Same-scene vs Cross-scene)
    bins = list(range(0, 42, 3))
    same_counts = [0] * len(bins)
    cross_counts = [0] * len(bins)
    cross_false_merges = 0
    for (a, b), dist in pair_distances.items():
        sa, sb = obs_by_id[a]["scene_id"], obs_by_id[b]["scene_id"]
        b_idx = min(dist // 3, len(bins) - 1)
        if sa != "unknown" and sa == sb:
            same_counts[b_idx] += 1
        else:
            cross_counts[b_idx] += 1
            if dist <= max_hamming:
                cross_false_merges += 1

    total_same = sum(same_counts)
    total_cross = sum(cross_counts)

    hd = Image.new("RGB", (860, 420), (250, 251, 253))
    hddraw = ImageDraw.Draw(hd)
    hddraw.text((24, 16), "Phan bo khoang cach aHash Hamming (Cung canh vs Khac canh)", fill=(25, 32, 44), font=font_h)
    hddraw.rectangle([26, 50, 42, 64], fill=(38, 166, 154))
    hddraw.text((48, 48), f"Cung scene_id ({total_same} cap)", fill=(45, 52, 64), font=font_s)
    hddraw.rectangle([220, 50, 236, 64], fill=(239, 83, 80))
    hddraw.text((242, 48), f"Khac scene_id (co {cross_false_merges} cap gop sai <={max_hamming})", fill=(45, 52, 64), font=font_s)

    cl, cr, ct, cb = 70, 820, 90, 360
    hddraw.line([(cl, ct), (cl, cb), (cr, cb)], fill=(80, 88, 100), width=2)
    step_w = (cr - cl) // len(bins)
    for idx, b_start in enumerate(bins):
        same_pct = (same_counts[idx] / total_same) * 100 if total_same else 0.0
        cross_pct = (cross_counts[idx] / total_cross) * 100 if total_cross else 0.0
        bx = cl + idx * step_w + 6
        max_pct = 30.0
        sh = int((min(same_pct, max_pct) / max_pct) * (cb - ct))
        ch = int((min(cross_pct, max_pct) / max_pct) * (cb - ct))
        hddraw.rectangle([bx, cb - sh, bx + 18, cb], fill=(38, 166, 154))
        hddraw.rectangle([bx + 20, cb - ch, bx + 38, cb], fill=(239, 83, 80))
        hddraw.text((bx + 2, cb + 8), f"{b_start}-{b_start+2}", fill=(60, 68, 82), font=font_s)
        if same_counts[idx] > 0:
            hddraw.text((bx + 2, cb - sh - 15), str(same_counts[idx]), fill=(20, 110, 100), font=font_s)

    thresh_x = cl + int(((max_hamming + 1) / 3) * step_w)
    hddraw.line([(thresh_x, ct), (thresh_x, cb)], fill=(30, 30, 30), width=2)
    hddraw.text((thresh_x + 6, ct + 6), f"Nguong <= {max_hamming}", fill=(30, 30, 30), font=font_m)
    hddraw.text((24, 392), "Truc Y: ty le phan tram (%) tren tung nhom cap; so tren cot xanh la so cap cung scene_id.", fill=(80, 88, 100), font=font_s)
    hd.save(figures_dir / "hamming_distribution.png")


def run_pipeline(root: Path = ROOT_DIR, sync_outputs: bool = False) -> Dict[str, object]:
    """Run checksum audit, perceptual hashing, coverage gap analysis, and export evidence."""
    config = json.loads((root / "config.json").read_text(encoding="utf-8"))
    submission = json.loads((root / "submission.json").read_text(encoding="utf-8"))
    manifest = load_csv(root / "data_manifest.csv")
    quota_rows = load_csv(root / "evidence" / "quota.csv")
    obs_rows = load_csv(root / "evidence" / "observations.csv")

    verified_files, checksum_errors = verify_checksums(manifest, root)
    obs_by_id = {r["sample_id"]: r for r in obs_rows}
    sample_ids = [r["sample_id"] for r in manifest]
    files_by_stem = {p.stem: p for p in (root / "data" / "images").iterdir() if p.is_file()}

    hash_size = int(config["hash"]["hash_size"])
    max_hamming = int(config["hash"]["max_hamming"])
    hashes, pair_distances, grouped_pairs, ahash_clusters = compute_hashes_and_clusters(
        sample_ids, root, hash_size, max_hamming
    )

    audit_pairs = select_audit_pairs(pair_distances, obs_by_id, config)
    pairs_csv_path = root / "evidence" / "pairs.csv"

    if sync_outputs:
        existing_labels: Dict[Tuple[str, str], bool] = {}
        if pairs_csv_path.exists():
            for row in load_csv(pairs_csv_path):
                existing_labels[tuple(sorted((row["left_id"], row["right_id"])))] = row["near_duplicate"] == "true"

        pair_out_rows = []
        for a, b in audit_pairs:
            grouped = (a, b) in grouped_pairs
            near_dup = existing_labels.get((a, b), (a, b) in VERIFIED_NEAR_DUPLICATES)
            rel_img = f"evidence/pairs/{a}__{b}.jpg"
            render_pair_image(
                a, b, files_by_stem, obs_by_id,
                pair_distances[(a, b)],
                int(hashes[a]["dhash"] - hashes[b]["dhash"]),
                grouped, near_dup, root / rel_img,
            )
            pair_out_rows.append({
                "left_id": a,
                "right_id": b,
                "grouped": "true" if grouped else "false",
                "near_duplicate": "true" if near_dup else "false",
                "reference": rel_img,
            })
        write_csv(pairs_csv_path, ["left_id", "right_id", "grouped", "near_duplicate", "reference"], pair_out_rows)
        render_highlights(files_by_stem, root / "evidence" / "pair_highlights.jpg")

    pair_rows = load_csv(pairs_csv_path)
    pair_mismatches: List[str] = []
    tp = fp = fn = tn = 0
    boundary_total = boundary_near_dup = 0
    b_low, b_high = config["audit"]["boundary_band"]

    for r in pair_rows:
        pair = tuple(sorted((r["left_id"], r["right_id"])))
        algo_grouped = pair in grouped_pairs
        csv_grouped = r["grouped"] == "true"
        if algo_grouped != csv_grouped:
            pair_mismatches.append(f"{pair}: csv grouped={csv_grouped}, algo={algo_grouped}")
        near_dup = r["near_duplicate"] == "true"
        if csv_grouped and near_dup:
            tp += 1
        elif csv_grouped and not near_dup:
            fp += 1
        elif not csv_grouped and near_dup:
            fn += 1
        else:
            tn += 1

        dist = pair_distances[pair]
        if b_low <= dist <= b_high:
            boundary_total += 1
            if near_dup:
                boundary_near_dup += 1

    cell_images: Dict[str, List[str]] = defaultdict(list)
    cell_scenes: Dict[str, Set[str]] = defaultdict(set)
    cell_ahash_clusters: Dict[str, Set[str]] = defaultdict(set)
    unknown_rows: List[Dict[str, str]] = []

    for r in obs_rows:
        cid, sid, scid = r["cell_id"], r["sample_id"], r["scene_id"]
        if cid == "unknown":
            unknown_rows.append(r)
            continue
        cell_images[cid].append(sid)
        if scid != "unknown":
            cell_scenes[cid].add(scid)
        cell_ahash_clusters[cid].add(ahash_clusters[sid])

    cell_report: List[Dict[str, object]] = []
    total_target = total_images_known = total_scenes_known = 0
    total_missing_proposed = total_missing_baseline = 0
    cells_met_baseline = cells_met_proposed = 0

    for q in quota_rows:
        cid = q["cell_id"]
        target = int(q["target"])
        img_count = len(cell_images[cid])
        scene_count = len(cell_scenes[cid])
        ahash_count = len(cell_ahash_clusters[cid])
        missing_prop = max(0, target - scene_count)
        missing_base = max(0, target - img_count)
        hidden_gap = img_count >= target and scene_count < target

        total_target += target
        total_images_known += img_count
        total_scenes_known += scene_count
        total_missing_proposed += missing_prop
        total_missing_baseline += missing_base
        if img_count >= target:
            cells_met_baseline += 1
        if scene_count >= target:
            cells_met_proposed += 1

        cell_report.append({
            "cell_id": cid,
            "target": target,
            "baseline_images": img_count,
            "proposed_scenes": scene_count,
            "ahash_clusters": ahash_count,
            "missing_by_baseline": missing_base,
            "missing_scenes": missing_prop,
            "coverage_pct": round((scene_count / target) * 100, 1) if target else 0.0,
            "inflation_ratio": round(img_count / scene_count, 2) if scene_count else None,
            "hidden_gap": hidden_gap,
        })

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    results: Dict[str, object] = {
        "group_id": submission["group_id"],
        "pool": submission["protocol"]["pool"],
        "config_hash": f"{config['hash']['function']}(hash_size={hash_size}, max_hamming={max_hamming})",
        "total_manifest": len(manifest),
        "verified_checksums": verified_files,
        "checksum_errors": checksum_errors,
        "pair_mismatches": pair_mismatches,
        "pair_metrics": {
            "checked_pairs": len(pair_rows),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "false_merge_rate": round(fp / (tp + fp), 4) if (tp + fp) else 0.0,
            "boundary_band_pairs": boundary_total,
            "boundary_near_duplicate": boundary_near_dup,
        },
        "summary": {
            "total_images_all": len(obs_rows),
            "total_images_known_cells": total_images_known,
            "redundant_images_known_cells": total_images_known - total_scenes_known,
            "unknown_images": len(unknown_rows),
            "total_target_scenes": total_target,
            "total_verified_scenes_known_cells": total_scenes_known,
            "total_missing_by_baseline": total_missing_baseline,
            "total_missing_scenes": total_missing_proposed,
            "cells_met_baseline": cells_met_baseline,
            "cells_met_proposed": cells_met_proposed,
            "total_cells": len(quota_rows),
            "overall_coverage_pct": round((total_scenes_known / total_target) * 100, 1),
        },
        "cells": cell_report,
        "unknown_rows": unknown_rows,
    }

    if sync_outputs:
        write_csv(
            root / "evidence" / "cell_summary.csv",
            [
                "cell_id", "target", "baseline_images", "proposed_scenes",
                "ahash_clusters", "missing_by_baseline", "missing_scenes",
                "coverage_pct", "inflation_ratio", "hidden_gap",
            ],
            cell_report,
        )
        cluster_rows = [
            {
                "sample_id": r["sample_id"],
                "cell_id": r["cell_id"],
                "verified_scene_id": r["scene_id"],
                "ahash_cluster_id": ahash_clusters[r["sample_id"]],
                "ahash_hex": str(hashes[r["sample_id"]]["ahash"]),
                "dhash_hex": str(hashes[r["sample_id"]]["dhash"]),
                "phash_hex": str(hashes[r["sample_id"]]["phash"]),
            }
            for r in obs_rows
        ]
        write_csv(
            root / "evidence" / "clusters.csv",
            ["sample_id", "cell_id", "verified_scene_id", "ahash_cluster_id", "ahash_hex", "dhash_hex", "phash_hex"],
            cluster_rows,
        )
        (root / "evidence" / "grouping_metrics.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        render_figures(cell_report, pair_distances, obs_by_id, max_hamming, root / "evidence" / "figures")

    return results


def analyze(root: Path = ROOT_DIR) -> Dict[str, object]:
    """Read-only analysis entrypoint used by CLI and pytest."""
    return run_pipeline(root=root, sync_outputs=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze coverage gaps for Day 16 Track D.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary instead of text table.")
    parser.add_argument("--sync", action="store_true", help="Regenerate evidence CSVs, metrics JSON, pair images, and figures.")
    args = parser.parse_args()

    res = run_pipeline(ROOT_DIR, sync_outputs=args.sync)
    if res["checksum_errors"] or res["pair_mismatches"]:
        raise SystemExit(f"Verification errors: checksum={res['checksum_errors']}, pairs={res['pair_mismatches']}")

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    s = res["summary"]
    pm = res["pair_metrics"]
    print(f"Pool: {res['pool']} | Group: {res['group_id']} | Hash: {res['config_hash']}")
    print(f"Checksums verified: {res['verified_checksums']}/{res['total_manifest']}")
    print(
        f"Known cells: {s['total_images_known_cells']} images -> "
        f"{s['total_verified_scenes_known_cells']} verified scenes / {s['total_target_scenes']} target "
        f"({s['overall_coverage_pct']}%) | Missing: {s['total_missing_scenes']} | "
        f"Cells met: {s['cells_met_proposed']}/{s['total_cells']} (vs baseline {s['cells_met_baseline']}/{s['total_cells']}) | "
        f"Unknown: {s['unknown_images']}"
    )
    print(
        f"Audit ({pm['checked_pairs']} pairs): TP={pm['tp']}, FP={pm['fp']}, FN={pm['fn']}, TN={pm['tn']} | "
        f"Precision={pm['precision']:.1%}, Recall={pm['recall']:.1%}, Boundary(9-10)={pm['boundary_near_duplicate']}/{pm['boundary_band_pairs']}"
    )
    print("\ncell_id     | target | imgs | scenes | aHash_cls | missing | coverage | hidden_gap")
    print("-" * 82)
    for c in res["cells"]:
        print(
            f"{c['cell_id']:11s} | {c['target']:6d} | {c['baseline_images']:4d} | "
            f"{c['proposed_scenes']:6d} | {c['ahash_clusters']:9d} | {c['missing_scenes']:7d} | "
            f"{c['coverage_pct']:6.1f}% | {str(c['hidden_gap'])}"
        )


if __name__ == "__main__":
    main()
