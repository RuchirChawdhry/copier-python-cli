"""Check the developer doctor without modifying the project environment."""

import runpy
import sys
from pathlib import Path


def test_empty_checkout_reports_actionable_failures(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("UV_PROJECT_ENVIRONMENT", raising=False)
    doctor = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/dev_doctor.py"))
    checks = {check.name: check for check in doctor["inspect"](tmp_path)}
    assert set(checks) == {
        "python",
        "uv",
        "venv",
        "lockfile",
        "git_hooks",
        "ruff",
        "pytest",
        "package_import",
        "console_script",
        "git",
    }
    for name in checks.keys() - {"uv"}:
        assert not checks[name].ok
        assert checks[name].remediation
    assert not (tmp_path / ".venv").exists()
    assert not (tmp_path / "uv.lock").exists()


def test_python_check_reads_project_pin(tmp_path) -> None:
    doctor = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/dev_doctor.py"))
    pin = tmp_path / ".python-version"
    interpreter = tmp_path / "missing-python"
    pin.write_text(f"{sys.version_info.major}.{sys.version_info.minor}\n", encoding="utf-8")
    assert doctor["python_check"](tmp_path, interpreter).ok
    pin.write_text("0.0.1\n", encoding="utf-8")
    check = doctor["python_check"](tmp_path, interpreter)
    assert not check.ok
    assert "uv python install 0.0.1" in check.remediation
