from pathlib import Path

import pytest

from solver.geqdsk.output import _git_commit


def test_packaged_git_commit_does_not_require_git_binary(monkeypatch) -> None:
    expected = "a" * 40
    monkeypatch.setenv("OFL_BUILD_GIT_COMMIT", expected)

    def missing(*_args, **_kwargs):
        raise AssertionError("git executable must not be called")

    monkeypatch.setattr("solver.geqdsk.output.subprocess.run", missing)
    assert _git_commit(Path("/nonexistent")) == expected


def test_source_fallback_survives_minimal_image_without_git(monkeypatch) -> None:
    monkeypatch.delenv("OFL_BUILD_GIT_COMMIT", raising=False)

    def missing(*_args, **_kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr("solver.geqdsk.output.subprocess.run", missing)
    assert _git_commit(Path("/nonexistent")) == "unknown"


@pytest.mark.parametrize("value", ["short", "A" * 40, "g" * 40, "a" * 41])
def test_packaged_git_commit_rejects_ambiguous_identity(monkeypatch, value) -> None:
    monkeypatch.setenv("OFL_BUILD_GIT_COMMIT", value)
    with pytest.raises(ValueError, match="full lowercase Git SHA"):
        _git_commit(Path("."))
