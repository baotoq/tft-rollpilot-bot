from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import subprocess
import sys
import pytest

BASE = Path(__file__).resolve().parents[2]
spec = spec_from_file_location("release_check", BASE / "scripts/release_check.py")
gate = module_from_spec(spec)
spec.loader.exec_module(gate)


def test_missing_corpus_is_a_failing_release_check(tmp_path):
    run = subprocess.run([sys.executable, str(BASE / "scripts/release_check.py"),
                          "--json", "--fixtures", str(tmp_path), "--profile", str(tmp_path / "absent")],
                         check=False, capture_output=True, text=True)
    assert run.returncode == 1 and not run.stderr
    body = json.loads(run.stdout)
    assert body["status"] == "blocked" and not body["published"]
    assert {"calibration", "profile", "acceptance"} <= set(body["missing"])
    assert not any(g["passed"] for g in body["gates"].values())


def test_marker_profile_cannot_be_promoted(tmp_path, installed_cli):
    demo = tmp_path / "private"
    assert installed_cli("demo", demo).returncode == 0
    for folder in ("calibration", "acceptance"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "manifest.json").write_text("{}")
    result = gate.check(demo / "profile.json", tmp_path, tmp_path / "review.json", tmp_path / "proof")
    assert result["status"] == "blocked" and "Synthetic" in result["gates"]["baseline"]["detail"]


def test_reencoded_duplicate_can_never_count_twice(tmp_path, installed_cli):
    from hashlib import sha256
    from PIL import Image
    demo = tmp_path / "private"
    assert installed_cli("demo", demo).returncode == 0
    original = demo / "shop.png"
    copy = demo / "another.png"
    with Image.open(original) as img:
        img.save(copy, compress_level=0)
    assert original.read_bytes() != copy.read_bytes()

    def record(path):
        return {"path": path.name, "sha256": sha256(path.read_bytes()).hexdigest()}

    fingerprints = set()
    gate.png(demo, record(original), fingerprints)
    with pytest.raises(ValueError, match="Repeated pixels"):
        gate.png(demo, record(copy), fingerprints)


@pytest.mark.parametrize("reason_correct", [3, 4, 5])
def test_first_use_scores_participants_not_individual_answers(reason_correct):
    people = [{"id": f"person-{i}", "first_use_uncoached": True, "responses": {
        name: {"slots": positions, "explanation": "test response", "reason_verified": i < reason_correct}
        for name, positions in {"match": [1, 4], "known": [1, 2, 3, 4, 5], "uncertain": [2]}.items()
    }} for i in range(5)]
    if reason_correct >= 4:
        gate.first_use(people)
        people[1]["id"] = people[0]["id"]
        with pytest.raises(ValueError, match="distinct"):
            gate.first_use(people)
    else:
        with pytest.raises(ValueError, match="four"):
            gate.first_use(people)
