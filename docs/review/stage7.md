# Stage 7 검수 기록 — glTF 재질 확장: JPEG · PBR 텍스처 슬롯 · alpha/doubleSided · 카메라 허용 (2026-12-14)

이전: `docs/review/stage6-hardening.md`(`main` `e2421d5`). 설계: `docs/design/stage7-plan.md`. 조사: `docs/research/gltf-coverage.md`.
판정: **합격** — 1차 검수 수정필요 2(중간 1·낮음 1) → 전건 수정 → 재검수 통과, 신규 지적 0(선택 사항 1: ignored 구형 프로브 로그).

작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/stage7`, 브랜치 `feat/stage7`(기준 `e2421d5`).

## 단위와 증거

| 단위 | 산출물 | 실측 증거 |
|---|---|---|
| S7-A 이미지·의존성 | `stage3/Cargo.toml`·`Cargo.lock`(`jpeg-decoder = "0.3"`), `engine.rs` `decode_jpeg`/`decode_image` | 임베드 JPEG(RGB24·L8→RGBA8, TEX_MAX_PX 상한), PNG 유지. 텍스처 중복 제거 키 `(image_index, sampler, srgb)`, sRGB(base/emissive) vs 선형(MR/normal/occlusion) 업로드, 모든 슬롯 예산 합산 |
| S7-B 파서 | `stage3/src/glb.rs` | `Material`/`Prim` PBR 필드·factor·alphaMode Opaque/Mask/Blend·alphaCutoff·doubleSided·emissiveFactor(비0 0..1)·needs_pbr, `cameras` 무시, 모든 textureInfo texCoord 0 검증, PNG/JPEG만 허용, skins/morph/extensions/sparse/외부URI/비-TRIANGLES 거부 유지. 단위테스트 16→20 |
| S7-C 엔진 | `stage3/src/engine.rs` | PBR 파이프라인 8종(포맷 LDR/HDR × shadow × opaque-mask/blend), `bgl_pbr` group1 0..9, WGSL `vs3p`/`fs3p`/`fs3p_shadow`(근사 PBR: MR/roughness/metallic, 파생 TBN normal map, occlusion mix, emissive, MASK discard, BLEND 알파), uniform 288→336B 꼬리(pbr0/1/2), blend 2바퀴·shadow 비-Opaque 제외, glTF mesh 직접 material 설정·PRELUDE material 호출 제거, `GLTF_PBR` 로그, `PBR_ALPHA_WAIVER`(center+corner, 캔버스당 1회) |
| 예산·인덱스·자체검사 | `stage3/src/store.rs`(128MiB), `engine.rs` | 실제 Khronos 대형 텍스처(2048² 4~5장=64~80MiB) 수용 위해 `TEXTURE_CAP_BYTES` 64→128MiB. glTF/kit 인덱스 버퍼 4B 0패딩(u16 홀수 인덱스 wgpu 정렬 패닉 해결). 코너 자체검사를 픽셀 광선 추적(Camera basis)으로 일반화: 미적중→clear, sampled/shadow→커버리지, non-sampled interior→해석 색; 기존 corner-clear 씬은 동일 판정. `stage3/src/main.rs` cap 문자열 동적화 |
| S7-D 픽스처·스모크 | `stage3/tools/make_gltf_fixtures.py`, `scenes/gltf7_scene.js`, `smoke_gltf7.sh`, `smoke_gltfext.sh`, `assets/gltf_*.glb` 8종 | 긍정 8종: `gltf_jpeg`(임베드 JPEG baseColor) · `gltf_camera` · `gltf_alpha_mask` · `gltf_alpha_blend`(doubleSided) · `gltf_pbr_mr` · `gltf_pbr_occlusion` · `gltf_pbr_emissive` · `gltf_pbr_normal`. 음성 3종 교체: `neg_webp_mime`·`neg_alpha_invalid`·`neg_texcoord1`; 유지 6종(`neg_texture_budget`는 2×4096²=128MiB로 갱신). 기존 긍정 4종 md5 불변 |
| 조사 재측정 | `stage3/tools/gltf_coverage_probe.py`, `docs/research/gltf-coverage.md` | Khronos 10종 재프로브 **8/10** (Duck·Avocado·BoomBox·DamagedHelmet·WaterBottle·Lantern·CesiumMilkTruck·AlphaBlendModeTest; 실패 Fox=skins·AnimatedMorphCube=morph/weights). 프로브 하네스는 모든 노드 bbox 자동 프레이밍(작은 BoomBox 2cm 서브픽셀 방지). 원래 0/10은 로드 단계 실패라 비교 유효 |
| 문서 | `README.md`, `stage3/README.md`, `stage3/assets/README.md`, `AGENTS.md`, `docs/design/stage7-plan.md` | 실제 구현·한계·수치·로그 형식·의존 라이선스(jpeg-decoder MIT/Apache-2.0)·음성/픽스처 설명 정합 |

코드 변경 핵심: `stage3/src/glb.rs`(+590/-63), `stage3/src/engine.rs`(+772/-94 등), `main.rs` 7줄, `store.rs` 1줄, `Cargo.toml` 1줄. 새 스모크/장면/생성기·문서·신규 GLB 8종(합계 ~13KB).

## 해소 경과(실측)

1. 초기 재프로브 2/10 — 2048² 텍스처 4~5장이 64MiB 예산 초과(4종), CesiumMilkTruck 코너 자체검사 실패, AlphaBlendModeTest u16 인덱스 18B wgpu 정렬 패닉.
2. 예산 128MiB·인덱스 4B 패딩·코너 광선 자체검사 수정 → 7/10. BoomBox는 예산 통과 후 2cm 모델이 고정 카메라에서 0.1px 미만(분석 광선은 맞히나 래스터 픽셀 없음).
3. 프로브 하네스 자동 프레이밍(모든 노드, fit_scale=1.6/max_extent, center 주입) → **8/10**. 남은 2종은 명시적 로드 거부(Fox skins, AnimatedMorphCube SCALAR weights).

## 최종 게이트 (2026-12-14, 워크트리 메인 실측, 로그 `stage3/run/stage7_gate/*.log` ignored)

| 명령 | 결과 |
|---|---|
| `cargo test --release` | **20 passed, 0 failed** |
| `bash smoke_gltf7.sh` | **`GLTF7 SMOKE OK`** (8프레임, 2회 8/8 md5, ffprobe 8, 픽셀/로그 검사 0 problems) |
| `bash smoke_gltfext.sh` | **`GLTFEXT SMOKE OK`** (17프레임, 17/17 md5, 음성 9/9) |
| `bash smoke_gltfhard.sh` | `GLTFHARD SMOKE OK` (5프레임) |
| `bash smoke_gltf.sh` | `GLTF SMOKE OK` (48프레임) |
| `bash smoke.sh` / `smoke_postfx.sh` / `smoke_texlight.sh` / `smoke_multitex.sh` / `smoke_scenefinish.sh` | 전부 OK(`KIT`/`POSTFX`/`TEXLIGHT`/`MULTITEX`/`SCENEFINISH`) |
| `bash regress.sh` | **`BASELINE OK (4)`** (기존 4씬 PNG md5 불변) |
| `bash tear/run.sh --node` | **`TEAR CONTRACT OK (7)`** |
| `python3 tools/gltf_coverage_probe.py` | **8/10** (`covered 8, failed 2: Fox skins, AnimatedMorphCube morph targets/weights`) |

스모크 실측 핵심: `gltf7` JPEG 좌(183,5,6)/우(5,90,183), MR 좌(255,255,255)/우(150,150,150), occlusion 153, emissive (128,28,0), normal 107 vs 125, MASK 좌(255,33,0)/우 clear(8,10,15), BLEND (132,21,7); TEXTURE 8건(sRGB/선형 구분), GLTF_PBR 6줄, PBR_ALPHA_WAIVER 1줄.

## 검수 이력

1차(reviewer, hy4-flash, 정적 대조 + 메인 실측 로그 인용): 수정필요 2.

| # | 심각도 | 지적 | 수정 |
|---|---|---|---|
| 1 | 중간 | `engine.rs` PBR alpha 프레임에서 corner도 면제(`corner_ok=true`)하는데 `PBR_ALPHA_WAIVER` 로그·plan §1은 center만 완화라고 기술 | 로그 문구·engine 주석·`stage3/README.md`·plan §1을 center+corner 면제로 정정(코드 동작 유지). `smoke_gltf7`·`smoke_gltfext` 재실행 OK(md5 동일) |
| 2 | 낮음 | `stage3/assets/README.md` neg_texture_budget 설명이 1×4096²·64MiB cap으로 잔존 | 2×4096²(134,217,728B=128MiB)·128MiB cap+canvas로 갱신 |

2차(reviewer): 지적 2건 수정 확인(코드·로그·plan·README 정합), 신규 지적 0. 남은 낮음 1건은 ignored 구형 프로브 산출물의 옛 로그 문구(커밋 대상 아님, 최종 프로브 재실행으로 갱신).

## 미검증·한계

- PBR 셰이딩은 근사(단일 방향광+앰비언트, 정식 metallic-roughness BRDF/IBL/다중광원 없음). normal map은 파생 TBN.
- alphaMode BLEND는 정렬 없음(그리기 순서), 비-OPAQUE PBR mesh는 그림자 깊이 패스에서 제외. `doubleSided`는 엔진이 항상 `cull_mode: None`이라 받아들이기만 함.
- PBR alpha(MASK/BLEND) 프레임은 `PBR_ALPHA_WAIVER`로 center+corner 자체검사 완화(정확한 픽셀은 `smoke_gltf7.sh`가 검증).
- Khronos 10종은 각 1프레임·모든 노드 자동 프레이밍 프로브로 검증(전체 애니메이션·다중 프레임 외부 파일 미검증). 해당 GLB는 저장소에 커밋하지 않음.
- JPEG는 RGB24·L8만 지원(CMYK 등은 명시적 에러), TEXCOORD_1+·WebP/KTX2·extensions·sparse·skins·morph/weights는 미지원.
- Apple M1/Metal(wgpu 31)만 실측. 128MiB 예산은 M1 16GB 기준(M1 8GB 등 저메모리 기기 미검증).
