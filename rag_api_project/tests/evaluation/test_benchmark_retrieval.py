"""CLI guards must refuse invalid/overwriting runs before loading a model."""

from pathlib import Path
import subprocess
import sys

import pytest


PROJECT = Path(__file__).resolve().parents[2]


def invoke(*arguments):
    return subprocess.run(
        [sys.executable, "-B", "-m", "scripts.benchmark_retrieval", *arguments],
        cwd=PROJECT, capture_output=True, text=True, timeout=15,
    )


def test_help_needs_no_index_or_model():
    process = invoke("--help")
    assert process.returncode == 0
    assert "--index-dir" in process.stdout and "--source-commit" in process.stdout


@pytest.mark.parametrize("extra,message", [
    (["--repeats", "0"], "--repeats must be positive"),
    (["--source-commit", "invalid"], "--source-commit must be a full Git SHA"),
])
def test_invalid_arguments_fail_before_model_loading(tmp_path, extra, message):
    process = invoke("--index-dir", str(tmp_path / "absent-index"),
                     "--embedding-snapshot", str(tmp_path / "absent-model"),
                     "--output-dir", str(tmp_path / "new-output"),
                     "--source-commit", "0" * 40, *extra)
    assert process.returncode == 2 and message in process.stderr
    assert not (tmp_path / "new-output").exists()


def test_existing_results_are_not_overwritten(tmp_path):
    index, model, output = (tmp_path / name for name in ("index", "model", "output"))
    for path in (index, model, output):
        path.mkdir()
    (index / "chroma.sqlite3").write_bytes(b"not opened")
    (model / "modules.json").write_text("[]", encoding="utf-8")
    marker = output / "existing.json"
    marker.write_bytes(b"preserve this result")
    process = invoke("--index-dir", str(index), "--embedding-snapshot", str(model),
                     "--output-dir", str(output), "--source-commit", "0" * 40)
    assert process.returncode == 2 and "existing results are never overwritten" in process.stderr
    assert marker.read_bytes() == b"preserve this result"
    assert sorted(p.name for p in output.iterdir()) == ["existing.json"]
