from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest
from tools.create_plugin_bundle import create_bundle

from dcc_mcp_obs import __version__, install_cli
from dcc_mcp_obs.real_obs_acceptance import verify_loaded_native_plugin

ROOT = Path(__file__).resolve().parents[1]


def _assert_bundle_install_contract(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    output: Path,
    binary_target: str,
    locale_target: str,
) -> None:
    with zipfile.ZipFile(output) as bundle:
        manifest = json.loads(bundle.read("dcc-mcp-obs-plugin.json"))
        assert manifest["platform"] == platform
        assert {entry["target"] for entry in manifest["files"]} == {
            binary_target,
            locale_target,
            "LICENSE",
            "NOTICE.txt",
        }
        assert set(bundle.namelist()) == {
            "dcc-mcp-obs-plugin.json",
            f"payload/{binary_target}",
            f"payload/{locale_target}",
            "payload/notices/LICENSE",
            "payload/notices/NOTICE.txt",
        }
        for name in ("LICENSE", "NOTICE.txt"):
            assert bundle.read(f"payload/notices/{name}") == (ROOT / name).read_bytes()

    monkeypatch.setattr(install_cli, "_platform_name", lambda: platform)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    code, report = install_cli.run(
        [
            "install",
            "--plugin-archive",
            str(output),
            "--sha256",
            digest,
            "--plugin-dir",
            str(tmp_path / "installed"),
        ]
    )
    assert code == 0, report
    assert report["status"] == "requires_restart"
    installed = tmp_path / "installed"
    for name in ("LICENSE", "NOTICE.txt"):
        assert (installed / name).read_bytes() == (ROOT / name).read_bytes()
    receipt = json.loads((installed / ".dcc-mcp-obs-install.json").read_text(encoding="utf-8"))
    assert {entry["path"] for entry in receipt["files"]} == {
        binary_target,
        locale_target,
        "LICENSE",
        "NOTICE.txt",
    }
    assert install_cli.run(["verify", "--plugin-dir", str(installed)])[0] == 0

    native = verify_loaded_native_plugin(output, mapped_files=[installed / binary_target])
    assert native["version"] == __version__
    assert native["binary_sha256"] == hashlib.sha256(b"binary").hexdigest()


def test_windows_plugin_bundle_is_install_contract_compatible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "release"
    binary = root / "dcc-mcp-obs" / "bin" / "64bit" / "dcc-mcp-obs.dll"
    locale = root / "dcc-mcp-obs" / "data" / "locale" / "en-US.ini"
    binary.parent.mkdir(parents=True)
    locale.parent.mkdir(parents=True)
    binary.write_bytes(b"binary")
    locale.write_text('Plugin.Name="DCC-MCP OBS"', encoding="utf-8")
    output = tmp_path / "bundle.zip"

    create_bundle(root, "windows", __version__, output)
    monkeypatch.setattr(install_cli, "_platform_name", lambda: "windows")
    _assert_bundle_install_contract(
        tmp_path,
        monkeypatch,
        "windows",
        output,
        "bin/64bit/dcc-mcp-obs.dll",
        "data/locale/en-US.ini",
    )


@pytest.mark.parametrize(
    ("platform", "binary_relative", "binary_target", "locale_relative", "locale_target"),
    [
        (
            "linux",
            "lib/64bit/obs-plugins/dcc-mcp-obs.so",
            "bin/64bit/dcc-mcp-obs.so",
            "share/obs/obs-plugins/dcc-mcp-obs/locale/en-US.ini",
            "data/locale/en-US.ini",
        ),
        (
            "macos",
            "dcc-mcp-obs.plugin/Contents/MacOS/dcc-mcp-obs.so",
            "Contents/MacOS/dcc-mcp-obs.so",
            "dcc-mcp-obs.plugin/Contents/Resources/locale/en-US.ini",
            "Contents/Resources/locale/en-US.ini",
        ),
    ],
)
def test_non_windows_plugin_bundle_is_install_contract_compatible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    binary_relative: str,
    binary_target: str,
    locale_relative: str,
    locale_target: str,
) -> None:
    root = tmp_path / "release"
    binary = root / binary_relative
    locale = root / locale_relative
    binary.parent.mkdir(parents=True)
    locale.parent.mkdir(parents=True)
    binary.write_bytes(b"binary")
    locale.write_text('Plugin.Name="DCC-MCP OBS"', encoding="utf-8")
    output = tmp_path / "bundle.zip"

    create_bundle(root, platform, __version__, output)
    _assert_bundle_install_contract(
        tmp_path, monkeypatch, platform, output, binary_target, locale_target
    )
