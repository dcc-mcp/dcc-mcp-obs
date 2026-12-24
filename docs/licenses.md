# License boundary and bundled notices

This document records the GPL-2.0-or-later boundary of `dcc-mcp-obs`, the
licenses of its runtime and build dependencies, and the notices carried by each
published distribution. The declared repository license is unchanged by this
audit.

## Repository-owned code

All files authored in this repository are licensed under `GPL-2.0-or-later`,
including:

- the Python adapter, installer, CLI, skill definitions, and bundled skill scripts
  under `src/dcc_mcp_obs/`;
- the native OBS plugin sources under `native/src/` and native contract tests under
  `native/tests/`;
- JSON contracts under `contracts/`, locale data under `data/`, and build,
  packaging, and release tooling under `cmake/`, `packaging/`, and `tools/`.

The authoritative license text is `LICENSE` (GNU GPL version 2). The SPDX
identifier `GPL-2.0-or-later` is declared in `pyproject.toml`,
`src/dcc_mcp_obs/skills/obs-control/SKILL.md`, and `README.md`.

## Vendored and upstream components

| Component | Location / source | SPDX identifier | Upstream terms |
| --- | --- | --- | --- |
| OBS WebSocket plugin API header | `native/vendor/obs-websocket-api.h`, vendored from `obsproject/obs-websocket` `lib/obs-websocket-api.h` at commit `1ef34bf48110c2a18184e50e41cd0b1a855e2147` | `GPL-2.0-or-later` | Header copyright and GPL notice retained verbatim; full GPL-2.0 text in `LICENSE` |
| OBS Studio / `libobs` / `obs-frontend-api` | `obsproject/obs-studio` 31.1.1 (`buildspec.json`), linked dynamically by the native module | `GPL-2.0-or-later` | `COPYING` in OBS Studio; OBS is not redistributed by this repository |
| Qt6 Widgets | `obsproject/obs-deps` Qt6 2025-07-11 (`buildspec.json`), linked dynamically by the native module | `LGPL-3.0-only` or `GPL-2.0-or-later` (Qt dual licensing) | Supplied by the build host and OBS installation; see <https://www.qt.io/licensing> |
| OBS prebuilt dependencies | `obsproject/obs-deps` 2025-07-11 (`buildspec.json`) | Upstream terms | Build-time inputs consumed by the OBS plugin toolchain |
| `dcc-mcp-runtime` | `dcc-mcp/dcc-mcp-runtime` 0.1.0 (`packaging/shared-runtime.toml`) | `MIT` | Separate runtime project; checked for its own notices when assembling the shared-runtime bundle |
| CPython | Embedded by PyOxidizer in legacy standalone builds | `PSF-2.0` | Python Software Foundation License; upstream CPython notices accompany the embedded interpreter |

`obs-websocket-api.h` is compiled into the native plugin (no object library is
linked from it), but it is not a pure declaration header: it defines GPL-2.0
`static inline` wrapper implementations such as `obs_websocket_register_vendor`,
which `native/src/plugin-main.cpp` calls. Those inline implementations originate
from the GPL-2.0-or-later vendored header and are compiled into the
GPL-2.0-or-later native plugin; they are distinct from the dynamic linking
against OBS Studio and Qt6 described below. Its original copyright and license
notice are preserved in the file, and `native/vendor/README.md` records the
upstream commit, source path, and digest.

## Runtime Python dependencies

Declared in `pyproject.toml` and installed with the wheel:

| Package | Version constraint | SPDX identifier | Source URL |
| --- | --- | --- | --- |
| `dcc-mcp-core` | `>=0.22.2,<1.0.0` | `MIT` | <https://github.com/dcc-mcp/dcc-mcp-core> |
| `psutil` | `>=5.9,<8` | `BSD-3-Clause` | <https://github.com/giampaolo/psutil> |
| `websocket-client` | `>=1.8,<2` | `Apache-2.0` | <https://github.com/websocket-client/websocket-client> |

`dcc-mcp-core` brings in `dcc-mcp-server` (`MIT`) and its own transitive
dependencies. Runtime Python packages are loaded as separate modules and are not
modified or statically linked into the native plugin. Their own license texts
and notices remain in their installed distributions.

## Build and test dependencies

| Package | Version constraint | SPDX identifier | Source URL |
| --- | --- | --- | --- |
| `hatchling` (build backend) | `>=1.27,<1.30` | `MIT` | <https://github.com/pypa/hatch> |
| `build` | `>=1.2,<2` | `MIT` | <https://github.com/pypa/build> |
| `jsonschema` | `>=4.23,<5` | `MIT` | <https://github.com/python-jsonschema/jsonschema> |
| `pytest` | `>=8,<9` | `MIT` | <https://github.com/pytest-dev/pytest> |
| `pytest-cov` | `>=5,<7` | `MIT` | <https://github.com/pytest-dev/pytest-cov> |
| `pyyaml` | `>=6,<7` | `MIT` | <https://github.com/yaml/pyyaml> |
| `ruff` | `>=0.12,<1` | `MIT` | <https://github.com/astral-sh/ruff> |
| `tomli` (Python < 3.11) | `>=2,<3` | `MIT` | <https://github.com/hukkin/tomli> |
| `twine` | `>=6,<7` | `Apache-2.0` | <https://github.com/pypa/twine> |
| `websockets` | `>=15,<16` | `BSD-3-Clause` | <https://github.com/python-websockets/websockets> |

Development dependencies are not shipped in the published wheel and are not
bundled into the runtime or plugin archives.

## Distribution notices

Every published archive carries `LICENSE` (GPL-2.0) and `NOTICE.txt` listing the
repository license, the vendored OBS WebSocket header, and the upstream licenses
of bundled components:

- **Wheel and sdist**: `LICENSE` and `NOTICE.txt` are included as project metadata
  by Hatchling; the sdist include list also names them explicitly.
- **Native plugin ZIP** (`dcc-mcp-obs-plugin.zip`, produced by
  `tools/create_plugin_bundle.py`): payload files plus `LICENSE` and
  `NOTICE.txt` under `payload/notices/`. The manifest records them with
  `source: payload/notices/<name>` and `target: <name>` so the installer, the
  Windows portable materializer, and the acceptance verifier validate and
  install the same notice files without weakening archive inventory checks.
- **Shared-runtime ZIP** (`dcc-mcp-obs-*-runtime.zip`, produced by
  `tools/build_shared_runtime.py`): runtime manifest, wheel files, native plugin
  archive, plus `LICENSE` and `NOTICE.txt` at the archive root. The bundled
  wheels and `dcc-mcp-runtime` distribution retain their own upstream notices.
- **Legacy standalone archive** (`tools/build_standalone.py`, no longer built or
  published by CI): `docs/standalone.md` is copied as `README.md`; its PyOxidizer
  runtime and pip-installed dependencies retain their respective notices.

## Linking and combined distribution

The native plugin is a dynamically loaded OBS module. It links dynamically
against `OBS::libobs`, `OBS::obs-frontend-api`, and `Qt6::Widgets`; there is no
static linking of OBS Studio, Qt6, or third-party native libraries into the
plugin binary. Combining this GPL-2.0-or-later module with OBS Studio and Qt6 in
one distribution is consistent with the GPL-2.0-or-later boundary declared by
this repository and the GPL obligations of OBS Studio.

The Python adapter communicates with OBS over the OBS WebSocket protocol using
`websocket-client` and starts the native plugin's sidecar as a separate process.
Bringing MIT/BSD/Apache-2.0 Python dependencies into the same distribution as
GPL-2.0-or-later repository code does not change their upstream terms; those
components remain under their own licenses and notices. No additional obligation
is created by static linking because no static linking is performed.

This document is an engineering inventory, not legal advice.
