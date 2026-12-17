"""Offline, fail-closed report and profile contract, exercised as an installed program."""
from hashlib import sha256
import json
import shutil

import pytest


def test_review_uses_only_crops_and_escapes_text(installed_cli, software_cases, tmp_path):
    root = software_cases["profile"].parent
    shutil.copytree(root / "templates", tmp_path / "templates")
    profile = tmp_path / "profile.json"
    doc = json.loads(software_cases["profile"].read_text())
    doc["catalog"][0]["name"] = "<b>A & B</b>"
    profile.write_text(json.dumps(doc))
    out = tmp_path / "report.html"
    image = software_cases["match"]
    result = installed_cli(
        "review", image, "--target", "<b>A & B</b>", "--set", "Synthetic",
        "--release", "Synthetic", "--output", out, "--json", profile=profile,
    )
    assert (result.returncode, result.stderr) == (0, "")
    review = json.loads(result.stdout)
    assert review["slots"][1]["state"] == "unknown"
    assert review["matched_slots"] == [1, 4]
    assert review["unknown_slots"] == [2]
    assert "recommendation" not in review
    assert review["sha256"] == sha256(image.read_bytes()).hexdigest()
    page = out.read_text()
    assert page.count("data:image/png;base64,") == 5
    assert "<b>A & B</b>" not in page and "&lt;b&gt;A &amp; B&lt;/b&gt;" in page
    assert str(root) not in page and image.name not in page
    assert "default-src 'none'" in page and "<script" not in page
    assert not any(t in page for t in ("https://", "http://", "Reroll", "roll now"))


@pytest.mark.parametrize(("release", "set_name"), [("old", "Synthetic"), ("Synthetic", "other")])
def test_review_never_interprets_an_incompatible_profile(cli, tmp_path, release, set_name):
    result = cli("review", "missing.png", "--set", set_name, "--release", release,
                 "--output", tmp_path / "r.html", "--json")
    assert (result.returncode, result.stdout) == (2, "")
    assert json.loads(result.stderr)["error"]["code"] == "baseline_mismatch"
    assert not (tmp_path / "r.html").exists()


def test_review_no_overwrite(cli, software_cases, tmp_path):
    out = tmp_path / "keep.html"
    out.write_text("private")
    result = cli("review", software_cases["known"], "--set", "Synthetic", "--release",
                 "Synthetic", "--output", out, "--json")
    assert (result.returncode, result.stdout) == (1, "")
    assert json.loads(result.stderr)["error"]["code"] == "output_error"
    assert out.read_text() == "private"


def test_demo_has_no_hidden_dependency_and_refuses_reuse(installed_cli, tmp_path):
    demo = tmp_path / "demo"
    result = installed_cli("demo", demo, "--json", profile=tmp_path / "missing-profile.json")
    assert (result.returncode, result.stderr) == (0, "")
    assert json.loads(result.stdout)["matched_slots"] == [1, 4]
    assert (demo / "review.html").exists()
    assert (demo / "profile.lock.json").exists()
    result = installed_cli("demo", demo, "--json")
    assert result.returncode == 1 and json.loads(result.stderr)["error"]["code"] == "output_error"


def test_changed_profile_asset_is_not_silently_accepted(installed_cli, tmp_path):
    demo = tmp_path / "demo"
    assert installed_cli("demo", demo).returncode == 0
    profile = demo / "profile.json"
    sample = demo / "shop.png"
    names = json.loads(profile.read_text())["catalog"]
    first, second = (demo / item["reference_crops"][0] for item in names[:2])
    first.write_bytes(second.read_bytes())
    result = installed_cli("inspect", sample, "--json", profile=profile)
    assert result.returncode == 1
    assert json.loads(result.stderr)["error"]["code"] == "profile_error"


def test_untrusted_reference_cannot_resolve_outside_root(installed_cli, software_cases, tmp_path):
    doc = json.loads(software_cases["profile"].read_text())
    (tmp_path / "templates").symlink_to(software_cases["profile"].parent / "templates", target_is_directory=True)
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps(doc))
    result = installed_cli("inspect", software_cases["known"], "--json", profile=profile)
    assert result.returncode == 1 and "profile_error" in result.stderr


def test_non_regular_screenshot_rejected_without_waiting(cli, tmp_path):
    import os
    if not hasattr(os, "mkfifo"):
        pytest.skip("POSIX-only nonregular input")
    target = tmp_path / "pipe"
    os.mkfifo(target)
    result = cli("inspect", target, "--json")
    assert result.returncode == 2
    assert json.loads(result.stderr)["error"]["code"] == "unreadable_image"


def test_compile_local_references_round_trips_and_rejects_missing_empty(installed_cli, tmp_path):
    demo = tmp_path / "fixture"
    assert installed_cli("demo", demo).returncode == 0
    recipe = demo / "recipe.json"
    created = installed_cli("calibrate", recipe, tmp_path / "new", "--json")
    assert (created.returncode, created.stderr) == (0, "")
    assert json.loads(created.stdout)["status"] == "candidate"
    actual = installed_cli("inspect", demo / "shop.png", "--json", profile=tmp_path / "new/profile.json")
    assert [s["state"] for s in json.loads(actual.stdout)["slots"]] == [
        "champion", "unknown", "empty", "champion", "champion"
    ]
    doc = json.loads(recipe.read_text())
    doc["reference_frames"][0]["labels"][2] = None
    recipe.write_text(json.dumps(doc))
    rejected = installed_cli("calibrate", recipe, tmp_path / "invalid", "--json")
    assert rejected.returncode != 0 and not (tmp_path / "invalid").exists()


def test_rejects_unbounded_or_animated_input(cli, tmp_path):
    from PIL import Image

    image = tmp_path / "animated.png"
    first = Image.new("RGB", (1280, 720), (16, 100, 220))
    second = Image.new("RGB", (1280, 720), (221, 120, 16))
    first.save(image, save_all=True, append_images=[second])
    result = cli("inspect", image, "--json")
    assert result.returncode == 2 and json.loads(result.stderr)["error"]["code"] == "unreadable_image"
    oversized = tmp_path / "too-large.png"
    with oversized.open("wb") as handle:
        handle.truncate(8 * 1024 * 1024 + 1)
    result = cli("inspect", oversized, "--json")
    assert result.returncode == 2 and json.loads(result.stderr)["error"]["code"] == "unreadable_image"
