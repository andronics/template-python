# Changelog

## [3.1.0](https://github.com/andronics/template-python/compare/v3.0.1...v3.1.0) (2026-12-23)


### ✨ Features

* **ci:** add an opt-in browser test job to stack-ci ([#103](https://github.com/andronics/template-python/issues/103)) ([0eb00ac](https://github.com/andronics/template-python/commit/0eb00ac9d0a9ed2e491ceccb851bca3bc93db106))

## [3.0.1](https://github.com/andronics/template-python/compare/v3.0.0...v3.0.1) (2026-12-13)


### 🐛 Bug Fixes

* **deps:** bump template pins ([#97](https://github.com/andronics/template-python/issues/97)) ([79af158](https://github.com/andronics/template-python/commit/79af1588fd1ea01ca781e722707bd16d3fc60154))

## [3.0.0](https://github.com/andronics/template-python/compare/v2.8.1...v3.0.0) (2026-12-08)


### ⚠ BREAKING CHANGES

* add a built-in health command for the image HEALTHCHECK ([#54](https://github.com/andronics/template-python/issues/54))

### ✨ Features

* add a built-in health command for the image HEALTHCHECK ([#54](https://github.com/andronics/template-python/issues/54)) ([b477964](https://github.com/andronics/template-python/commit/b477964059695d769b5700fd5538bff1c2bc2454))


### 🐛 Bug Fixes

* **deps:** bump template pins ([#96](https://github.com/andronics/template-python/issues/96)) ([69d82ac](https://github.com/andronics/template-python/commit/69d82acd41fcace492a4cffa38cab2da5e0e8bd5))
* exclude only opentelemetry-api 1.46.0, with its reason and exit ([#93](https://github.com/andronics/template-python/issues/93)) ([5f02bff](https://github.com/andronics/template-python/commit/5f02bff2c42337f37acb345a79b3f72d22f5b25e))


### 📚 Documentation

* **decisions:** approve 0013, pins that keep up and caps that say when they come off ([#94](https://github.com/andronics/template-python/issues/94)) ([8411873](https://github.com/andronics/template-python/commit/84118739ed30ad63957a2906607f22caf16cc2f0))
* **decisions:** propose 0013, pins that keep up and caps that say when they come off ([#90](https://github.com/andronics/template-python/issues/90)) ([c90f5a3](https://github.com/andronics/template-python/commit/c90f5a35dc3a7924386fca39468adf63a677f6e3))

## [2.8.1](https://github.com/andronics/template-python/compare/v2.8.0...v2.8.1) (2026-12-04)


### 🐛 Bug Fixes

* trim .agents/stack.md to leave room for base's agent rules ([#88](https://github.com/andronics/template-python/issues/88)) ([31bf6fb](https://github.com/andronics/template-python/commit/31bf6fb1e49fabdab7d3f5083f2291f832c29a26))

## [2.8.0](https://github.com/andronics/template-python/compare/v2.7.0...v2.8.0) (2026-12-04)


### ✨ Features

* bound CI jobs ([#85](https://github.com/andronics/template-python/issues/85)) ([6da70cb](https://github.com/andronics/template-python/commit/6da70cbb5a6da49503f1f20d5e32d110ed00824d))


### 🐛 Bug Fixes

* cap opentelemetry-api below 1.46 for FastAPI services ([#87](https://github.com/andronics/template-python/issues/87)) ([75f6d17](https://github.com/andronics/template-python/commit/75f6d17d62296307a5b41c80f0e7c1a3a4738b91))

## [2.7.0](https://github.com/andronics/template-python/compare/v2.6.6...v2.7.0) (2026-12-01)


### ✨ Features

* check pacman packages on self-hosted runners without apt-get ([#83](https://github.com/andronics/template-python/issues/83)) ([93e4330](https://github.com/andronics/template-python/commit/93e4330f10220d5bcebd6591640be3e211ff7496))

## [2.6.6](https://github.com/andronics/template-python/compare/v2.6.5...v2.6.6) (2026-12-01)


### 🐛 Bug Fixes

* keep public repositories off self-hosted runners ([#80](https://github.com/andronics/template-python/issues/80)) ([204cb97](https://github.com/andronics/template-python/commit/204cb97f82aaa82ea158e76d7d22f668ef67fced))

## [2.6.5](https://github.com/andronics/template-python/compare/v2.6.4...v2.6.5) (2026-11-09)


### 🐛 Bug Fixes

* **ci:** skip the system packages step where apt and sudo cannot run ([#77](https://github.com/andronics/template-python/issues/77)) ([918dffe](https://github.com/andronics/template-python/commit/918dffe89882cca6ccd76f5ae7017b031633bcff))

## [2.6.4](https://github.com/andronics/template-python/compare/v2.6.3...v2.6.4) (2026-11-04)


### 🐛 Bug Fixes

* skip the wiki publish when the repository has no wiki yet ([#75](https://github.com/andronics/template-python/issues/75)) ([24df78e](https://github.com/andronics/template-python/commit/24df78e9d62f8948c26d2baca5f5f3c17c6f0f98))

## [2.6.3](https://github.com/andronics/template-python/compare/v2.6.2...v2.6.3) (2026-11-04)


### 🐛 Bug Fixes

* **copier:** descriptions with any Unicode and any length scaffold cleanly ([#72](https://github.com/andronics/template-python/issues/72)) ([84535ed](https://github.com/andronics/template-python/commit/84535ed3fb76bde7fa751950edfe7be14541e739))

## [2.6.2](https://github.com/andronics/template-python/compare/v2.6.1...v2.6.2) (2026-11-04)


### 🐛 Bug Fixes

* **release:** don't parse an empty release-please output ([#71](https://github.com/andronics/template-python/issues/71)) ([081456d](https://github.com/andronics/template-python/commit/081456d1c1f02e779519a7a032666d40b075adb4))

## [2.6.1](https://github.com/andronics/template-python/compare/v2.6.0...v2.6.1) (2026-11-04)


### 🐛 Bug Fixes

* **stdlib-cli:** a seeded test that fits real programs (0012) ([#69](https://github.com/andronics/template-python/issues/69)) ([5597929](https://github.com/andronics/template-python/commit/55979293b96e7137f8eafc05a026a3a63316d077))

## [2.6.0](https://github.com/andronics/template-python/compare/v2.5.1...v2.6.0) (2026-11-04)


### ✨ Features

* **wiki:** show a list section's indexed variables ([#68](https://github.com/andronics/template-python/issues/68)) ([0f6a6de](https://github.com/andronics/template-python/commit/0f6a6ded7b66d3fd8c0c5beed57a69531d46d3f8))
* **wiki:** show section settings in the generated settings table ([#63](https://github.com/andronics/template-python/issues/63)) ([fea29f9](https://github.com/andronics/template-python/commit/fea29f9dbc2cf421311f10b875dbcd8f8781bf57))


### 🐛 Bug Fixes

* **release:** keep the release PR from closing issues ([#64](https://github.com/andronics/template-python/issues/64)) ([c6cc81f](https://github.com/andronics/template-python/commit/c6cc81fb58ec19bc5e688fee68f73afff1ad8644))


### 📚 Documentation

* **decisions:** propose a stdlib-cli seeded test that fits real programs (0012) ([#65](https://github.com/andronics/template-python/issues/65)) ([a1d325e](https://github.com/andronics/template-python/commit/a1d325e2355a9aee900f5c04d52876feab7ab571))
* **design:** give the record template a change log ([#67](https://github.com/andronics/template-python/issues/67)) ([e514cd2](https://github.com/andronics/template-python/commit/e514cd26b7d6d83c4152c626c5e519ca64e72f3c))

## [2.5.1](https://github.com/andronics/template-python/compare/v2.5.0...v2.5.1) (2026-11-04)


### 🐛 Bug Fixes

* **stdlib-cli:** fit programs with their own parser and version line ([#61](https://github.com/andronics/template-python/issues/61)) ([993db42](https://github.com/andronics/template-python/commit/993db423f5dc2eb6a4a77839731242212a28e3cc))

## [2.5.0](https://github.com/andronics/template-python/compare/v2.4.6...v2.5.0) (2026-11-04)


### ✨ Features

* a standard-library-only kind, stdlib-cli (0011) ([#60](https://github.com/andronics/template-python/issues/60)) ([5563a2f](https://github.com/andronics/template-python/commit/5563a2fb4bf9122d665346bd918421ff5b9b1cb3))


### 📚 Documentation

* **decisions:** propose a standard-library-only kind (0011) ([#58](https://github.com/andronics/template-python/issues/58)) ([c3d79a8](https://github.com/andronics/template-python/commit/c3d79a8d933f736b86855c6f26d03f549a7b314c))

## [2.4.6](https://github.com/andronics/template-python/compare/v2.4.5...v2.4.6) (2026-11-04)


### 📚 Documentation

* **decisions:** say Approved, not Accepted ([#55](https://github.com/andronics/template-python/issues/55)) ([d94d8b0](https://github.com/andronics/template-python/commit/d94d8b024832cf7a9806f7e00e924d0e33a4cea0))

## [2.4.5](https://github.com/andronics/template-python/compare/v2.4.4...v2.4.5) (2026-11-03)


### 📚 Documentation

* **adr:** accept a built-in health command ([#52](https://github.com/andronics/template-python/issues/52)) ([f1ffa67](https://github.com/andronics/template-python/commit/f1ffa67de8f9fd63cdbdb6301a8ac46af29131a7))

## [2.4.4](https://github.com/andronics/template-python/compare/v2.4.3...v2.4.4) (2026-11-03)


### 🐛 Bug Fixes

* hand pre-commit's ruff hooks the files CI's ruff checks ([#50](https://github.com/andronics/template-python/issues/50)) ([8e665f1](https://github.com/andronics/template-python/commit/8e665f1b34fa42119c0bb51a515cab5ac27196d7))

## [2.4.3](https://github.com/andronics/template-python/compare/v2.4.2...v2.4.3) (2026-11-03)


### 🐛 Bug Fixes

* show whether a secret is set in the config command, and test CLI errors without colours ([#47](https://github.com/andronics/template-python/issues/47)) ([9651718](https://github.com/andronics/template-python/commit/9651718130b49845e11ee9b23bca02a2f432596b))


### 📚 Documentation

* migration notes from the qbt-rules dashboard and CLI ports ([#46](https://github.com/andronics/template-python/issues/46)) ([9e3749d](https://github.com/andronics/template-python/commit/9e3749d3dfc8948dbdd8823ff181a8c9cfc69a91))
* Typer's Annotated positional trap, and the metavar that renames a flag ([#49](https://github.com/andronics/template-python/issues/49)) ([9692e8e](https://github.com/andronics/template-python/commit/9692e8e00835f521be536de1a132eab346753eec))

## [2.4.2](https://github.com/andronics/template-python/compare/v2.4.1...v2.4.2) (2026-11-03)


### 🐛 Bug Fixes

* warn when a background thread misses its join timeout ([#43](https://github.com/andronics/template-python/issues/43)) ([0f02a61](https://github.com/andronics/template-python/commit/0f02a61daa78063d1e6d2c05deec50fb8875102e))


### 📚 Documentation

* notes from the qbt-rules API port ([#44](https://github.com/andronics/template-python/issues/44)) ([822f010](https://github.com/andronics/template-python/commit/822f010078f01a9bd38734e7de534791d59dede8))

## [2.4.1](https://github.com/andronics/template-python/compare/v2.4.0...v2.4.1) (2026-11-03)


### 🐛 Bug Fixes

* run services in their state directory, not / ([#40](https://github.com/andronics/template-python/issues/40)) ([4cc1029](https://github.com/andronics/template-python/commit/4cc10293096a9f2564713596409e4a3fc59f6cc1))


### 📚 Documentation

* guidance for staged migrations, from qbt-rules ([#41](https://github.com/andronics/template-python/issues/41)) ([e2ea5e6](https://github.com/andronics/template-python/commit/e2ea5e6403589b8f6d1d418c26e0611f1025b968))

## [2.4.0](https://github.com/andronics/template-python/compare/v2.3.4...v2.4.0) (2026-11-03)


### ✨ Features

* a lifespan with background threads, and /readyz 503 when one dies ([#36](https://github.com/andronics/template-python/issues/36)) ([332e9df](https://github.com/andronics/template-python/commit/332e9df20ff67ff1f7c5b573ef40e71f1a96eaa9))
* a Prometheus /metrics endpoint on interpose's registry ([#38](https://github.com/andronics/template-python/issues/38)) ([f5d0bb6](https://github.com/andronics/template-python/commit/f5d0bb62cd988b047241800e2455d4060479dfaf))
* commit docs/openapi.json and fail CI when it drifts or breaks undeclared ([#35](https://github.com/andronics/template-python/issues/35)) ([449ee36](https://github.com/andronics/template-python/commit/449ee36427021e93008df871130651348cc4fca5))


### 📚 Documentation

* one uvicorn process per pod, scale by replicas, a singleton scheduler ([#39](https://github.com/andronics/template-python/issues/39)) ([642df6c](https://github.com/andronics/template-python/commit/642df6c062eee0a067cf73ea403cb394f37f9092))

## [2.3.4](https://github.com/andronics/template-python/compare/v2.3.3...v2.3.4) (2026-11-02)


### 🐛 Bug Fixes

* the PR template asks whether a PR was generated, not by what ([#29](https://github.com/andronics/template-python/issues/29)) ([43f3241](https://github.com/andronics/template-python/commit/43f324122b3fedb1527795a7459ce6a4a1edb711))

## [2.3.3](https://github.com/andronics/template-python/compare/v2.3.2...v2.3.3) (2026-11-02)


### 🐛 Bug Fixes

* the design-record template asks for people only as authors ([#27](https://github.com/andronics/template-python/issues/27)) ([ea9683d](https://github.com/andronics/template-python/commit/ea9683d197e4332bba78c06fec686e0449cd91d3))

## [2.3.2](https://github.com/andronics/template-python/compare/v2.3.1...v2.3.2) (2026-11-02)


### 📚 Documentation

* migrating a project with no template history ([#25](https://github.com/andronics/template-python/issues/25)) ([613524d](https://github.com/andronics/template-python/commit/613524d7d9dfc3ce4fb747de9108e378e3b16b02))

## [2.3.1](https://github.com/andronics/template-python/compare/v2.3.0...v2.3.1) (2026-11-02)


### 📚 Documentation

* record FastAPI as the only web framework for services (0004) ([#23](https://github.com/andronics/template-python/issues/23)) ([47e893a](https://github.com/andronics/template-python/commit/47e893a82d1a4f61a04c9914a384da7ee63ff940))

## [2.3.0](https://github.com/andronics/template-python/compare/v2.2.0...v2.3.0) (2026-11-02)


### ✨ Features

* generated config.py on interpose v0.2.0's typed accessors ([#20](https://github.com/andronics/template-python/issues/20)) ([556e84b](https://github.com/andronics/template-python/commit/556e84b4ede93941354a836661df5b335bda236d))

## [2.2.0](https://github.com/andronics/template-python/compare/v2.1.0...v2.2.0) (2026-11-02)


### ✨ Features

* generated config.py on interpose (0003) ([#18](https://github.com/andronics/template-python/issues/18)) ([b7a0ce4](https://github.com/andronics/template-python/commit/b7a0ce4090251e3cace3fc8124d89d97567ec2f6))

## [2.1.0](https://github.com/andronics/template-python/compare/v2.0.4...v2.1.0) (2026-11-02)


### ✨ Features

* a scheduled tag-check workflow for git-tag-pinned dependencies (0002) ([#14](https://github.com/andronics/template-python/issues/14)) ([8f9c8c6](https://github.com/andronics/template-python/commit/8f9c8c62886390118008e70f4a9ab9918440c6eb))

## [2.0.4](https://github.com/andronics/template-python/compare/v2.0.3...v2.0.4) (2026-11-02)


### 📚 Documentation

* record what the first interpose consumers showed (0003) ([#15](https://github.com/andronics/template-python/issues/15)) ([eb3a5bb](https://github.com/andronics/template-python/commit/eb3a5bbb1c9db6da3f7ee6065d51fe108500fabb))

## [2.0.3](https://github.com/andronics/template-python/compare/v2.0.2...v2.0.3) (2026-11-02)


### 📚 Documentation

* propose interpose config and a tag-check workflow ([#12](https://github.com/andronics/template-python/issues/12)) ([3dfbecd](https://github.com/andronics/template-python/commit/3dfbecd82b6a81b51549a837208663f4e87c6a7e))

## [2.0.2](https://github.com/andronics/template-python/compare/v2.0.1...v2.0.2) (2026-11-02)


### 📚 Documentation

* migration scratch off /tmp, and interpose has no container overlay ([#9](https://github.com/andronics/template-python/issues/9)) ([ddf46b0](https://github.com/andronics/template-python/commit/ddf46b0e0dcad648ee50c8c3e7284532b85e3c6c))

## [2.0.1](https://github.com/andronics/template-python/compare/v2.0.0...v2.0.1) (2026-11-02)


### 📚 Documentation

* point the migration prompts at the v2.x releases ([#6](https://github.com/andronics/template-python/issues/6)) ([a797e77](https://github.com/andronics/template-python/commit/a797e77b424d8e788be8757eee2bf9a3cb8c724f))

## [2.0.0](https://github.com/andronics/template-python/compare/v1.0.0...v2.0.0) (2026-11-02)


### ⚠ BREAKING CHANGES

* require template-base v2.0.0 ([#1](https://github.com/andronics/template-python/issues/1))

### ✨ Features

* require template-base v2.0.0 ([#1](https://github.com/andronics/template-python/issues/1)) ([9fe6c5a](https://github.com/andronics/template-python/commit/9fe6c5ad80c5af2b6de58e7ddf34f01122c719fd))


### 🐛 Bug Fixes

* pin astral-sh/setup-uv v10.3.3 ([#3](https://github.com/andronics/template-python/issues/3)) ([ea93f60](https://github.com/andronics/template-python/commit/ea93f60ed91513b0e957c32c0fcf9f529d515dde))
* tell new projects to fill .github/repository.toml, and align the hadolint pin ([#4](https://github.com/andronics/template-python/issues/4)) ([6be89b8](https://github.com/andronics/template-python/commit/6be89b850602bc1d96a6a8a0cbed05a7b104e8da))
