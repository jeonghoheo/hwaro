# Stage 8 검수 기록 — glTF skins + morph targets/weights (Khronos 10/10) (2026-12-15)

이전: `docs/review/stage7.md`(`main` `692a812`). 설계: `docs/design/stage8-plan.md`. 후보 3안: `docs/design/stage8-options.md`.
판정: **합격** — 1차 검수 수정필요 3(중간 1·낮음 2) → 전건 수정 → 재검수 통과, 신규 지적 0.

작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/stage8`, 브랜치 `feat/stage8`(기준 `692a812`, `main`). 커밋·푸시·`main` 머지는 2026-12-15 사용자 지시로 진행.

## 단위와 증거

| 단위 | 산출물 | 실측 증거 |
|---|---|---|
| S8-A skins 파서 | `stage3/src/glb.rs` | `skins`(joints/IBM MAT4/skeleton), `node.skin`, `JOINTS_0` u8/u16 + `WEIGHTS_0` f32/normalized u8/u16, 최대 4영향·가중치 정규화·joint 범위/중복/음수/합/유한성 검증, 조인트 scene 0 도달, skin당 조인트 128 상한, `JOINTS_1`/`WEIGHTS_1` 명시적 에러. flat-normal 확장 시 JOINTS/WEIGHTS/델타를 원본 인덱스로 복제 |
| S8-B morph 파서·평가 | `stage3/src/glb.rs` | POSITION/NORMAL VEC3 델타, TANGENT 허용·무시, primitive target 수 일치·상한 32, node>mesh>0 기본 weights, animation `weights` SCALAR LINEAR/STEP/CUBICSPLINE(`[in,value,out]×T`, Hermite), morph 없는 weights 채널 거부(기존 `neg_anim_weights` 유지) |
| S8-C 자세 계산 | `stage3/src/glb.rs` | `jointMatrix_i=world(joint_i)*IBM_i`(열우선·열벡터), 스킨드 노드 자체 변환 무시·월드 공간 결과(Inst pos=0/rot=0/scale=1), 로컬 모프→스킨 순서, 노멀 역전치 3×3(불가 시 상단 3×3)+정규화, flat-normal은 변형 위치로 면 노멀 재계산, 정적 rest-pose skin·기본 morph weights 로드 적용, 같은 deform prim 다중 인스턴스 명시적 에러 |
| S8-D 엔진 CPU deform | `stage3/src/engine.rs` | `apply_gltf_deform`: 1차 전체 검증·페이로드 구성 → 2차 `vbuf`(COPY_DST write_buffer)와 `mesh.tris`만 커밋(오류 시 부분 변형 없음). `load_glb_op` 초기 적용·`gltf_pose_op` pose마다 적용. `GLTF_SKIN path=... skins=S joints=J skinned_prims=P max_influences=4` / `GLTF_MORPH path=... morph_prims=P targets=T weight_channels=C` 로그(기능 있을 때만 1회). 신규 WGSL/파이프라인/의존성 0, deform 없는 기존 경로 불변 |
| S8-E 픽스처·스모크 | `stage3/tools/make_gltf_fixtures.py`, `stage3/assets/gltf_{skin,skin_flat,morph,morph_cubic,morph_skin}.glb`, `stage3/scenes/gltf8_scene.js`, `stage3/smoke_gltf8.sh` | 긍정 5종(md5 `assets/README.md`), 음성 10종. 9프레임(스킨 rest/90°Z, flat-normal+u8 weights 동치, morph t=0/t=1, CUBICSPLINE 중간 0.625, 정적 모프→스킨 결합, t=8 directional light lambert 기대 `(35,139,70)`). 2회 9/9 PNG md5 일치·2회 MP4 생성, `GLTF_SKIN`/`GLTF_MORPH` 각 3줄, 음성 10종 지정 에러·데몬 생존 |
| Khronos 재측정 | `stage3/tools/gltf_coverage_probe.py`, `docs/research/gltf-coverage.md` | 10종 **10/10**(`render_ok=10`, `failed=[]`). Fox: `status=done`/`result_status=done`, PNG 1,588B·MP4 1,829B, `skins=1 joints=24 skinned_prims=1`. AnimatedMorphCube: PNG 410B·MP4 1,671B, `morph_prims=1 targets=2 weight_channels=1`. 자동 프레이밍에 node TRS max scale 반영(AnimatedMorphCube node scale 100 → `hw.kit.draw` 0..1000 한도 준수, 표본·URL·md5 불변) |
| 문서 | `README.md`, `stage3/README.md`, `stage3/assets/README.md`, `AGENTS.md`, `docs/design/stage8-{plan,options}.md`, `docs/research/gltf-coverage.md` | 실제 구현·한계·수치·픽스처 md5·로그 형식·검수 링크 정합. `docs/review/stage8.md` 이 문서 |

코드 변경: `stage3/src/glb.rs`(+~1460), `stage3/src/engine.rs`(+~120), `stage3/tools/make_gltf_fixtures.py`(+~550), `stage3/tools/gltf_coverage_probe.py`(+16/-1). 새 Rust 의존성 0, 신규 GLB 5종은 생성기로 결정적 재생성.

## 최종 게이트 (2026-12-15, 메인 실측, 로그 `stage3/run/stage8_gate/*.log` ignored)

| 명령 | 결과 |
|---|---|
| `cargo test --release` | **25 passed, 0 failed** (기존 20 + Stage 8 5) |
| `bash smoke_gltf8.sh` | **`GLTF8 SMOKE OK`** (9프레임, 2회 9/9 PNG md5 일치, mp4 2,581B, 픽셀/동치/로그/노멀 lambert 0 problems, 음성 10/10·데몬 생존) |
| `bash smoke_gltf7.sh` | `GLTF7 SMOKE OK` (8프레임, 기존 md5 동일) |
| `bash smoke_gltfext.sh` | `GLTFEXT SMOKE OK` (17프레임, 음성 9/9) |
| `bash smoke_gltfhard.sh` | `GLTFHARD SMOKE OK` (5프레임) |
| `bash smoke_gltf.sh` | `GLTF SMOKE OK` (48프레임) |
| `bash smoke.sh` / `smoke_postfx.sh` / `smoke_texlight.sh` / `smoke_multitex.sh` / `smoke_scenefinish.sh` | 전부 OK(`KIT`/`POSTFX`/`TEXLIGHT`/`MULTITEX`/`SCENEFINISH`) |
| `bash regress.sh` | **`BASELINE OK (4)`** (기존 4씬 PNG md5 불변) |
| `bash tear/run.sh --node` | `TEAR CONTRACT OK (7)` |
| `bash smoke_mcp.sh` | `MCP SMOKE OK pass=10 fail=0 frames=48` (MP4 md5 `aad847a858c42ead5cfe277df2d9ea18`, 78,573B 불변) |
| `python3 tools/gltf_coverage_probe.py --no-build` | **10/10** (`render_ok=10`, `failed=[]`) |
| `git diff --check` | clean |

스모크 실측 핵심 md5(두 렌더 일치): t0/t2 `607e886e45e88ebde9eb44766f075946`(skin rest == flat-normal rest), t1/t3 `6fa89fdd200ddb8673cbed9cdc1a4654`(skin 90° 회전 == flat-normal 회전), t4 `a7ece30f45539aecd6bb8085dd5fd2b3`, t5 `84d425f01f4a856e035cc40a323d551c`, t6 `1b514e5989377b3419170b988fb094df`, t7 `99cd20607c5704785376488641f2c9dd`, t8 `05154114be786fefc7db1f136789d278`.

## 검수 이력

1차(reviewer, hy4-flash, 정적 대조 + 메인 실측 로그 인용): 수정필요 3.

| # | 심각도 | 지적 | 수정 |
|---|---|---|---|
| 1 | 중간 | `gltf8_scene.js`가 intensity 0/ambient 1이라 스킨 normal 역전치·flat-normal 재계산·morph NORMAL 델타가 렌더 검증되지 않음 | `glb.rs` 단위테스트 추가(90°X 회전 역전치, 비균일 스케일, morph NORMAL, flat 재계산, scale=2), scene/smoke 9프레임·프레임별 light 명시, t=8 directional light lambert 기대 `(35,139,70)`(k=0.6830) 검증, `gltf_morph.glb` NORMAL 델타 갱신·md5/문서 동기화 |
| 2 | 낮음 | `build_prim`이 morph NORMAL 델타만 node scale로 나눠 scale≠1 정적 morph 노멀 방향 오류 | morph NORMAL 존재 시 원본 NORMAL과 델타에 동일 inverse-scale 적용 후 최종 정규화, scale=2 단위테스트 및 픽스처/문서 갱신 |
| 3 | 낮음 | `apply_gltf_deform`이 루프 중 바로 커밋해 뒤쪽 오류 시 부분 상태 가능 | 1차 전체 검증·페이로드 구성 → 2차 커밋의 2패스로 변경 |

2차(reviewer, hy4-flash, 수정 delta 한정): **통과**, 지적 0. 확인: 지적 3건 모두 수정, t=8 기대 픽셀이 비순환(픽스처 NORMAL 델타 실파싱·lambert 공식 대조), 기존 t0..7 md5·픽셀 불변, 문서 9프레임·10/10·25/25·픽스처 md5 5/5 일치. 남은 의심: 검수자는 게이트를 직접 실행하지 못해 메인 실측 로그·정적 대조로 판정(메인은 전체 게이트를 직접 재실행함).

## 미검증·한계

- CPU deform는 Fox(1728정점·24조인트)·AnimatedMorphCube(24정점·2타깃) 및 소형 픽스처에서만 실측. 대규모 스킨/모프 메시 성능·메모리 상한은 미검증(프레임마다 CPU 변형+vbufer write).
- Khronos 10종은 각 1프레임·모든 노드 자동 프레이밍 프로브로 검증(스킨/모프 전체 애니메이션 다중 프레임 외부 파일 미검증). 해당 GLB는 저장소에 커밋하지 않음(ignored `stage3/run/gltf_probe/samples/`).
- `JOINTS_1`/`WEIGHTS_1`(정점당 5개 이상 영향) 미지원·명시적 에러. morph TANGENT 델타는 파싱만 하고 셰이딩에 반영하지 않음. 같은 deform primitive를 서로 다른 자세로 여러 노드 인스턴스에 그리는 경우 명시적 에러. static 파일은 시간 무시(기존 계약). 정적 스킨은 rest pose 1회만 지원(정적 파일에 애니메이션 없음).
- 부모 노드의 비균일 스케일/미러 스케일 등 기존 변환 제약은 유지. IBM 역행렬 불가(특이 행렬) 시 노멀은 상단 3×3 fallback.
- 다른 외부 glTF 파일 미검증. WebP/KTX2·JPEG CMYK·extensions·sparse·TEXCOORD_1+·비-TRIANGLES는 여전히 미지원.
- PBR 근사·BLEND 정렬 없음·비-OPAQUE 그림자 제외 등 Stage 7 한계 유지. alpha 정렬·정식 PBR/IBL/다광원은 후보 B, 성능·포맷·MCP 확장은 후보 C로 `docs/design/stage8-options.md`에 보존.
- Apple M1/Metal(wgpu 31)만 실측. 커밋·푸시는 2026-12-15 사용자 지시로 진행.