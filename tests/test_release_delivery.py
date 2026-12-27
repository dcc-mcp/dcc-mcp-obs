from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "release_delivery", ROOT / "tools/release_delivery.py"
)
assert SPEC is not None and SPEC.loader is not None
delivery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(delivery)


def workflow(name: str) -> dict:
    return yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)


def test_release_please_hands_created_release_directly_to_publisher() -> None:
    caller = workflow("release.yml")
    please = workflow("release-please.yml")
    handoff = caller["jobs"].get("identity")
    assert handoff is not None, "GITHUB_TOKEN tag pushes cannot trigger the publisher"
    assert caller["jobs"]["release-please"]["uses"] == "./.github/workflows/release-please.yml"
    # `needs` must stay omitted. GitHub skips a job unconditionally when a declared
    # dependency is skipped, so keeping `needs: release-please` strands every
    # workflow_dispatch backfill after identity with no artifacts. The in-step
    # RELEASE_CREATED assertion keeps a created=false push failing closed.
    assert "needs" not in handoff
    assert handoff["if"] == (
        "${{ github.event_name == 'workflow_dispatch' "
        "|| needs.release-please.outputs.release_created == 'true' }}"
    )
    assert please["on"].keys() == {"workflow_call"}
    assert set(caller["on"]) == {"push", "workflow_dispatch"}
    assert caller["on"]["push"] == {"branches": ["main"]}
    # A dispatch rebuilds one published tag; it never runs release-please, so an
    # empty tag has no meaning and the input must be required rather than defaulted.
    assert caller["on"]["workflow_dispatch"]["inputs"]["tag"]["required"] == "true"
    assert "default" not in caller["on"]["workflow_dispatch"]["inputs"]["tag"]
    assert caller["jobs"]["release-please"]["if"] == "github.event_name == 'push'"


def test_backfill_dispatch_never_reaches_release_please_or_pypi() -> None:
    """A manual backfill must rebuild assets without creating a release or publishing."""
    jobs = workflow("release.yml")["jobs"]
    pypi = next(
        step
        for step in jobs["publish"]["steps"]
        if step.get("uses", "").startswith("pypa/gh-action-pypi-publish@")
    )
    assert pypi["if"] == "github.event_name == 'push'"


def test_publisher_extends_owned_release_instead_of_recreating_it() -> None:
    steps = workflow("release.yml")["jobs"]["publish"]["steps"]
    scripts = "\n".join(step.get("run", "") for step in steps)
    assert "release already exists" not in scripts
    assert "gh release create" not in scripts
    assert "python tools/release_delivery.py upload" in scripts


class FakeGitHub:
    """Offline GitHub API boundary, including create-only asset behavior."""

    def __init__(self, sha: str) -> None:
        self.release = {
            "id": 123,
            "tag_name": "v1.0.0",
            "target_commitish": sha,
            "draft": False,
            "prerelease": False,
            "author": {"login": "github-actions[bot]", "type": "Bot"},
            "assets": [],
        }
        self.ref = {"ref": "refs/tags/v1.0.0", "object": {"type": "commit", "sha": sha}}
        self.writes: list[str] = []
        self.other_release = False

    def get(self, endpoint: str) -> dict:
        if endpoint == "releases/123":
            return copy.deepcopy(self.release)
        if endpoint == "releases/tags/v1.0.0":
            return {"id": 456 if self.other_release else self.release["id"]}
        assert endpoint == "git/ref/tags/v1.0.0"
        return copy.deepcopy(self.ref)

    def upload(self, release_id: str, path: Path) -> None:
        assert release_id == "123"
        assert path.name not in self.writes
        self.writes.append(path.name)
        self.release["assets"].append(
            {
                "name": path.name,
                "state": "uploaded",
                "size": path.stat().st_size,
                "digest": f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}",
            }
        )


@pytest.fixture
def release_fixture(tmp_path: Path) -> tuple[Path, dict, FakeGitHub]:
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.0.0"\n')
    (tmp_path / "packaging").mkdir()
    (tmp_path / "packaging/standalone.toml").write_text('core_version = "0.20.22"\n')
    for args in (
        ["init", "-q"],
        ["add", "pyproject.toml"],
        [
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "fixture",
        ],
    ):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()
    env = {
        "RELEASE_TAG": "v1.0.0",
        "RELEASE_SHA": sha,
        "RELEASE_ID": "123",
        "GITHUB_SHA": sha,
        "GITHUB_REPOSITORY": "dcc-mcp/dcc-mcp-obs",
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_REF": "refs/heads/main",
    }
    return tmp_path, env, FakeGitHub(sha)


def make_artifacts(root: Path) -> None:
    dist = root / "release-artifacts/python-dist"
    dist.mkdir(parents=True)
    metadata = b"Name: dcc-mcp-obs\nVersion: 1.0.0\n"
    with zipfile.ZipFile(dist / "dcc_mcp_obs-1.0.0-py3-none-any.whl", "w") as archive:
        archive.writestr("dcc_mcp_obs-1.0.0.dist-info/METADATA", metadata)
    with tarfile.open(dist / "dcc_mcp_obs-1.0.0.tar.gz", "w:gz") as archive:
        info = tarfile.TarInfo("dcc_mcp_obs-1.0.0/PKG-INFO")
        info.size = len(metadata)
        archive.addfile(info, io.BytesIO(metadata))
    for platform in ("windows", "linux", "macos"):
        parent = root / f"release-artifacts/native-{platform}"
        parent.mkdir()
        payload = b"offline-native-fixture"
        manifest = {
            "version": "1.0.0",
            "product": "dcc-mcp-obs",
            "platform": platform,
            "files": [{"source": "payload/plugin", "sha256": hashlib.sha256(payload).hexdigest()}],
        }
        native_archive_path = parent / f"dcc-mcp-obs-1.0.0-{platform}.zip"
        with zipfile.ZipFile(native_archive_path, "w") as archive:
            archive.writestr("dcc-mcp-obs-plugin.json", json.dumps(manifest))
            archive.writestr("payload/plugin", payload)
        standalone = root / f"release-artifacts/standalone-{platform}"
        standalone.mkdir()
        executable = "dcc-mcp-obs.exe" if platform == "windows" else "dcc-mcp-obs"
        standalone_payload = b"offline-standalone-fixture"
        bundled_plugin = native_archive_path.read_bytes()
        standalone_manifest = {
            "schema_version": 1,
            "product": "dcc-mcp-obs-standalone",
            "version": "1.0.0",
            "core_version": "0.20.22",
            "platform": platform,
            "files": [
                {
                    "path": executable,
                    "sha256": hashlib.sha256(standalone_payload).hexdigest(),
                    "size": len(standalone_payload),
                },
                {
                    "path": "dcc-mcp-obs-plugin.zip",
                    "sha256": hashlib.sha256(bundled_plugin).hexdigest(),
                    "size": len(bundled_plugin),
                },
            ],
        }
        archive_name = (
            f"dcc-mcp-obs-1.0.0-{platform}-standalone.zip"
            if platform == "windows"
            else f"dcc-mcp-obs-1.0.0-{platform}-standalone.tar.gz"
        )
        archive_path = standalone / archive_name
        if platform == "windows":
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(executable, standalone_payload)
                archive.writestr("dcc-mcp-obs-plugin.zip", bundled_plugin)
                archive.writestr("dcc-mcp-obs-standalone.json", json.dumps(standalone_manifest))
        else:
            with tarfile.open(archive_path, "w:gz") as archive:
                executable_info = tarfile.TarInfo(executable)
                executable_info.mode = 0o755
                executable_info.size = len(standalone_payload)
                archive.addfile(executable_info, io.BytesIO(standalone_payload))
                plugin_info = tarfile.TarInfo("dcc-mcp-obs-plugin.zip")
                plugin_info.size = len(bundled_plugin)
                archive.addfile(plugin_info, io.BytesIO(bundled_plugin))
                manifest_payload = json.dumps(standalone_manifest).encode()
                manifest_info = tarfile.TarInfo("dcc-mcp-obs-standalone.json")
                manifest_info.size = len(manifest_payload)
                archive.addfile(manifest_info, io.BytesIO(manifest_payload))
    sums = "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n"
        for p in sorted((root / "release-artifacts").rglob("*"))
        if p.is_file()
    )
    (root / "SHA256SUMS").write_text(sums)


def refresh_checksums(root: Path) -> None:
    sums = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n"
        for path in sorted((root / "release-artifacts").rglob("*"))
        if path.is_file()
    )
    (root / "SHA256SUMS").write_text(sums)


def rewrite_windows_standalone(root: Path, mutate) -> None:
    archive_path = (
        root / "release-artifacts/standalone-windows/dcc-mcp-obs-1.0.0-windows-standalone.zip"
    )
    with zipfile.ZipFile(archive_path) as archive:
        contents = {name: archive.read(name) for name in archive.namelist()}
    mutate(contents)
    with zipfile.ZipFile(archive_path, "w") as archive:
        for name, payload in contents.items():
            archive.writestr(name, payload)
    refresh_checksums(root)


def test_created_owned_release_accepts_complete_artifacts(release_fixture: tuple) -> None:
    root, env, api = release_fixture
    make_artifacts(root)
    delivery.deliver("check", root, env, api)
    assert api.writes == []
    delivery.deliver("upload", root, env, api)
    assert len(api.writes) == 9
    assert "SHA256SUMS" in api.writes
    assert len(api.release["assets"]) == 9


def test_standalone_cannot_substitute_its_native_plugin(release_fixture: tuple) -> None:
    root, _env, _api = release_fixture
    make_artifacts(root)

    def substitute(contents: dict[str, bytes]) -> None:
        replacement = b"foreign-native-plugin"
        contents["dcc-mcp-obs-plugin.zip"] = replacement
        manifest = json.loads(contents["dcc-mcp-obs-standalone.json"])
        entry = next(item for item in manifest["files"] if item["path"] == "dcc-mcp-obs-plugin.zip")
        entry["size"] = len(replacement)
        entry["sha256"] = hashlib.sha256(replacement).hexdigest()
        contents["dcc-mcp-obs-standalone.json"] = json.dumps(manifest).encode()

    rewrite_windows_standalone(root, substitute)

    with pytest.raises(ValueError, match="differs from release asset"):
        delivery.artifact_paths(root, "1.0.0")


@pytest.mark.parametrize("drift", ["core", "path"])
def test_standalone_rejects_core_or_member_path_drift(release_fixture: tuple, drift: str) -> None:
    root, _env, _api = release_fixture
    make_artifacts(root)

    def mutate(contents: dict[str, bytes]) -> None:
        manifest = json.loads(contents["dcc-mcp-obs-standalone.json"])
        if drift == "core":
            manifest["core_version"] = "0.20.21"
        else:
            payload = b"escape"
            contents["../escape"] = payload
            manifest["files"].append(
                {
                    "path": "../escape",
                    "size": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                }
            )
        contents["dcc-mcp-obs-standalone.json"] = json.dumps(manifest).encode()

    rewrite_windows_standalone(root, mutate)

    with pytest.raises(ValueError):
        delivery.artifact_paths(root, "1.0.0")


@pytest.mark.parametrize(
    "key,value",
    [
        ("RELEASE_TAG", ""),
        ("RELEASE_TAG", "v9.9.9"),
        ("RELEASE_SHA", ""),
        ("RELEASE_SHA", "main"),
        ("RELEASE_SHA", "a" * 40),
        ("RELEASE_ID", ""),
        ("RELEASE_ID", "../123"),
        ("GITHUB_SHA", "b" * 40),
        ("GITHUB_REPOSITORY", "attacker/decoy"),
        ("GITHUB_REF", "refs/tags/v1.0.0"),
        ("GITHUB_EVENT_NAME", "workflow_dispatch"),
    ],
)
def test_invalid_handoff_cannot_write(release_fixture: tuple, key: str, value: str) -> None:
    root, env, api = release_fixture
    env[key] = value
    with pytest.raises(ValueError):
        delivery.deliver("upload", root, env, api)
    assert api.writes == []


@pytest.mark.parametrize(
    "key,value",
    [
        ("id", 456),
        ("tag_name", "v9.9.9"),
        ("target_commitish", "main"),
        ("draft", True),
        ("prerelease", True),
        ("author", {"login": "attacker", "type": "User"}),
        ("assets", [{"name": "foreign.zip"}]),
    ],
)
def test_foreign_or_conflicting_release_cannot_write(
    release_fixture: tuple, key: str, value: object
) -> None:
    root, env, api = release_fixture
    api.release[key] = value
    with pytest.raises(ValueError):
        delivery.deliver("upload", root, env, api)
    assert api.writes == []


@pytest.mark.parametrize("drift", ["tag-commit", "tag-release", "missing-release"])
def test_remote_identity_drift_fails_closed(release_fixture: tuple, drift: str) -> None:
    root, env, api = release_fixture
    if drift == "tag-commit":
        api.ref["object"]["sha"] = "b" * 40
    elif drift == "tag-release":
        api.other_release = True
    else:
        api.release = {}
    with pytest.raises(ValueError):
        delivery.deliver("upload", root, env, api)
    assert api.writes == []


def test_conflicting_artifacts_fail_before_upload(release_fixture: tuple) -> None:
    root, env, api = release_fixture
    make_artifacts(root)
    (root / "release-artifacts/python-dist/foreign.whl").write_bytes(b"foreign")
    with pytest.raises(ValueError, match="artifact set"):
        delivery.deliver("upload", root, env, api)
    assert api.writes == []


def test_handoff_outputs_and_permission_graph_are_exact() -> None:
    caller, please = workflow("release.yml"), workflow("release-please.yml")
    outputs = {
        "release_created": "release_created",
        "tag": "tag_name",
        "sha": "sha",
        "release_id": "id",
    }
    action_job = please["jobs"]["release-please"]
    assert action_job["steps"][0]["id"] == "release"
    assert action_job["steps"][0]["with"] == {
        "token": "${{ secrets.PERSONAL_ACCESS_TOKEN || github.token }}"
    }
    for public, action in outputs.items():
        assert action_job["outputs"][public] == f"${{{{ steps.release.outputs.{action} }}}}"
        assert (
            please["on"]["workflow_call"]["outputs"][public]["value"]
            == f"${{{{ jobs.release-please.outputs.{public} }}}}"
        )
    jobs = caller["jobs"]
    assert set(jobs) == {
        "release-please",
        "identity",
        "python-artifacts",
        "native-artifacts",
        "shared-runtime-artifacts",
        "publish",
    }
    assert caller["permissions"] == {"contents": "read"}
    assert please["permissions"] == {"contents": "read"}
    assert jobs["release-please"]["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert action_job["permissions"] == jobs["release-please"]["permissions"]
    # `identity` declares no `needs` so GitHub does not cascade a skipped
    # release-please into a skipped backfill. The step re-asserts the outcome so a
    # push that created no release still fails closed.
    assert "needs" not in jobs["identity"]
    assert "!cancelled()" not in jobs["identity"]["if"]
    assert jobs["identity"]["env"]["RELEASE_CREATED"] == (
        "${{ needs.release-please.outputs.release_created }}"
    )
    assert 'test "${RELEASE_CREATED:-}" = "true"' in (jobs["identity"]["steps"][0]["run"]), (
        "the step must re-assert the release-please outcome"
    )
    for name in ("python-artifacts", "native-artifacts"):
        assert jobs[name]["needs"] == "identity"
        assert "if" not in jobs[name]
    assert jobs["shared-runtime-artifacts"]["needs"] == [
        "identity",
        "python-artifacts",
        "native-artifacts",
    ]
    assert "if" not in jobs["shared-runtime-artifacts"]
    assert jobs["publish"]["needs"] == [
        "identity",
        "python-artifacts",
        "native-artifacts",
        "shared-runtime-artifacts",
    ]
    assert "if" not in jobs["publish"]  # default success() propagates a skipped/failed identity job
    for name in ("identity", "python-artifacts", "native-artifacts", "shared-runtime-artifacts"):
        assert jobs[name].get("permissions", caller["permissions"]) == {"contents": "read"}
    assert jobs["publish"]["permissions"] == {"contents": "write", "id-token": "write"}
    assert jobs["publish"]["environment"] == "pypi"
    for name in (
        "identity",
        "python-artifacts",
        "native-artifacts",
        "shared-runtime-artifacts",
        "publish",
    ):
        # Downstream jobs read identity through the tag-anchored outputs, so a backfill
        # dispatch and a release-please push resolve to the same commit. `identity`
        # itself declares no `needs`, so it reads its own step output instead.
        source = (
            "steps.identity.outputs.sha" if name == "identity" else "needs.identity.outputs.sha"
        )
        checkout = next(
            step
            for step in jobs[name]["steps"]
            if step.get("uses", "").startswith("actions/checkout@")
        )
        assert checkout["with"] == {
            "ref": f"${{{{ {source} }}}}",
            "persist-credentials": "false",
        }
    publish_steps = jobs["publish"]["steps"]
    upload_index = next(
        i
        for i, step in enumerate(publish_steps)
        if step.get("run") == "python tools/release_delivery.py upload"
    )
    pypi_index = next(
        i
        for i, step in enumerate(publish_steps)
        if step.get("uses", "").startswith("pypa/gh-action-pypi-publish@")
    )
    assert upload_index < pypi_index
    assert "skip-existing" not in publish_steps[pypi_index]["with"]


@pytest.mark.parametrize("created", ["", "false", "False", "true"])
@pytest.mark.parametrize("event", ["push", "workflow_dispatch"])
def test_no_release_cannot_reach_publisher_or_oidc(created: str, event: str) -> None:
    jobs = workflow("release.yml")["jobs"]
    condition = jobs["identity"]["if"]
    assert condition == (
        "${{ github.event_name == 'workflow_dispatch' "
        "|| needs.release-please.outputs.release_created == 'true' }}"
    )
    # Interpret the frozen condition, not string truthiness. `identity` declares
    # no `needs`, so a skipped `release-please` on dispatch does not cascade into
    # identity or the artifact jobs. A push that created no release is stopped by
    # identity's own RELEASE_CREATED assertion.
    states = {"release-please": "success"}
    states["identity"] = (
        "success" if created == "true" or event == "workflow_dispatch" else "skipped"
    )
    for name in ("python-artifacts", "native-artifacts", "shared-runtime-artifacts", "publish"):
        needs = jobs[name]["needs"]
        needs = [needs] if isinstance(needs, str) else needs
        states[name] = (
            "success" if all(states[parent] == "success" for parent in needs) else "skipped"
        )
    reachable = created == "true" or event == "workflow_dispatch"
    assert (states["publish"] == "success") is reachable
    # PyPI stays unreachable for every manual backfill, whatever the identity outcome.
    pypi = next(
        step
        for step in jobs["publish"]["steps"]
        if step.get("uses", "").startswith("pypa/gh-action-pypi-publish@")
    )
    assert pypi["if"] == "github.event_name == 'push'"
    assert (pypi["if"] == f"github.event_name == '{event}'") is (event == "push")


def test_jobs_reading_needs_context_declare_that_dependency() -> None:
    """A `needs.<job>` reference is empty unless that job is a declared dependency.

    GitHub only populates the `needs` context for jobs declared as a direct
    dependency, and an undeclared property evaluates to "". `identity` is the one
    intentional exception: it must not declare `needs: release-please`, because a
    skipped dependency would cascade and strand every backfill dispatch. Its
    condition reads `needs.release-please.outputs.release_created` only on push,
    and the in-step RELEASE_CREATED assertion fails closed if that output is empty.
    All other jobs must declare every job they reference.
    """
    jobs = workflow("release.yml")["jobs"]
    for name, job in jobs.items():
        declared = job.get("needs", [])
        declared = [declared] if isinstance(declared, str) else declared
        body = yaml.dump(job, default_flow_style=False, sort_keys=False)
        for referenced in set(re.findall(r"needs\.([A-Za-z0-9_-]+)\.", body)):
            if name == "identity" and referenced == "release-please":
                assert declared == []
                assert "github.event_name == 'workflow_dispatch' ||" in job["if"]
                assert 'test "${RELEASE_CREATED:-}" = "true"' in job["steps"][0]["run"]
                continue
            assert referenced in declared, (
                f"job {name!r} reads needs.{referenced} without declaring it in needs"
            )
            assert referenced != name, f"job {name!r} cannot depend on itself"


def test_push_without_a_created_release_fails_closed_inside_identity() -> None:
    """Dropping the needs gate must not let a created=false push reach the artifacts."""
    step = workflow("release.yml")["jobs"]["identity"]["steps"][0]
    # The step resolves a backfill tag through the API, so it needs a token of its own.
    assert step["env"] == {"GH_TOKEN": "${{ secrets.GITHUB_TOKEN }}"}
    env = {
        "RELEASE_TAG": "v1.0.0",
        "RELEASE_SHA": "a" * 40,
        "RELEASE_ID": "123",
        "RELEASE_CREATED": "false",
        "GITHUB_SHA": "a" * 40,
        "GITHUB_REPOSITORY": "dcc-mcp/dcc-mcp-obs",
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_REF": "refs/heads/main",
    }
    code, _out = run_shell(step["run"], env)
    assert code != 0


def test_backfill_restores_the_release_tool_from_the_workflow_ref() -> None:
    """A backfill builds the tag, whose own release_delivery.py predates this support."""
    jobs = workflow("release.yml")["jobs"]
    for name in ("identity", "publish"):
        step = next(
            candidate
            for candidate in jobs[name]["steps"]
            if candidate.get("name") == "Restore the release tool from the workflow's own ref"
        )
        assert step["if"] == "github.event_name == 'workflow_dispatch'"
        assert "tools/release_delivery.py" in step["run"]
        # The tool must come from the workflow's ref, never from the release commit.
        assert "needs.identity.outputs.sha" not in step["run"]
        assert "steps.identity.outputs.sha" not in step["run"]


def test_handoff_verification_reads_the_resolved_identity() -> None:
    """The check step must use the resolved identity, not empty release-please outputs."""
    check = next(
        step
        for step in workflow("release.yml")["jobs"]["identity"]["steps"]
        if step.get("run") == "python tools/release_delivery.py check"
    )
    for key, output in (
        ("RELEASE_TAG", "tag"),
        ("RELEASE_SHA", "sha"),
        ("RELEASE_ID", "release_id"),
    ):
        assert check["env"][key] == f"${{{{ steps.identity.outputs.{output} }}}}"
    assert check["env"]["GH_TOKEN"] == "${{ secrets.GITHUB_TOKEN }}"


@pytest.mark.parametrize(
    "key,value",
    [
        (None, None),
        ("RELEASE_SHA", ""),
        ("RELEASE_SHA", "a" * 40),
        ("RELEASE_ID", ""),
        ("RELEASE_TAG", "v1.0.0;echo injected"),
    ],
)
def test_real_precheckout_shell_gate(
    release_fixture: tuple, key: str | None, value: str | None
) -> None:
    root, env, _api = release_fixture
    if key is not None:
        env[key] = value
    if key != "RELEASE_TAG":
        # Point the step at a tag that cannot exist on the real remote. The identity
        # step queries the live repository, and v1.0.0 now genuinely resolves there to
        # the published commit; binding it to a fresh local SHA would fail on tag
        # identity rather than exercising the caller fallback these cases cover.
        env["RELEASE_TAG"] = "v0.0.0"
    step = workflow("release.yml")["jobs"]["identity"]["steps"][0]
    assert step["name"] == "Validate caller before checkout"
    bash = "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else shutil.which("bash")
    assert bash is not None
    result = subprocess.run(
        [bash, "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", step["run"]],
        cwd=root,
        env={**os.environ, **env, "RELEASE_CREATED": "true"},
        capture_output=True,
    )
    assert (result.returncode == 0) is (key is None)


def run_identity_step(env: dict[str, str]) -> tuple[int, str]:
    """Execute the real pre-checkout identity step and return its status and output."""
    step = workflow("release.yml")["jobs"]["identity"]["steps"][0]
    return run_shell(step["run"], env)


def run_shell(script: str, env: dict[str, str]) -> tuple[int, str]:
    """Run one workflow script under the same flags GitHub uses, capturing all output."""
    bash = "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else shutil.which("bash")
    assert bash is not None
    output = Path(tempfile.mkdtemp()) / "github_output"
    result = subprocess.run(
        [bash, "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", script],
        env={**os.environ, "GITHUB_OUTPUT": str(output), **env},
        capture_output=True,
        text=True,
    )
    body = output.read_text() if output.is_file() else ""
    shutil.rmtree(output.parent, ignore_errors=True)
    return result.returncode, result.stdout + result.stderr + body


def identity_tag_probe(release_tag: str) -> str:
    """Return the tag-resolution pipeline of the identity step as a standalone script.

    The step's first assertion pins GITHUB_REPOSITORY to this repository, so foreign
    remotes and annotated tags can only be exercised by running this pipeline alone.
    The step's own source is the subject under test, so it is located by markers
    rather than copied: a copy would keep passing after the step regressed.
    """
    script = workflow("release.yml")["jobs"]["identity"]["steps"][0]["run"]
    start = script.index('tag_commit="$(')
    end = script.index('if [ -n "$tag_commit" ]', start)
    body = script[start:end]
    # Drop the `|| tag_commit=""` guard: this probe asserts the pipeline's own behaviour,
    # and keeping the guard would hide an abort that the real step depends on surviving.
    body = body.replace('|| tag_commit=""', "")
    return f'set -euo pipefail\nRELEASE_TAG={release_tag!r}\n{body}echo "RESOLVED [$tag_commit]"\n'


# Canonical URLs the identity step queries, mapped onto one local bare repository so the
# tests never depend on network access or on a third-party repository's tag layout.
REWRITE_URLS = ("https://github.com/dcc-mcp/dcc-mcp-obs.git", "https://github.com/git/git.git")


@pytest.fixture
def tag_remote(tmp_path: Path) -> dict[str, str]:
    """Serve lightweight and annotated tags from a local bare repository."""
    work = tmp_path / "seed"
    work.mkdir()
    for args in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", *args], cwd=work, check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "fixture",
            "--allow-empty",
        ],
        cwd=work,
        check=True,
        capture_output=True,
    )
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=work, text=True).strip()
    subprocess.run(
        ["git", "tag", "v1.5.1"], cwd=work, check=True, capture_output=True
    )  # Lightweight
    # An annotated tag needs a committer identity; CI runners have no global git config.
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "tag",
            "-a",
            "-m",
            "annotated",
            "v2.45.0",
        ],
        cwd=work,
        check=True,
        capture_output=True,
    )
    bare = tmp_path / "remote.git"
    subprocess.run(
        ["git", "clone", "-q", "--bare", str(work), str(bare)], check=True, capture_output=True
    )
    config = "".join(f'[url "{bare.as_posix()}"]\n\tinsteadOf = {url}\n' for url in REWRITE_URLS)
    include = tmp_path / "insteadof.gitconfig"
    include.write_text(config)
    # `commit` is fixture data, not an environment variable; callers pass `env` to run_shell.
    return {
        "commit": commit,
        "env": {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "include.path",
            "GIT_CONFIG_VALUE_0": str(include),
        },
    }


def base_identity_env(sha: str, tag: str) -> dict[str, str]:
    """Build the identity step environment for one tag and release commit."""
    return {
        "RELEASE_TAG": tag,
        "RELEASE_SHA": sha,
        "RELEASE_ID": "123",
        "RELEASE_CREATED": "true",
        "GITHUB_SHA": "b" * 40,
        "GITHUB_REPOSITORY": "dcc-mcp/dcc-mcp-obs",
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_REF": "refs/heads/main",
    }


def test_lightweight_tag_resolves_to_its_commit_and_confirms(tag_remote: dict) -> None:
    """A lightweight release tag must resolve and confirm, not fall through to the caller."""
    commit = tag_remote["commit"]
    # v1.5.1 is a lightweight tag; it has no peeled `^{}` record at all.
    code, out = run_identity_step({**base_identity_env(commit, "v1.5.1"), **tag_remote["env"]})
    assert code == 0, out
    assert f"tag v1.5.1 -> {commit}" in out
    assert "tag_confirmed=true" in out
    assert "not resolvable yet" not in out


def test_annotated_tag_resolves_to_its_commit_not_the_tag_object(tag_remote: dict) -> None:
    """An annotated tag must resolve to the peeled commit rather than the tag object."""
    commit = tag_remote["commit"]
    annotated_object = subprocess.check_output(
        ["git", "ls-remote", "--tags", "https://github.com/git/git.git", "refs/tags/v2.45.0"],
        text=True,
        env={**os.environ, **tag_remote["env"]},
    ).split()[0]
    code, out = run_shell(
        identity_tag_probe("v2.45.0"),
        {"GITHUB_REPOSITORY": "git/git", **tag_remote["env"]},
    )
    assert code == 0, out
    assert f"RESOLVED [{commit}]" in out
    # The tag object itself must never be mistaken for the release commit.
    assert annotated_object not in out


def test_identity_rejects_a_tag_pointing_at_another_commit(tag_remote: dict) -> None:
    """A tag that resolves to a commit other than RELEASE_SHA must fail the step."""
    commit = tag_remote["commit"]
    code, out = run_identity_step({**base_identity_env("a" * 40, "v1.5.1"), **tag_remote["env"]})
    assert code != 0
    assert commit in out


def test_unpublished_tag_falls_back_to_the_caller_without_confirming(
    release_fixture: tuple,
    tag_remote: dict,
) -> None:
    """A tag the remote does not have must fall back and report confirmed=false."""
    _root, env, _api = release_fixture
    sha = env["RELEASE_SHA"]
    code, out = run_identity_step(
        {**base_identity_env(sha, "v0.0.0"), "GITHUB_SHA": sha, **tag_remote["env"]}
    )
    assert code == 0, out
    assert "not resolvable yet" in out
    assert "tag_confirmed=false" in out


def test_unpublished_tag_and_divergent_caller_fails_closed(
    release_fixture: tuple, tag_remote: dict
) -> None:
    """Falling back must still reject a release commit that differs from the caller."""
    _root, env, _api = release_fixture
    code, out = run_identity_step(
        {**base_identity_env(env["RELEASE_SHA"], "v0.0.0"), **tag_remote["env"]}
    )
    assert code != 0
    assert "not resolvable yet" in out


def test_identity_step_survives_an_unreachable_remote(release_fixture: tuple) -> None:
    """A failing ls-remote must leave the fallback reachable instead of aborting the step."""
    _root, _env, _api = release_fixture
    script = workflow("release.yml")["jobs"]["identity"]["steps"][0]["run"]
    start = script.index('tag_commit="$(')
    # Point the remote at a path that does not exist so the lookup fails locally.
    unreachable = {"GITHUB_REPOSITORY": "dcc-mcp/dcc-mcp-identity-unreachable"}
    unguarded = identity_tag_probe("v1.5.1")
    code, _out = run_shell(unguarded, unreachable)
    assert code != 0, "the lookup must genuinely fail without its guard"
    guarded = script[start : script.index('if [ -n "$tag_commit" ]', start)]
    assert '|| tag_commit=""' in guarded, "the step must guard the lookup against pipefail"
    code, out = run_shell(
        f'set -euo pipefail\nRELEASE_TAG="v1.5.1"\n{guarded}echo "RESOLVED [$tag_commit]"\n',
        unreachable,
    )
    assert code == 0, out  # pipefail must not abort the step before the fallback runs.
    assert "RESOLVED []" in out


def test_handoff_enforces_caller_check_when_tag_is_unconfirmed(release_fixture: tuple) -> None:
    """handoff must compare with the caller whenever the tag was not confirmed."""
    root, env, api = release_fixture
    for unconfirmed in ("false", "FALSE", "no", "", None):
        candidate = dict(env)
        candidate["GITHUB_SHA"] = "b" * 40
        if unconfirmed is None:
            candidate.pop("RELEASE_TAG_CONFIRMED", None)
        else:
            candidate["RELEASE_TAG_CONFIRMED"] = unconfirmed
        with pytest.raises(ValueError, match="differs from caller"):
            delivery.handoff(root, candidate)
        assert api.writes == []


def test_handoff_accepts_a_confirmed_tag_without_the_caller(release_fixture: tuple) -> None:
    """A confirmed tag must release handoff from the caller comparison."""
    root, env, _api = release_fixture
    env["GITHUB_SHA"] = "b" * 40
    env["RELEASE_TAG_CONFIRMED"] = "true"
    assert delivery.handoff(root, env)[1] == env["RELEASE_SHA"]


def test_backfill_handoff_requires_a_confirmed_tag(release_fixture: tuple) -> None:
    """A backfill dispatch may skip the caller check only once the tag is confirmed."""
    root, env, api = release_fixture
    env["GITHUB_EVENT_NAME"] = "workflow_dispatch"
    env["GITHUB_SHA"] = "b" * 40
    env["GITHUB_REF"] = "refs/tags/v1.0.0"
    for unconfirmed in ("false", "", None):
        candidate = dict(env)
        if unconfirmed is None:
            candidate.pop("RELEASE_TAG_CONFIRMED", None)
        else:
            candidate["RELEASE_TAG_CONFIRMED"] = unconfirmed
        with pytest.raises(ValueError, match="unconfirmed backfill tag"):
            delivery.handoff(root, candidate)
        assert api.writes == []
    candidate = dict(env)
    candidate["RELEASE_TAG_CONFIRMED"] = "true"
    assert delivery.handoff(root, candidate)[1] == env["RELEASE_SHA"]


def test_backfill_handoff_still_enforces_commit_and_version(release_fixture: tuple) -> None:
    """Relaxing the caller check must not relax any identity proof."""
    root, env, api = release_fixture
    env["GITHUB_EVENT_NAME"] = "workflow_dispatch"
    env["GITHUB_REF"] = "refs/tags/v1.0.0"
    env["RELEASE_TAG_CONFIRMED"] = "true"
    for key, value, match in (
        ("RELEASE_SHA", "a" * 40, "differs from release commit"),
        ("RELEASE_ID", "0", "invalid release ID"),
        ("RELEASE_TAG", "v9.9.9", "release tag does not match"),
        ("GITHUB_REPOSITORY", "other/repo", "foreign repository"),
    ):
        candidate = dict(env)
        candidate[key] = value
        with pytest.raises(ValueError, match=match):
            delivery.handoff(root, candidate)
        assert api.writes == []


def test_upload_conflict_never_overwrites_or_retries(
    release_fixture: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, env, api = release_fixture
    make_artifacts(root)
    attempts = []

    def conflict(release_id: str, path: Path) -> None:
        attempts.append((release_id, path.name))
        raise subprocess.CalledProcessError(1, ["gh", "api"], stderr=b"HTTP 422")

    monkeypatch.setattr(api, "upload", conflict)
    with pytest.raises(subprocess.CalledProcessError):
        delivery.deliver("upload", root, env, api)
    assert len(attempts) == 1
    assert api.writes == []


def test_mid_upload_tag_drift_preserves_foreign_release(
    release_fixture: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, env, api = release_fixture
    make_artifacts(root)
    upload = api.upload

    def drift(release_id: str, path: Path) -> None:
        upload(release_id, path)
        api.other_release = True

    monkeypatch.setattr(api, "upload", drift)
    with pytest.raises(ValueError, match="another release"):
        delivery.deliver("upload", root, env, api)
    assert len(api.writes) == 1  # Keep the already attached asset; no deletion or foreign write.


@pytest.mark.parametrize("seam", ["unchanged", "before-body", "after-body", "before-body-restored"])
@pytest.mark.parametrize(
    "relative",
    [
        "release-artifacts/native-linux/dcc-mcp-obs-1.0.0-linux.zip",
        "release-artifacts/python-dist/dcc_mcp_obs-1.0.0-py3-none-any.whl",
        "release-artifacts/python-dist/dcc_mcp_obs-1.0.0.tar.gz",
        "SHA256SUMS",
    ],
)
def test_cli_upload_keeps_frozen_digest_through_body_consumption(
    release_fixture: tuple, monkeypatch: pytest.MonkeyPatch, seam: str, relative: str
) -> None:
    root, env, api = release_fixture
    make_artifacts(root)
    frozen = (root / "SHA256SUMS").read_bytes()
    target = root / relative
    original = target.read_bytes()
    ordered = [
        path.name for path in sorted((root / "release-artifacts").rglob("*")) if path.is_file()
    ] + ["SHA256SUMS"]
    consumed = {}
    run = subprocess.run

    def offline_gh(args: list[str], **kwargs: object) -> subprocess.CompletedProcess:
        if args == ["git", "rev-parse", "HEAD"]:
            return run(args, **kwargs)
        assert args[:2] == ["gh", "api"]  # Deny all other subprocess/network operations.
        assert kwargs == {"check": True, "capture_output": True}
        if "--method" not in args:
            prefix = "repos/dcc-mcp/dcc-mcp-obs/"
            assert len(args) == 3 and args[2].startswith(prefix)
            payload = api.get(args[2][len(prefix) :])
        else:
            path = Path(args[-1])
            assert args == [
                "gh",
                "api",
                "https://uploads.github.com/repos/dcc-mcp/dcc-mcp-obs/releases/123/assets"
                f"?name={quote(path.name, safe='')}",
                "--method",
                "POST",
                "-H",
                "Content-Type: application/octet-stream",
                "--input",
                str(path),
            ]
            assert path.name not in consumed  # No overwrite or retry.
            if path == target and seam in {"before-body", "before-body-restored"}:
                path.write_bytes(b"changed after validation, before POST body consumption")
            data = path.read_bytes()  # The production gh --input body-consumption seam.
            consumed[path.name] = data
            payload = {
                "name": path.name,
                "state": "uploaded",
                "size": len(data),
                "digest": f"sha256:{hashlib.sha256(data).hexdigest()}",
            }
            api.release["assets"].append(payload)
            if path == target and seam == "after-body":
                path.write_bytes(b"changed after POST body consumption")
            elif path == target and seam == "before-body-restored":
                path.write_bytes(original)  # Local rechecks alone cannot detect consumed drift.
        return subprocess.CompletedProcess(args, 0, json.dumps(payload).encode(), b"")

    monkeypatch.chdir(root)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(subprocess, "run", offline_gh)
    steps = workflow("release.yml")["jobs"]["publish"]["steps"]
    reached_pypi = False
    failure = None
    for step in steps:
        script = step.get("run", "").strip()
        if script.startswith("python tools/release_delivery.py "):
            assert script in {
                "python tools/release_delivery.py check",
                "python tools/release_delivery.py upload",
            }
            assert "continue-on-error" not in step and "if" not in step
            monkeypatch.setattr(sys, "argv", ["release_delivery.py", script.split()[-1]])
            try:
                delivery.main()  # Real argparse, handoff, validator and GitHub command adapter.
            except ValueError as exc:
                failure = str(exc)
                break
        elif step.get("uses", "").startswith("pypa/gh-action-pypi-publish@"):
            reached_pypi = True  # Reachability only; never invoke a publisher.
    changed_body = seam in {"before-body", "before-body-restored"}
    assert (consumed[target.name] != original) is changed_body
    if target.name != "SHA256SUMS":
        assert (root / "SHA256SUMS").read_bytes() == frozen
        assert hashlib.sha256(original).hexdigest().encode() in frozen
    else:
        assert original == frozen
    assert len(api.release["assets"]) == len(consumed)  # Preserve already-created assets.
    if seam == "unchanged":
        assert reached_pypi and failure is None
        assert list(consumed) == ordered
        assert consumed["SHA256SUMS"] == frozen
        for line in frozen.decode().splitlines():
            digest, name = line.split("  ", 1)
            assert hashlib.sha256(consumed[Path(name).name]).hexdigest() == digest
    else:
        assert not reached_pypi, "Artifact drift must not reach the downstream PyPI step"
        assert failure is not None
        assert list(consumed) == ordered[: ordered.index(target.name) + 1]
