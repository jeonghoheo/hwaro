# Stage 6 하드닝 검수 기록 — 외부 glTF·밉 sampler 렌더·임베드 텍스처 예산 런타임 (2026-12-14)

이전: `docs/review/stage6.md`(Stage 6 본편, `main` `3c984d1`). 설계 참조: `docs/design/stage6-plan.md`.
판정: **합격** — 1차 검수 수정필요 2(낮음 2) → 전건 수정 → 재검수 2/2 닫힘, 신규 지적 0.

작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage6h`, 브랜치 `feat/stage6-hardening`(기준 `3c984d1`). **커밋·푸시 안 함(사용자 몫).**

## 단위와 증거

| 단위 | 산출물 | 실측 증거 |
|---|---|---|
| 외부 Khronos glTF 2종 | `stage3/assets/BoxTextured.glb`(5956B, md5 `81b635f879b8095e5eba7d255cabb3ab`), `stage3/assets/BoxAnimated.glb`(11944B, md5 `98dc0ea4fd7fd556ff1c250d5dd2087b`), `stage3/assets/README.md`(CC BY 4.0 © 2017 Cesium, 출처 URL) | `smoke_gltfhard.sh` 5프레임 2회 렌더 5/5 PNG md5 동일. BoxTextured: 256×256 팔레트 PNG·minFilter 9986 → TEXTURE `label=assets/BoxTextured.glb#image0 mip_levels=9 format=Rgba8UnormSrgb bytes=349524 level0=262144`, 전경 9216px·709색·473유채색, `texture_bytes=963924`(canvas 614400+349524), GLTF `prims=1 nodes=1 images=1 textures=1 animations=0 duration=0`. BoxAnimated: `prims=2 nodes=2 animations=1 duration=3.70833`, 포즈 4프레임 t=0/1.25/1.875/end — 수식 오차 ≤1.6e-7, 투영 bbox 오차 ≤1px, 면 픽셀 `(64,113,169)`·`(169,88,168)` 공식 일치, 변화 픽셀 12636/2564/946/2176 |
| glTF `*Mipmap*` sampler 렌더 프레임 | `stage3/scenes/gltfhard_scene.js`(89줄), `stage3/smoke_gltfhard.sh`(653줄) | BoxTextured 9레벨 밉 체인을 실제 렌더한 프레임(위 TEXTURE 로그·전경/색 검사·2회 렌더 md5). 스모크 Python 검사 원문은 `stage3/run/gltfhard_checks.log`(tee, ignored)에 보존 |
| 임베드 텍스처 예산 초과 런타임 | `stage3/tools/make_gltf_fixtures.py`의 `neg_texture_budget.glb`(4096×4096 PNG, 74152B, md5 `a3a784144ad98ba3f81029b14206c205`), `stage3/smoke_gltfext.sh` 음성 목록 | 잡이 `hw: texture_budget_exceeded: glb run/gltfext_neg/neg_texture_budget.glb needs 67108864 bytes for 1 texture(s), ... cap is 67108864 bytes`로 실패. `GLTFEXT SMOKE OK` 음성 9/9, 17프레임·17/17 md5 유지 |
| 문서 정합 | `README.md`, `stage3/README.md`, `stage3/assets/README.md`, `docs/review/stage6.md`, 본 문서 | 위 실측 수치로 갱신, `docs/review/stage6.md`의 stale "커밋·푸시 안 함" → `main` `3c984d1`로 정정 |

코드 변경(`stage3/src/engine.rs`, `stage3/src/glb.rs`) 0 — 외부 2종은 기존 로더·렌더러로 동작했다. 기존 authored fixture 4종 md5·baseline·Cargo.lock·기존 스모크 산출물 변경 0, 새 의존성 0.

## 최종 게이트 (2026-12-14, 하드닝 워크트리 메인 실측)

| 명령 | 결과 |
|---|---|
| `cargo test --release` | **15 passed, 0 failed** |
| `bash smoke_gltfhard.sh` | **`GLTFHARD SMOKE OK`** (5프레임, 2회 5/5 md5, ffprobe 5, checks 0 problems) |
| `bash smoke_gltfext.sh` | **`GLTFEXT SMOKE OK`** (17프레임, 음성 9/9, `texture_budget_exceeded` 런타임 실패) |
| `bash smoke_gltf.sh` | `GLTF SMOKE OK` (48프레임, 48/48 md5) |
| `bash smoke.sh` / `smoke_postfx.sh` / `smoke_texlight.sh` / `smoke_multitex.sh` / `smoke_scenefinish.sh` | 전부 OK (`KIT`/`POSTFX`/`TEXLIGHT`/`MULTITEX`/`SCENEFINISH`) |
| `bash regress.sh` | **`BASELINE OK (4)`** (기존 4씬 PNG md5 불변) |
| `bash tear/run.sh --node` | **`TEAR CONTRACT OK (7)`** |
| `RUNS=5 bash tear/run.sh` (메인 트리 node_modules, 하드닝 바이너리) | **`TEAR CONTRACT OK (7)`** — 5/5 test files, 7 contracts, runs=5, 5179ms; 출력 보존 `stage3/run/tear_runs5.log`(ignored) |

## 검수 이력

1차(reviewer, hy4-flash, 2026-12-14): 수정필요 2(낮음 2).

| # | 심각도 | 지적 | 수정 |
|---|---|---|---|
| 1 | 낮음 | `docs/review/stage6.md`:56·`stage3/README.md`:231의 실측 수치가 스모크 출력 로그로 보존되지 않아 재대조 불가 | `smoke_gltfhard.sh`의 Python 검사 출력을 `tee run/gltfhard_checks.log`로 보존(pipefail로 실패 전파 유지), 두 문서에 로그 경로 명시 후 스모크 재실행(로그 7024B) |
| 2 | 낮음 | `docs/review/stage6.md`:47의 tear MBT `RUNS=5` 실행 여부 미확인 | `RUNS=5 bash tear/run.sh` 실측(5/5 files, 7 contracts, 5179ms, `TEAR CONTRACT OK (7)`), 출력 보존 `stage3/run/tear_runs5.log`, 문서 반영 |

2차(reviewer): 지적 2건 수정 확인(로그·문서 수치 일치, pipefail 전파, tear 근거), 신규 지적 0. 검수자는 테스트를 독립 재실행하지 않고 산출물·코드 정적 대조로 판정했다(메인 실측 인용).

## 미검증·한계

- 외부 실사용 glTF 파일은 Khronos `BoxTextured.glb`·`BoxAnimated.glb` 2종만 실측했다. 다른 외부 파일은 미검증이며, 서브셋 밖 기능(JPEG/WebP/KTX2·Draco/meshopt·skins·morph/cameras·alpha blend/KHR extensions·비균일 애니메이션 스케일·non-OPAQUE·normal/occlusion/emissive/metallicRoughness 텍스처)은 명시적 에러로 거부한다.
- `*Mipmap*` sampler 중 minFilter 9986(NearestMipmapLinear)만 실제 렌더 프레임으로 검증했다. 9984/9985/9987은 enum 단위 테스트만 있다.
- 임베드 텍스처 예산 초과는 런타임 실측했지만, 텍스처 생성 자체가 64MiB 캡을 넘는 단일 텍스처 케이스이고 다중 텍스처 합산 초과 케이스는 별도 실측하지 않았다.
- 부모 이동+자식 회전의 단일 프레임 동시 채널은 단위 테스트로만 증명(Stage 6 본편과 동일).
- Apple M1/Metal(wgpu 31)에서만 실측. 크로스 플랫폼/소프트웨어 폴백 미검증.
