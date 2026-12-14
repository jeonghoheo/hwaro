# Stage 6 검수 기록 — glTF 실전 확장: 머티리얼·임베드 텍스처·노드 애니메이션 (2026-12-14)

설계: `docs/design/stage6-plan.md`. 이전: `docs/review/stage5.md`.
판정: **합격** — 1차 검수 수정필요 2(낮음 2) → 전건 수정 → 재검수 2/2 닫힘, 신규 지적 0.

작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage6`, 브랜치 `feat/stage6-gltfext`(기준 `origin/main` = `588a4b3`). **커밋·푸시 완료(`main` `3c984d1`, 2026-12-14).** 하드닝은 별도 워크트리 `hwaro-stage6h`, 브랜치 `feat/stage6-hardening`에서 진행.

## 단위와 증거

| 단위 | 산출물 | 실측 증거 |
|---|---|---|
| S6-A 텍스처 | `glb.rs` baseColorTexture·TEXCOORD_0·임베드 PNG·sampler, `engine.rs` sRGB 업로드·밉·예산·중복 제거·로그 | `gltf_tex.glb`(1840B, md5 `02628104…`): 좌 사분면+회색이 sRGB→linear·lambert k 공식과 일치(회색 55≠128), 우 factor [0.5,1,0.5] 채널별 곱 일치 · `gltf_wrap.glb`(1956B, `3e261f85…`): Clamp uv>1=(가장자리 색) vs Repeat=(반복 사분면) 구분 · 공유 이미지 2노드/2재질에 TEXTURE 1줄(`format=Rgba8UnormSrgb bytes=256 level0=256`) · `texture_bytes=615424`(canvas 614400 + 4×256) |
| S6-B 애니메이션 | `glb.rs` animations 파싱·STEP/LINEAR/slerp/CUBICSPLINE 평가·계층 합성·균일 스케일 검증, `engine.rs` `__hw.gltfPose`·State.gltf_assets, PRELUDE `animations/duration/pose` | `gltf_anim.glb`(2060B, `3a6c2b6d…`): 3애니메이션 1초 · Move centroid 74.0→159.5→245.0, 끝 너머 md5=끝·음수 시간 md5=t0 · Spin z=0.78540 rad, bbox 108×108(기대 109.2), 변화 3308px, 이름 선택 md5=인덱스 선택 · Pulse coverage 5304/8192/12012(비 1.5445/2.2647, 기대 1.5625/2.25) · `gltf_anim_tex.glb`(2016B, `ae16b124…`): 애니메이션 중 사분면·회색 색 유지 |
| 통합 | `scenes/gltfext_scene.js`(122줄, 17프레임) · `smoke_gltfext.sh`(604줄) · `tools/make_gltf_fixtures.py`(620줄) | `GLTFEXT SMOKE OK` — 17프레임 2회 렌더 PNG md5 17/17 동일 · ffprobe 17 · 픽셀·로그 0 problems · 음성 8/8(JPEG mime·image uri·alphaMode BLEND·normalTexture·TEXCOORD_0 누락·weights·알 수 없는 interpolation·비균일 애니메이션 스케일) |

## 최종 게이트 (2026-12-14, 수정 후 메인 실측)

| 명령 (`stage3/`) | 결과 |
|---|---|
| `cargo test --release` | **15 passed, 0 failed** (glb 단위 테스트: 정적 Box·텍스처·uv·sampler·애니메이션 수식·계층 합성·거부·오버플로 stride) |
| `bash smoke_gltfext.sh` | **`GLTFEXT SMOKE OK`** (17프레임) |
| `bash smoke_gltf.sh` | `GLTF SMOKE OK` (기존 Box.glb 경로 무변) |
| `bash smoke.sh` | `KIT SMOKE OK` |
| `bash smoke_postfx.sh` / `smoke_texlight.sh` / `smoke_multitex.sh` / `smoke_scenefinish.sh` | 전부 OK |
| `bash regress.sh` | **`BASELINE OK (4)`** (기존 4씬 PNG md5 불변) |
| `bash tear/run.sh --node` | **`TEAR CONTRACT OK (7)`** (fresh worktree에 @anomaly/tear node_modules가 없어 같은 계약의 plain node 드라이버로 실행) |
| 범위 | 수정 `stage3/src/{glb,engine}.rs`, `stage3/assets/README.md`, 상위 설계 §5 포인터(+1줄); 신규 `docs/design/stage6-plan.md`, `docs/review/stage6.md`, `stage3/scenes/gltfext_scene.js`, `stage3/smoke_gltfext.sh`, `stage3/tools/make_gltf_fixtures.py`, `stage3/assets/gltf_{tex,wrap,anim,anim_tex}.glb`. 금지 파일·baseline·기존 scenes/smokes·Cargo.lock 변경 0, 새 의존성 0 |

## 검수 이력

1차(reviewer, hy4-flash, 2026-12-14): 수정필요 2.

| # | 심각도 | 지적 | 수정 |
|---|---|---|---|
| 1 | 낮음 | `stage3/src/glb.rs` 접근자 need 계산이 unchecked라 거대 byteStride에서 release wrap→패닉 가능 | `accessor_need` checked 산술 헬퍼를 floats/uvs/indices에 적용, byteStride `usize::try_from` 에러, 회귀 테스트 `rejects_overflowing_byte_stride_without_panicking` 추가 |
| 2 | 낮음 | 계획 §3의 Spin 이름/인덱스 스모크 증명·부모+자식 동시 합성 서술이 실제 검증 범위와 불일치 | 장면 t=16 Spin by-name 프레임 + 스모크 md5(t16)==md5(t9) 추가(FRAMES 17); 계획 §3 항목 5·7을 실제 범위(동시 합성은 단위 테스트, 장면은 Move 월드 pos 승계·Spin 회전 실측)로 정정 |

2차(reviewer): 2건 코드·문서 정적 확인, 신규 지적 0.

## 미검증·한계 (하드닝 후 갱신, 2026-12-14)

- 외부 실사용 glTF 파일은 Khronos `BoxTextured.glb`·`BoxAnimated.glb` 2종을 실제 로드·렌더·포즈 검증했다. 다만 외부 파일 커버리지는 이 2종 샘플에 한정되며 다른 외부 파일은 미검증이다. JPEG/WebP/KTX2·Draco/meshopt·skins·morph/cameras·alpha blend·KHR extensions는 명시적으로 거부한다.
- 비균일 월드 스케일 애니메이션은 엔진 draw가 균일 스케일만 지원하므로 명시적 에러(정적 파일은 기존처럼 스케일을 버텍스에 굽는다).
- sampler의 `*Mipmap*` 중 minFilter 9986(NearestMipmapLinear)은 `BoxTextured.glb` 256×256 팔레트 PNG로 9레벨 밉 체인 업로드·실제 렌더 프레임을 검증했다(`mip_levels=9 bytes=349524 level0=262144`, 전경 9216px·709색). 다른 밉 필터(9984/9985/9987)는 enum 단위 테스트만 있다.
- `texture_budget_exceeded`는 glTF 임베드 텍스처에서 런타임 실측했다 — `neg_texture_budget.glb`(4096×4096 PNG, 74152B)이 잡을 `texture_budget_exceeded`로 실패(`smoke_gltfext.sh` 음성 9/9).
- 부모 이동+자식 회전의 단일 프레임 동시 채널은 단위 테스트로 증명했고, 장면 프레임은 Move(부모 이동→자식 월드 pos 승계)와 Spin(자식 회전)으로 분리 실측했다.
- `tear/run.sh` MBT `RUNS=5`는 Stage 6 본편에서는 미실행이었고, 하드닝에서 메인 트리(하드닝 바이너리, tear node_modules)로 실행해 5/5 test files·7 contracts·runs=5·5179ms·`TEAR CONTRACT OK (7)`를 실측했다(출력 보존: `stage3/run/tear_runs5.log`, ignored; main 트리 `stage3/tear/run/tear.log`). plain node 드라이버 계약 7종도 통과.
- Apple M1/Metal(wgpu 31)에서만 실측.

## 후속 하드닝 (2026-12-14) — Stage 6 미검증 4건 해소

작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage6h`, 브랜치 `feat/stage6-hardening`(기준 `3c984d1`). 코드 변경(engine.rs/glb.rs) 0 — 외부 2종은 기존 로더·렌더러로 동작했다. 검수 기록은 `docs/review/stage6-hardening.md`.

| 항목 | 산출물 | 실측 증거 |
|---|---|---|
| 외부 Khronos glTF 2종 | `assets/BoxTextured.glb`(5956B, md5 `81b635f8…`), `assets/BoxAnimated.glb`(11944B, md5 `98dc0ea4…`), `assets/README.md` 라이선스(CC BY 4.0 © 2017 Cesium) | `smoke_gltfhard.sh` 5프레임 2회 렌더 5/5 md5 동일. BoxTextured: 팔레트 PNG 256×256·minFilter 9986 → TEXTURE `label=assets/BoxTextured.glb#image0 format=Rgba8UnormSrgb mip_levels=9 bytes=349524 level0=262144`, 전경 9216px·709색·473유채색, `texture_bytes=963924`(canvas 614400+349524). 스모크 Python 검사 출력 전체는 `run/gltfhard_checks.log`에 tee로 보존(실측 수치 원문). BoxAnimated: 무명 애니메이션 1개·duration 3.70833s(node2 rotation LINEAR 1.25..2.5s, node0 translation LINEAR 0..3.70833s), 포즈 4프레임 t=0/1.25/1.875/end — 포즈 수식 오차 ≤1.6e-7, 투영 bbox 오차 ≤1px, 면 픽셀 `(64,113,169)`·`(169,88,168)` 공식 일치, 변화 픽셀 12636/2564/946/2176 |
| glTF `*Mipmap*` sampler 렌더 프레임 | `scenes/gltfhard_scene.js`, `smoke_gltfhard.sh`(5프레임) | BoxTextured 9레벨 밉 체인을 실제 렌더한 프레임(위 TEXTURE 로그·픽셀 검사·2회 렌더 md5) |
| 임베드 텍스처 예산 초과 런타임 | `tools/make_gltf_fixtures.py`의 `neg_texture_budget.glb`(4096×4096 PNG, 74152B, md5 `a3a78414…`), `smoke_gltfext.sh` 음성 목록 | 잡이 `hw: texture_budget_exceeded: glb run/gltfext_neg/neg_texture_budget.glb needs 67108864 bytes for 1 texture(s), ... cap is 67108864 bytes`로 실패. `GLTFEXT SMOKE OK` 음성 9/9, 17프레임 유지 |
| 문서 정합 | `README.md`, `stage3/README.md`, `stage3/assets/README.md`, 본 문서 | 위 실측 수치로 갱신 |
| 전체 게이트(하드닝 워크트리 재실측) | — | `cargo test --release` 15/15 · `GLTFHARD SMOKE OK`(5프레임) · `GLTFEXT SMOKE OK`(17프레임, 음성 9/9) · `GLTF SMOKE OK` · `KIT SMOKE OK` · `POSTFX SMOKE OK` · `TEXLIGHT SMOKE OK` · `MULTITEX SMOKE OK` · `SCENEFINISH SMOKE OK` · `BASELINE OK (4)` · `TEAR CONTRACT OK (7)`(`--node`) · tear MBT `RUNS=5`(main 트리 node_modules, 하드닝 바이너리): 5/5 files·7 contracts·5179ms·`TEAR CONTRACT OK (7)` |

남은 미검증: 위 "미검증·한계" 목록과 같다(외부 파일 2종 한정, 9984/9985/9987 밉 필터 enum 단위테스트만, 비균일 애니메이션 스케일 거부, Metal 실측만).
