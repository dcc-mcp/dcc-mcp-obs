from __future__ import annotations

import hashlib
import json
import os
import runpy
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest
import yaml
from tools import build_standalone

from dcc_mcp_obs import __version__, _standalone_entry

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 CI
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_standalone_routes_sidecar_and_installer_without_system_python(
    monkeypatch,
) -> None:
    calls: list[tuple[str, list[str]]] = []
    monkeypatch.setattr(
        _standalone_entry.server,
        "main",
        lambda argv=None: calls.append(("sidecar", list(argv or []))),
    )
    monkeypatch.setattr(
        _standalone_entry.install_cli,
        "main",
        lambda argv=None: calls.append(("install", list(argv or []))),
    )

    _standalone_entry.main(["dcc-mcp-obs", "--host-pid", "123"])
    _standalone_entry.main(["dcc-mcp-obs", "install", "--dry-run"])

    assert calls == [
        ("sidecar", ["--host-pid", "123"]),
        ("install", ["install", "--dry-run"]),
    ]
    assert sys.executable == _standalone_entry.os.environ["DCC_MCP_PYTHON_EXECUTABLE"]


def test_standalone_installs_its_bundled_native_plugin(tmp_path: Path, monkeypatch) -> None:
    executable = tmp_path / "dcc-mcp-obs.exe"
    plugin = tmp_path / "dcc-mcp-obs-plugin.zip"
    plugin.write_bytes(b"native-plugin")
    manifest = {
        "schema_version": 1,
        "product": "dcc-mcp-obs-standalone",
        "version": __version__,
        "core_version": metadata.version("dcc-mcp-core"),
        "platform": _standalone_entry.install_cli._platform_name(),
        "files": [
            {
                "path": plugin.name,
                "sha256": hashlib.sha256(plugin.read_bytes()).hexdigest(),
                "size": plugin.stat().st_size,
            }
        ],
    }
    (tmp_path / "dcc-mcp-obs-standalone.json").write_text(json.dumps(manifest), encoding="utf-8")
    calls: list[list[str]] = []
    monkeypatch.setattr(_standalone_entry.sys, "executable", str(executable))
    monkeypatch.setattr(
        _standalone_entry.install_cli,
        "main",
        lambda argv=None: calls.append(list(argv or [])),
    )

    _standalone_entry.main(
        ["dcc-mcp-obs.exe", "install-bundled", "--plugin-dir", str(tmp_path / "plugin")]
    )

    assert calls == [
        [
            "install",
            "--plugin-archive",
            str(plugin),
            "--sha256",
            manifest["files"][0]["sha256"],
            "--plugin-dir",
            str(tmp_path / "plugin"),
        ]
    ]


def test_standalone_executes_core_managed_skill_scripts(tmp_path: Path, monkeypatch) -> None:
    script = tmp_path / "skill.py"
    output = tmp_path / "result.json"
    script.write_text(
        "import json, pathlib, sys\npathlib.Path(sys.argv[1]).write_text(json.dumps(sys.argv))\n",
        encoding="utf-8",
    )
    original_argv = list(sys.argv)
    monkeypatch.setattr(runpy, "run_path", runpy.run_path)

    _standalone_entry.main(["dcc-mcp-obs", str(script), str(output), "cue"])

    assert json.loads(output.read_text(encoding="utf-8")) == [
        str(script.resolve()),
        str(output),
        "cue",
    ]
    assert sys.argv == original_argv


def test_pyoxidizer_contract_bundles_adapter_and_dependencies() -> None:
    config = (ROOT / "pyoxidizer.bzl").read_text(encoding="utf-8")

    assert 'name="dcc-mcp-obs"' in config
    assert 'python_config.run_module = "dcc_mcp_obs._standalone_entry"' in config
    assert 'policy.resources_location = "filesystem-relative:lib"' in config
    assert 'python_config.module_search_paths = ["$ORIGIN/lib"]' in config
    assert "exe.pip_install([" in config
    assert '"dcc-mcp-core=={}".format(VARS["core_version"])' in config
    builder = (ROOT / "tools/build_standalone.py").read_text(encoding="utf-8")
    assert '"build",\n            "--release"' in builder
    standalone = tomllib.loads((ROOT / "packaging/standalone.toml").read_text(encoding="utf-8"))
    assert standalone["core_version"] == "0.22.2"
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    floor = next(
        dep.split(">=", 1)[1].split(",", 1)[0]
        for dep in pyproject["project"]["dependencies"]
        if dep.startswith("dcc-mcp-core>=")
    )
    assert tuple(map(int, standalone["core_version"].split("."))) >= tuple(
        map(int, floor.split("."))
    )


def test_standalone_archive_preserves_full_semantic_version(tmp_path: Path, monkeypatch) -> None:
    output = tmp_path / "standalone"
    output.mkdir()
    (output / "dcc-mcp-obs.exe").write_bytes(b"executable")
    monkeypatch.setattr(build_standalone, "DIST", tmp_path)
    monkeypatch.setattr(build_standalone, "OUTPUT", output)

    archive = build_standalone.create_archive("windows", "1.1.0")

    assert archive.name == "dcc-mcp-obs-1.1.0-windows-standalone.zip"


def test_ci_and_release_use_shared_runtime_bundles() -> None:
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    release = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))

    assert "shared-runtime" in ci["jobs"]
    release_job = release["jobs"]["shared-runtime-artifacts"]
    platforms = {entry["platform"] for entry in release_job["strategy"]["matrix"]["include"]}
    assert platforms == {"windows", "macos", "linux"}
    scripts = "\n".join(str(step.get("run", "")) for step in release_job["steps"])
    assert "tools/build_shared_runtime.py" in scripts
    assert "dcc_mcp_runtime-${RUNTIME_VERSION}" in scripts
    assert "pyoxidizer" not in scripts
    assert release_job["needs"] == ["identity", "python-artifacts", "native-artifacts"]
    assert release["jobs"]["publish"]["needs"] == [
        "identity",
        "python-artifacts",
        "native-artifacts",
        "shared-runtime-artifacts",
    ]

    config = tomllib.loads((ROOT / "packaging/shared-runtime.toml").read_text(encoding="utf-8"))
    steps = release_job["steps"]
    load = next(step for step in steps if step.get("id") == "runtime")
    download = next(
        step for step in steps if step.get("name", "").startswith("Download and verify")
    )
    build = next(step for step in steps if step.get("name") == "Build shared runtime bundle")
    assert load["shell"] == download["shell"] == build["shell"] == "bash"
    assert "packaging/shared-runtime.toml" in load["run"]
    assert (
        download["env"]["RUNTIME_REPOSITORY"] == "${{ steps.runtime.outputs.runtime_repository }}"
    )
    assert download["env"]["RUNTIME_VERSION"] == "${{ steps.runtime.outputs.runtime_version }}"
    assert "python - <<'PY'" in download["run"]
    assert config["runtime_repository"] not in download["run"]
    assert config["runtime_version"] not in download["run"]
    for key in (
        "runtime_wheel_sha256",
        "runtime_manifest_sha256",
        "adapter_manifest_sha256",
    ):
        assert len(config[key]) == 64
        assert download["env"][key.upper()] == "${{ steps.runtime.outputs." + key + " }}"
    builder = (ROOT / "tools/build_shared_runtime.py").read_text(encoding="utf-8")
    validator = (ROOT / "tools/release_delivery.py").read_text(encoding="utf-8")
    for installer in ("install.py", "install.ps1", "install.sh"):
        assert installer in builder
        assert installer in validator


def _run_runtime_checksum(
    tmp_path: Path,
    *,
    changed: str | None = None,
    missing: str | None = None,
    invalid_pin: tuple[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    release = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))
    download = next(
        step
        for step in release["jobs"]["shared-runtime-artifacts"]["steps"]
        if step.get("name", "").startswith("Download and verify")
    )
    _, marker, verification = download["run"].partition("python - <<'PY'\n")
    script, closing, _ = verification.partition("\nPY")
    assert marker and closing, "shared runtime checksum must use a portable Python verifier"
    artifact_root = tmp_path / "runtime-artifact"
    artifact_root.mkdir()
    environment = dict(os.environ, RUNTIME_VERSION="0.1.0")
    artifacts = {
        "dcc_mcp_runtime-0.1.0-py3-none-any.whl": "RUNTIME_WHEEL_SHA256",
        "manifest.json": "RUNTIME_MANIFEST_SHA256",
        "obs.json": "ADAPTER_MANIFEST_SHA256",
    }
    for name, variable in artifacts.items():
        payload = f"publisher-owned {name}".encode()
        (artifact_root / name).write_bytes(payload)
        environment[variable] = hashlib.sha256(payload).hexdigest()
    if changed is not None:
        (artifact_root / changed).write_bytes(b"changed bytes")
    if missing is not None:
        (artifact_root / missing).unlink()
    if invalid_pin is not None:
        name, digest = invalid_pin
        environment[artifacts[name]] = digest
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_shared_runtime_checksum_accepts_all_pinned_files(tmp_path: Path) -> None:
    result = _run_runtime_checksum(tmp_path)

    assert result.returncode == 0, result.stderr
    assert result.stdout.count(": OK") == 3


@pytest.mark.parametrize(
    "name", ["dcc_mcp_runtime-0.1.0-py3-none-any.whl", "manifest.json", "obs.json"]
)
def test_shared_runtime_checksum_rejects_changed_bytes(tmp_path: Path, name: str) -> None:
    result = _run_runtime_checksum(tmp_path, changed=name)

    assert result.returncode != 0
    assert "SHA256 mismatch" in result.stderr
    assert name in result.stderr


@pytest.mark.parametrize(
    "name", ["dcc_mcp_runtime-0.1.0-py3-none-any.whl", "manifest.json", "obs.json"]
)
def test_shared_runtime_checksum_rejects_missing_files(tmp_path: Path, name: str) -> None:
    result = _run_runtime_checksum(tmp_path, missing=name)

    assert result.returncode != 0
    assert "Missing pinned runtime file" in result.stderr
    assert name in result.stderr


@pytest.mark.parametrize(
    "name", ["dcc_mcp_runtime-0.1.0-py3-none-any.whl", "manifest.json", "obs.json"]
)
@pytest.mark.parametrize("digest", ["too-short", "g" * 64])
def test_shared_runtime_checksum_rejects_invalid_pins(
    tmp_path: Path, name: str, digest: str
) -> None:
    result = _run_runtime_checksum(tmp_path, invalid_pin=(name, digest))

    assert result.returncode != 0
    assert "Invalid SHA256 pin" in result.stderr
    assert name in result.stderr


def test_cli_install_runbook_selects_the_bundled_runtime_and_environment_override() -> None:
    runbook = (ROOT / "install.md").read_text(encoding="utf-8")
    detailed = (ROOT / "docs" / "install.md").read_text(encoding="utf-8")

    for text in (runbook, detailed):
        assert "dccmcp install --dcc-type obs" in text
        assert "DCC_MCP_RUNTIME_ROOT" in text
        assert "DCC_MCP_PYTHON_EXECUTABLE" in text
        assert "dcc-mcp-obs-runtime" in text
        assert "dccmcp wait-ready --dcc-type obs" in text

    assert "shared runtime" in runbook
    assert "install.ps1 -Yes" in runbook
    assert "install.sh --yes" in runbook
