"""Validation tests for Day 16 Track D submission files, config, evidence, and metrics."""

import csv
import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from analyze_coverage import analyze, load_csv  # noqa: E402


def test_submission_json_and_config():
    data = json.loads((ROOT_DIR / "submission.json").read_text(encoding="utf-8"))
    assert data["schema"] == "day16-codex-v1"
    assert data["track"] == "D"
    assert data["status"] == "completed"
    assert data["group_id"] != ""
    proto = data["protocol"]
    assert proto["evaluation_unit"] == "scene"
    assert proto["scene_basis"] == "verified"
    assert proto["coverage_axes"] == ["thoi_diem", "thoi_tiet"]
    assert proto["baseline"]["name"]
    assert proto["proposed"]["name"]

    cfg = json.loads((ROOT_DIR / "config.json").read_text(encoding="utf-8"))
    assert cfg["target_per_cell"] == 10
    assert cfg["hash"]["function"] == "average_hash"
    assert cfg["hash"]["max_hamming"] == 8
    assert (ROOT_DIR / "requirements.txt").exists()


def test_csv_headers_and_referential_integrity():
    manifest = load_csv(ROOT_DIR / "data_manifest.csv")
    quota = load_csv(ROOT_DIR / "evidence" / "quota.csv")
    obs = load_csv(ROOT_DIR / "evidence" / "observations.csv")
    pairs = load_csv(ROOT_DIR / "evidence" / "pairs.csv")

    with (ROOT_DIR / "data_manifest.csv").open("r", encoding="utf-8") as f:
        assert csv.DictReader(f).fieldnames == [
            "sample_id", "source_name", "source_url", "source_version", "source_item_id",
            "access_date", "license_ref", "rights_status", "approved_use",
            "rights_checked_on", "rights_checked_by", "share_allowed",
            "transformations", "checksum", "role", "group_id",
        ]

    with (ROOT_DIR / "evidence" / "quota.csv").open("r", encoding="utf-8") as f:
        assert csv.DictReader(f).fieldnames == ["cell_id", "target"]

    with (ROOT_DIR / "evidence" / "observations.csv").open("r", encoding="utf-8") as f:
        assert csv.DictReader(f).fieldnames == ["sample_id", "cell_id", "scene_id"]

    with (ROOT_DIR / "evidence" / "pairs.csv").open("r", encoding="utf-8") as f:
        assert csv.DictReader(f).fieldnames == ["left_id", "right_id", "grouped", "near_duplicate", "reference"]

    manifest_ids = {r["sample_id"] for r in manifest}
    obs_ids = {r["sample_id"] for r in obs}
    quota_cells = {r["cell_id"] for r in quota}

    assert len(manifest) == 60
    assert manifest_ids == obs_ids
    for r in manifest:
        assert r["rights_status"] == "allowed"
        assert r["share_allowed"] == "yes"
        assert r["checksum"].startswith("sha256:")

    manifest_group = {r["sample_id"]: r["group_id"] for r in manifest}
    for r in obs:
        assert r["cell_id"] in quota_cells | {"unknown"}
        assert r["scene_id"] == manifest_group[r["sample_id"]]

    assert len(pairs) == 38
    for p in pairs:
        assert p["left_id"] in manifest_ids
        assert p["right_id"] in manifest_ids
        assert p["grouped"] in {"true", "false"}
        assert p["near_duplicate"] in {"true", "false"}
        assert (ROOT_DIR / p["reference"]).exists()


def test_analysis_invariants_and_generated_evidence():
    res = analyze(ROOT_DIR)
    assert res["verified_checksums"] == 60
    assert res["checksum_errors"] == []
    assert res["pair_mismatches"] == []

    s = res["summary"]
    assert s["total_images_all"] == 60
    assert s["total_images_known_cells"] == 58
    assert s["redundant_images_known_cells"] == 19
    assert s["unknown_images"] == 2
    assert s["total_target_scenes"] == 60
    assert s["total_verified_scenes_known_cells"] == 39
    assert s["total_missing_scenes"] == 21
    assert s["cells_met_baseline"] == 3
    assert s["cells_met_proposed"] == 1

    pm = res["pair_metrics"]
    assert pm["checked_pairs"] == 38
    assert pm["tp"] == 7
    assert pm["fp"] == 6
    assert pm["fn"] == 3
    assert pm["tn"] == 22
    assert pm["boundary_band_pairs"] == 10
    assert pm["boundary_near_duplicate"] == 1

    cells = {c["cell_id"]: c for c in res["cells"]}
    assert cells["dem_suong"]["baseline_images"] == 0
    assert cells["dem_suong"]["missing_scenes"] == 10
    assert cells["dem_quang"]["hidden_gap"] is True
    assert cells["dem_mua"]["hidden_gap"] is True

    for rel in [
        "evidence/cell_summary.csv",
        "evidence/clusters.csv",
        "evidence/grouping_metrics.json",
        "evidence/pair_highlights.jpg",
        "evidence/figures/coverage_comparison.png",
        "evidence/figures/gap_heatmap.png",
        "evidence/figures/hamming_distribution.png",
    ]:
        assert (ROOT_DIR / rel).exists(), f"Missing generated evidence: {rel}"
