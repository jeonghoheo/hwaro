# Stage 6 검수 기록 — glTF 실전 확장: 머티리얼·임베드 텍스처·노드 애니메이션 (2026-12-14)

설계: `docs/design/stage6-plan.md`. 이전: `docs/review/stage5.md`.
판정: **합격** — 1차 검수 수정필요 2(낮음 2) → 전건 수정 → 재검수 2/2 닫힘, 신규 지적 0.

작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage6`, 브랜치 `feat/stage6-gltfext`(기준 `origin/main` = `588a4b3`). **커밋·푸시 안 함(사용자 몫).**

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

## 미검증·한계 (숨기지 않고 남김)

- 외부 실사용 glTF 파일로는 미검증 — authored fixture 4종으로만 실측했다. JPEG/WebP/KTX2·Draco/meshopt·skins·morph/cameras·alpha blend·KHR extensions는 명시적으로 거부한다.
- 비균일 월드 스케일 애니메이션은 엔진 draw가 균일 스케일만 지원하므로 명시적 에러(정적 파일은 기존처럼 스케일을 버텍스에 굽는다).
- sampler의 `*Mipmap*` 글리프→밉 체인 생성·예산 경로는 단위 테스트(enum 매핑)와 공용 `generate_mips` 코드 경로 검증만 하고, glTF 밉 텍스처를 실제 렌더한 프레임은 없다(기존 `smoke_multitex.sh`의 kit 밉 경로는 실측 통과).
- `texture_budget_exceeded`는 glTF 임베드 텍스처에서 런타임 실측하지 않았다(코드 검증만; 기존 캔버스 예산 검사 경로 공용).
- 부모 이동+자식 회전의 단일 프레임 동시 채널은 단위 테스트로 증명했고, 장면 프레임은 Move(부모 이동→자식 월드 pos 승계)와 Spin(자식 회전)으로 분리 실측했다.
- `tear/run.sh` MBT `RUNS=5`는 Stage 6에서 재실행하지 않았다(Stage 5에서 통과; Stage 6은 store/소켓/동시성 코드를 건드리지 않음). plain node 드라이버 계약 7종은 통과.
- Apple M1/Metal(wgpu 31)에서만 실측.
