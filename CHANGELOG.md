# Changelog

All notable changes to this project will be documented in this file.

## [1.6.2](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.6.1...v1.6.2) (2026-12-27)


### Bug Fixes

* **ci:** let workflow_dispatch backfills bypass the release-please dependency ([#101](https://github.com/dcc-mcp/dcc-mcp-obs/issues/101)) ([dc402a5](https://github.com/dcc-mcp/dcc-mcp-obs/commit/dc402a5ff1aaa186ce7846cc03c81d69e7c31a0c))

## [1.6.1](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.6.0...v1.6.1) (2026-12-24)


### Bug Fixes

* allow validated stale window bindings on capture rebind ([311f448](https://github.com/dcc-mcp/dcc-mcp-obs/commit/311f4483d9c67b6606275a45a1319254c58c9256))
* fail closed when process exit query fails on rebind ([899344f](https://github.com/dcc-mcp/dcc-mcp-obs/commit/899344fe31dcbb92295f28e30734e7f48a98ceef))
* harden window capture rebind ownership and exit detection ([3a5a469](https://github.com/dcc-mcp/dcc-mcp-obs/commit/3a5a46908d3dca7c3f942724006a7be810125d80))
* harden window rebind predecessor and exit detection ([be0b527](https://github.com/dcc-mcp/dcc-mcp-obs/commit/be0b5276ddb2072ce38ff2aab0e5761e6df2c6e0))
* probe persisted process only for rebind restart candidates ([6ee0854](https://github.com/dcc-mcp/dcc-mcp-obs/commit/6ee0854e4e8f624630af5fbee849f942ada128d6))

## [1.6.0](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.5.2...v1.6.0) (2026-12-15)


### Features

* refresh DCC Buddy branding for OBS Studio ([682b318](https://github.com/dcc-mcp/dcc-mcp-obs/commit/682b318b6ffe734d3c9335c20d55b8b50511b612))
* refresh DCC Buddy branding for OBS Studio ([7104ad4](https://github.com/dcc-mcp/dcc-mcp-obs/commit/7104ad4a8173ea2e49258f7521d563883b53356c))


### Bug Fixes

* align OBS menu and generated quickstart guidance ([2e7b89d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/2e7b89d21e15ba0526f686a8e7378e62dead473f))
* launch OBS Studio from its binary directory ([#84](https://github.com/dcc-mcp/dcc-mcp-obs/issues/84)) ([4836726](https://github.com/dcc-mcp/dcc-mcp-obs/commit/4836726140c122d338bc8085616a59903de8fea9))
* require dcc-mcp-core 0.22.2 for the shared registry ([#91](https://github.com/dcc-mcp/dcc-mcp-obs/issues/91)) ([8168fbc](https://github.com/dcc-mcp/dcc-mcp-obs/commit/8168fbc2fe766fcac81cabd1b4aefd765943888a))

## [1.5.2](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.5.1...v1.5.2) (2026-10-17)


### Bug Fixes

* **ci:** add workflow_dispatch backfill entry to the release workflow ([64aa719](https://github.com/dcc-mcp/dcc-mcp-obs/commit/64aa719cd929326f1a791bb5e8879152e9d88c5c))
* **ci:** anchor release identity on the tag, not github.sha ([#73](https://github.com/dcc-mcp/dcc-mcp-obs/issues/73)) ([da2597d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/da2597d18f0825c612b05ec8df7657c835dfaef3))
* **ci:** give the identity step a token for the release lookup ([64c76cd](https://github.com/dcc-mcp/dcc-mcp-obs/commit/64c76cde2f52ccbeefa89e3205a0be17ac6fbbf0))
* **ci:** keep identity's needs declaration and lift the success dependency ([16b6d7c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/16b6d7cdcdaf563b03513eeabf5fe81b179e4ddf))
* **ci:** let the identity job run without a needs gate ([5dd8f36](https://github.com/dcc-mcp/dcc-mcp-obs/commit/5dd8f367f68407e0d4b4ac590d879d8cb9623de1))
* **ci:** read the identity step output for its own checkout ([f7e6169](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f7e6169b35dfb6216e580a238523357ee1b4368e))
* **ci:** restore the release tool from the workflow ref on backfill ([6ac0dba](https://github.com/dcc-mcp/dcc-mcp-obs/commit/6ac0dba5aa902c344987e8c4d99bcd68a565db54))
* **ci:** verify the handoff against the resolved identity ([2cd342c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/2cd342c4e5f1ef3af859d822bf8ca10d6c2a4e50))
* **lifecycle:** retain spawned OBS ownership through shutdown ([#78](https://github.com/dcc-mcp/dcc-mcp-obs/issues/78)) ([f7ecf6b](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f7ecf6b89402d2b4a12bd863d5e7403b98c1b262))

## [1.5.1](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.5.0...v1.5.1) (2026-10-09)


### Bug Fixes

* **ci:** verify runtime digests with portable Python ([#71](https://github.com/dcc-mcp/dcc-mcp-obs/issues/71)) ([84a0b6b](https://github.com/dcc-mcp/dcc-mcp-obs/commit/84a0b6bb15e77db927e6a763283d9b63a3f9c51d))

## [1.5.0](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.4.0...v1.5.0) (2026-10-09)


### Features

* adopt shared runtime for OBS releases ([4a1a392](https://github.com/dcc-mcp/dcc-mcp-obs/commit/4a1a39299a88da8194ec9d282e0adfbed1314b96))
* support exact names for parallel recordings ([1145775](https://github.com/dcc-mcp/dcc-mcp-obs/commit/11457751b743abe8efe63bfdcf868c0e21a8b555))


### Bug Fixes

* address parallel recording review findings ([2dc690f](https://github.com/dcc-mcp/dcc-mcp-obs/commit/2dc690f16edebb18ccc9deeeb3e7245bf8d081d8))
* bound exact recording file names ([5230fc2](https://github.com/dcc-mcp/dcc-mcp-obs/commit/5230fc2e085db4ab14abec610ec6cf29a285317d))
* close installer review gaps ([358c0ba](https://github.com/dcc-mcp/dcc-mcp-obs/commit/358c0baf71527cac5886d3eed6d3026bd5e1d7a7))
* harden shared runtime deployment ([25b1f1c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/25b1f1c03e9bbbd22ffb8248dcac1776bb47542b))
* **install:** migrate verified older legacy OBS plugins ([#70](https://github.com/dcc-mcp/dcc-mcp-obs/issues/70)) ([d50a20b](https://github.com/dcc-mcp/dcc-mcp-obs/commit/d50a20bd1eda20c70ad1669613f93b4bebdcdaeb))

## [1.4.0](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.3.0...v1.4.0) (2026-09-11)


### Features

* add persistent training data overlays ([8920ee3](https://github.com/dcc-mcp/dcc-mcp-obs/commit/8920ee30883d2534c4ea3aed4b590b8c61d2ddad))


### Bug Fixes

* expose recording progress diagnostics for stalled-output detection ([ead9fbf](https://github.com/dcc-mcp/dcc-mcp-obs/commit/ead9fbfcff2bc0c0b9f73b2569586184a25d5b01))
* remove unused overlay constants ([b82069c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/b82069c2b69f1cbd627d018bbb9e6eff55eccac0))
* satisfy macOS overlay build warnings ([8641b6d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/8641b6d67a7db4d5c5544afdbd580be11a318360))
* support verified cross-version plugin upgrades ([0b2b1bb](https://github.com/dcc-mcp/dcc-mcp-obs/commit/0b2b1bb6aa72401bd7f5a53ce14cc6c7eec27d8a))

## [1.3.0](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.2.0...v1.3.0) (2026-09-08)


### Features

* classify recording outcomes ([#54](https://github.com/dcc-mcp/dcc-mcp-obs/issues/54)) ([7889fe9](https://github.com/dcc-mcp/dcc-mcp-obs/commit/7889fe9252d2b23e6849c226dc532e3b8c19214a))
* harden window capture contracts ([#53](https://github.com/dcc-mcp/dcc-mcp-obs/issues/53)) ([9a3ca13](https://github.com/dcc-mcp/dcc-mcp-obs/commit/9a3ca13befb7831bd41736afc8aef8e952f23daf))
* separate OBS control and websocket ports ([e824827](https://github.com/dcc-mcp/dcc-mcp-obs/commit/e824827386fe0a35bd704e6b21a698ec59ea8048))
* support independent recording sessions ([40d093e](https://github.com/dcc-mcp/dcc-mcp-obs/commit/40d093e3085df9d29f753df8fe9b1ae4ed25a9af))


### Bug Fixes

* align tests with current release version ([38c4f5a](https://github.com/dcc-mcp/dcc-mcp-obs/commit/38c4f5a1e86bb96e653a3c35ad9c2428787512ff))
* autoload obs control skill ([#55](https://github.com/dcc-mcp/dcc-mcp-obs/issues/55)) ([09e527e](https://github.com/dcc-mcp/dcc-mcp-obs/commit/09e527ed2bf782464bc4ab8e51d7804e30bfd51b))
* force stalled recording stops ([7006b43](https://github.com/dcc-mcp/dcc-mcp-obs/commit/7006b43b035c141285e83153c42318ed0d98cbd8))
* record inactive exact window sources ([58a1d6a](https://github.com/dcc-mcp/dcc-mcp-obs/commit/58a1d6ae43dba0ac6b0d92926d1a63f7eced8186))
* satisfy mp4 audio contract ([2f23207](https://github.com/dcc-mcp/dcc-mcp-obs/commit/2f232076c0991a312c543b1c5e2ffe5b48f7ee6b))
* satisfy Python formatting checks ([f8cccf7](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f8cccf7af13bbf025a9de48f6f6c12d8b9871b7d))
* support odd recording dimensions ([f07fd4d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f07fd4da3ddf314402f0d81bef2543f2c30faa60))

## [1.2.0](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.1.0...v1.2.0) (2026-09-01)


### Features

* add built-in agent input overlay ([#31](https://github.com/dcc-mcp/dcc-mcp-obs/issues/31)) ([347a4d0](https://github.com/dcc-mcp/dcc-mcp-obs/commit/347a4d0a1d026510e6875ebb882d3c0f72855484))
* add guarded graceful shutdown ([#30](https://github.com/dcc-mcp/dcc-mcp-obs/issues/30)) ([7a2ef61](https://github.com/dcc-mcp/dcc-mcp-obs/commit/7a2ef613d2ee9448bf949a0191b8e6d3e6dabd70))
* add native OBS DCC MCP menu ([#32](https://github.com/dcc-mcp/dcc-mcp-obs/issues/32)) ([4cffb41](https://github.com/dcc-mcp/dcc-mcp-obs/commit/4cffb41ef091eb66c4a776ab3dfcd5c7f6bd227c))
* add parallel game scene recordings ([#38](https://github.com/dcc-mcp/dcc-mcp-obs/issues/38)) ([2e9cefa](https://github.com/dcc-mcp/dcc-mcp-obs/commit/2e9cefa2727370f8d2aa1ae3b0c6796f47ad8838))
* add self-contained OBS sidecar ([#33](https://github.com/dcc-mcp/dcc-mcp-obs/issues/33)) ([f3fea36](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f3fea366648821523ade51911a3caee3fbd433e2))
* add typed source control domains ([f9ae0e6](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f9ae0e6b856ef65d11226f88e2ea0c3a0dbf726b))
* **obs:** add bounded program frame previews ([#24](https://github.com/dcc-mcp/dcc-mcp-obs/issues/24)) ([b4b56cd](https://github.com/dcc-mcp/dcc-mcp-obs/commit/b4b56cd487b1fa094dd2f91bbca77beb9bc7bf0c))
* **obs:** add exact window capture sources ([#19](https://github.com/dcc-mcp/dcc-mcp-obs/issues/19)) ([3160abe](https://github.com/dcc-mcp/dcc-mcp-obs/commit/3160abe236c6435c52cb95a809b25e1b262c57d8))
* **obs:** add typed scene graph controls ([#16](https://github.com/dcc-mcp/dcc-mcp-obs/issues/16)) ([c67f20d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/c67f20dfe3aa511c3a6cf0456b3a65e093a0d122))
* **obs:** expose recording output diagnostics ([#29](https://github.com/dcc-mcp/dcc-mcp-obs/issues/29)) ([7c01308](https://github.com/dcc-mcp/dcc-mcp-obs/commit/7c01308be3e07e1940195dbd85520781c0e9c99f))
* **obs:** recover window capture after host restart ([#26](https://github.com/dcc-mcp/dcc-mcp-obs/issues/26)) ([5515f22](https://github.com/dcc-mcp/dcc-mcp-obs/commit/5515f22156126eb8ac3676e2023763965044ee01))
* **obs:** restore minimized capture windows ([#28](https://github.com/dcc-mcp/dcc-mcp-obs/issues/28)) ([610c50c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/610c50c1229381c9363af4bde386bb3d5762d2da))
* **obs:** support typed window capture methods ([#22](https://github.com/dcc-mcp/dcc-mcp-obs/issues/22)) ([5e179d6](https://github.com/dcc-mcp/dcc-mcp-obs/commit/5e179d621ef92aa95509ee653b6d2200719ca4b8))


### Bug Fixes

* align sidecar vendor request allowlist ([#36](https://github.com/dcc-mcp/dcc-mcp-obs/issues/36)) ([408ff65](https://github.com/dcc-mcp/dcc-mcp-obs/commit/408ff65102019ee6924a4ecce3b8076fdb447664))
* complete real OBS scene graph acceptance ([226e328](https://github.com/dcc-mcp/dcc-mcp-obs/commit/226e32802e6e2c1023c26e38ef95ea3195923898))
* detect duplicate OBS plugin installs ([#35](https://github.com/dcc-mcp/dcc-mcp-obs/issues/35)) ([47a0d0f](https://github.com/dcc-mcp/dcc-mcp-obs/commit/47a0d0f171920c7bbfab1d95485e9d9ff3c1608e))
* **obs:** allow program frame transport ([#25](https://github.com/dcc-mcp/dcc-mcp-obs/issues/25)) ([dc65963](https://github.com/dcc-mcp/dcc-mcp-obs/commit/dc65963e7d98444f0dd3f82794aca61af836373f))
* **obs:** allow unauthenticated websocket sessions ([#20](https://github.com/dcc-mcp/dcc-mcp-obs/issues/20)) ([d727236](https://github.com/dcc-mcp/dcc-mcp-obs/commit/d727236400c26754db69aa4c867ab040233a72f5))
* **obs:** await recording finalization ([#21](https://github.com/dcc-mcp/dcc-mcp-obs/issues/21)) ([8fa2b2e](https://github.com/dcc-mcp/dcc-mcp-obs/commit/8fa2b2ea82078e232eef53b20dc805ebab6882c2))
* **obs:** bundle current scene tool script ([#23](https://github.com/dcc-mcp/dcc-mcp-obs/issues/23)) ([33d97a4](https://github.com/dcc-mcp/dcc-mcp-obs/commit/33d97a4f137a4bb587af9f93be090910a5ae547d))
* **obs:** classify window rebind as mutation ([#27](https://github.com/dcc-mcp/dcc-mcp-obs/issues/27)) ([ecad34e](https://github.com/dcc-mcp/dcc-mcp-obs/commit/ecad34ead9d21d0705cf089233d67d1e1f97236e))
* **obs:** install Windows plugin under ProgramData ([#18](https://github.com/dcc-mcp/dcc-mcp-obs/issues/18)) ([000e863](https://github.com/dcc-mcp/dcc-mcp-obs/commit/000e8638840c3d636da16c8baa999dc3f9b70855))
* publish runtime-compatible output schemas ([#39](https://github.com/dcc-mcp/dcc-mcp-obs/issues/39)) ([65b819d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/65b819d47eee2f48db9efc4063bb90b2eb097ed9))
* reconcile legacy OBS plugin installs ([#34](https://github.com/dcc-mcp/dcc-mcp-obs/issues/34)) ([065d84d](https://github.com/dcc-mcp/dcc-mcp-obs/commit/065d84d9536874b47eefcf47d87ff5ef72bfae1e))
* render agent input overlay ([#37](https://github.com/dcc-mcp/dcc-mcp-obs/issues/37)) ([9c5a53c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/9c5a53c81d74210e7bb509fb9d3056168b330398))

## [1.1.0](https://github.com/dcc-mcp/dcc-mcp-obs/compare/v1.0.0...v1.1.0) (2026-08-29)


### Features

* **obs:** add profile and operator status controls ([#15](https://github.com/dcc-mcp/dcc-mcp-obs/issues/15)) ([c31261c](https://github.com/dcc-mcp/dcc-mcp-obs/commit/c31261c7770a52821d2740325872b4fbbbcd19de))
* **obs:** add typed streaming and output controls ([#13](https://github.com/dcc-mcp/dcc-mcp-obs/issues/13)) ([845ce20](https://github.com/dcc-mcp/dcc-mcp-obs/commit/845ce20e463b7ae3031fa89a871031473ea252c3))

## 1.0.0 (2026-08-28)


### Features

* add native OBS control plugin ([8d208a2](https://github.com/dcc-mcp/dcc-mcp-obs/commit/8d208a205158b73c10a7e62d56bd9278654e0ac2))


### Bug Fixes

* bind installer identity through recovery retirement ([8faa7a1](https://github.com/dcc-mcp/dcc-mcp-obs/commit/8faa7a17eb540df15c0f1ae3652afed4072bd44a))
* close OBS contract and ownership gaps ([d4cd2ef](https://github.com/dcc-mcp/dcc-mcp-obs/commit/d4cd2ef05ff43b6ab412d0cb32f547fa9ed61690))
* connect release creation to artifact publishing ([11ebed6](https://github.com/dcc-mcp/dcc-mcp-obs/commit/11ebed6c2bed4458427c004ad739b54180333491))
* guard POSIX terminal result identity ([9a9f581](https://github.com/dcc-mcp/dcc-mcp-obs/commit/9a9f58184878080ede51f87b117c11dde91275ed))
* harden cross-platform CI contracts ([ec1cb50](https://github.com/dcc-mcp/dcc-mcp-obs/commit/ec1cb506fd7e2c5a9ac357d75053efb773882a1c))
* harden OBS control contracts ([f18c7dc](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f18c7dcf182e1204d6d6360e096a36d51797f52e))
* lease installer retirement and terminal results ([137ff45](https://github.com/dcc-mcp/dcc-mcp-obs/commit/137ff45a2e59f452f7cd5c1f5f67714d4516ba18))
* make POSIX verification contract truthful ([c1188ec](https://github.com/dcc-mcp/dcc-mcp-obs/commit/c1188ec135b1ac8afd54f7ef8c590f83e3d6ca99))
* repair native build contracts ([17f1e0a](https://github.com/dcc-mcp/dcc-mcp-obs/commit/17f1e0aaec39ddbd106e636df91eb9050640076d))
* repair release-please action pin ([f6f2d8b](https://github.com/dcc-mcp/dcc-mcp-obs/commit/f6f2d8b4d80e7785eee3324df00c3a541070f820))

## [Unreleased]

- Native OBS plugin and DCC-MCP control-plane foundation.
