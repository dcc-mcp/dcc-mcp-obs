from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import yaml
from tools.build_shared_runtime import build_bundle

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 CI
    import tomli as tomllib

from dcc_mcp_obs import __version__

ROOT = Path(__file__).resolve().parents[1]
VENDORED_HEADER = ROOT / "native" / "vendor" / "obs-websocket-api.h"
VENDORED_SHA256 = "c29e8e38ee66c36db79cae86217ab0f270aad39f97e82090809d087c281b7948"


def test_vendored_obs_websocket_header_matches_recorded_upstream_digest() -> None:
    canonical = VENDORED_HEADER.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(canonical).hexdigest() == VENDORED_SHA256
    header = VENDORED_HEADER.read_text(encoding="utf-8")
    assert "GNU General Public License" in header
    assert "version 2 of the License" in header
    vendor_readme = (ROOT / "native" / "vendor" / "README.md").read_text(encoding="utf-8")
    assert VENDORED_SHA256 in vendor_readme
    assert "1ef34bf48110c2a18184e50e41cd0b1a855e2147" in vendor_readme


def test_license_boundary_documents_dependencies_and_linking() -> None:
    document = (ROOT / "docs" / "licenses.md").read_text(encoding="utf-8")
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["license"]["text"] == "GPL-2.0-or-later"
    for name, spdx in (
        ("dcc-mcp-core", "MIT"),
        ("psutil", "BSD-3-Clause"),
        ("websocket-client", "Apache-2.0"),
        ("hatchling", "MIT"),
        ("twine", "Apache-2.0"),
        ("websockets", "BSD-3-Clause"),
    ):
        assert name in document
        assert spdx in document
    assert "https://github.com/dcc-mcp/dcc-mcp-core" in document
    assert "https://github.com/giampaolo/psutil" in document
    assert "https://github.com/websocket-client/websocket-client" in document
    assert "no static linking" in document.lower()
    assert "OBS::libobs" in document
    assert "Qt6::Widgets" in document
    assert "GPL-2.0-or-later" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/licenses.md" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_wheel_and_sdist_include_license_and_notice() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    sdist_include = pyproject["tool"]["hatch"]["build"]["targets"]["sdist"]["include"]
    assert "/LICENSE" in sdist_include
    assert "/NOTICE.txt" in sdist_include
    notice = (ROOT / "NOTICE.txt").read_text(encoding="utf-8")
    assert "GPL-2.0-or-later" in notice
    assert "obs-websocket-api.h" in notice
    assert "MIT" in notice
    assert "BSD-3-Clause" in notice
    assert "Apache-2.0" in notice


def test_wheel_archive_contains_license_and_notice(tmp_path: Path) -> None:
    subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--outdir", str(tmp_path)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    wheels = list(tmp_path.glob("*.whl"))
    assert len(wheels) == 1
    with zipfile.ZipFile(wheels[0]) as archive:
        for name in ("LICENSE", "NOTICE.txt"):
            matches = [
                member
                for member in archive.namelist()
                if member.endswith(f".dist-info/licenses/{name}")
            ]
            assert len(matches) == 1
            assert archive.read(matches[0]) == (ROOT / name).read_bytes()


def test_build_tools_embed_notices_in_published_archives(tmp_path: Path) -> None:
    root = tmp_path / "release"
    binary = root / "dcc-mcp-obs" / "bin" / "64bit" / "dcc-mcp-obs.dll"
    locale = root / "dcc-mcp-obs" / "data" / "locale" / "en-US.ini"
    binary.parent.mkdir(parents=True)
    locale.parent.mkdir(parents=True)
    binary.write_bytes(b"binary")
    locale.write_text('Plugin.Name="DCC-MCP OBS"', encoding="utf-8")
    plugin_archive = tmp_path / "plugin.zip"
    from tools.create_plugin_bundle import create_bundle

    create_bundle(root, "windows", __version__, plugin_archive)
    with zipfile.ZipFile(plugin_archive) as archive:
        manifest = json.loads(archive.read("dcc-mcp-obs-plugin.json"))
        assert {"LICENSE", "NOTICE.txt"} <= {entry["target"] for entry in manifest["files"]}
        for name in ("LICENSE", "NOTICE.txt"):
            assert archive.read(f"payload/notices/{name}") == (ROOT / name).read_bytes()

    inputs = {
        "runtime_wheel": tmp_path / "runtime.whl",
        "runtime_manifest": tmp_path / "manifest.json",
        "adapter_manifest": tmp_path / "obs.json",
        "adapter_wheel": tmp_path / "adapter.whl",
        "native_plugin": plugin_archive,
    }
    inputs["runtime_wheel"].write_bytes(b"runtime")
    inputs["runtime_manifest"].write_text("{}", encoding="utf-8")
    inputs["adapter_manifest"].write_text("{}", encoding="utf-8")
    inputs["adapter_wheel"].write_bytes(b"adapter")
    runtime_archive = build_bundle(
        output=tmp_path / "runtime.zip",
        version=__version__,
        platform="windows",
        runtime_version="0.1.0",
        **inputs,
    )
    with zipfile.ZipFile(runtime_archive) as archive:
        for name in ("LICENSE", "NOTICE.txt"):
            assert archive.read(name) == (ROOT / name).read_bytes()

    release = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text())
    scripts = "\n".join(
        str(step.get("run", "")) for step in release["jobs"]["shared-runtime-artifacts"]["steps"]
    )
    assert "tools/build_shared_runtime.py" in scripts
