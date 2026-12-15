# Stage 9 검수 — opt-in GGX PBR·4광원·절차적 IBL·BLEND 정렬·MASK 그림자

- 기준일: 2026-12-15
- 대상: `feat/stage9` (base `main` `b0d08da`)의 Stage 9 delta만. `docs/design/stage9-plan.md`가 설계 정본.
- 검수자: reviewer `opencode-go/hy4-flash` 2패스(읽기 전용 정적 대조), 게이트는 메인이 직접 실행하고 로그를 제공.

## 구현 요약

| 항목 | 파일 | 내용 |
|---|---|---|
| S9-A1 설정 표면 | `stage3/src/engine.rs` | `PbrCfg`(기본 OFF) + host op `__hw.pbr` / prelude `hw.kit.pbr({brdf,ibl,lights,sortBlend,maskShadow})`. sticky 갱신, 전부 검증 후 커밋, 명시 에러(추가광 >3, zero dir, 범위 밖, 타입 오류). 최초 성공 시 `PBR9_UNIFORM bytes=480 slot_align=512 ualign=256` 1회, 변경당 `PBR9 mode=... lights_total=... ibl=... sort_blend=... mask_shadow=...` 1회 |
| S9-A2 uniform | `stage3/src/engine.rs` | `UNIFORM_BYTES` 336→480, 기존 offset 0..336 불변. tail 9 vec4: `pbr3`, `ibl_sky`, `ibl_ground`, 추가광 3슬롯(dir+col) = 144B. legacy/비-PBR은 tail 0, GGX ON PBR mesh만 값 기록 |
| S9-A3 WGSL GGX | `stage3/src/engine.rs` | `hw_pbr_shade` 본문 무수정. `hw_pbr_shade_ggx` + `hw_pbr_ggx_one` 추가: Cook-Torrance GGX(α=r², r=clamp(rough,0.04,1)), Smith-Schlick-GGX(k=(r+1)²/8), Schlick Fresnel, 확산=(1-F)(1-metal)base/π, 주광+추가광 3개 언롤 합산, 절차적 hemisphere IBL + Karis EnvBRDF(c0/c1/-9.28), ambient 분리·occ는 ambient/IBL에만. `fs3p/fs3p_shadow`는 `u.pbr3.x>0.5`면 GGX, 아니면 legacy **한 경로만** 호출 |
| S9-A4 정렬·그림자 | `stage3/src/engine.rs` | `sortBlend=true`일 때 PBR BLEND를 view-depth 내림차순(center_world 먼 것 먼저) + draw index 오름차순 tie-break(`f32::total_cmp`), pure `blend_sort_order` + 단위테스트 4개. `maskShadow=true`일 때만 MASK mesh가 `pipeline_shadow_pbr_mask`(layout [bgl3,bgl_pbr], `vs3p`+`fs_shadow_mask` alpha cutoff discard, no color targets)로 깊이 기록; BLEND 항상 제외, OPAQUE/legacy 기존 경로. shadow uniform에 pbr0.w(base alpha cutoff)·pbr2.x/y 기록. PCF 3×3·1024²·bias 불변 |
| S9-A5 픽스처·스모크 | `stage3/tools/make_gltf_fixtures.py`, `stage3/assets/gltf_pbr9_{roughness,blend2,mask_shadow}.glb`, `stage3/scenes/pbr9_scene.js`, `stage3/smoke_pbr9.sh`, `stage3/assets/README.md` | authored 픽스처 3종(md5 `ac014b63…`, `c2b7940e…`, `a7169765…`; 기존 17종 바이트 불변), 19프레임 씬, Python 독립 GGX 참조 픽셀·BLEND 순서/BLEND shadow 제외·MASK cutout 그림자·로그·음성 6종·perf 3회 중앙값 검증 |
| 기존 버그 수정 | `stage3/src/engine.rs` | `geometry_op`가 mesh를 `next_id`(canvas 카운터)로 넣던 것을 `next_mesh`로 수정 — glTF mesh와 kit geometry 병용 시 mesh id 충돌(Stage 9 pbr9 씬의 wall geometry에서 드러남). reviewer 2차 패스에서 카운터 사용 근거 확인 |
| 문서 | `README.md`, `stage3/README.md`, `stage3/assets/README.md`, `docs/design/webgpu-daemon-design.md` | Stage 9 행·빠른 시작·kit 표면·한계·실측 수치·픽스처 md5·§5 포인터 갱신. `AGENTS.md`는 오케스트레이션 정지 조건(지시·설정 파일)으로 수정하지 않음 |

## 구현 중 수정

- worker가 `fs3p/fs3p_shadow`에서 GGX 모드에도 legacy `hw_pbr_shade`를 먼저 호출하던 이중 계산을 if/else로 고쳐 한 경로만 실행하게 했다(출력 md5 불변, perf ratio 1.870).
- `README/stage3 README`의 perf 개별 배열이 오래된 실행값이어서 1차 검수 지적 후 최종 게이트 로그값(`ggx=[42.0,43.0,43.0]`, `off=[24.0,23.0,23.0]`)으로 정정.

## 최종 게이트 (2026-12-15, 메인 실측, 로그 `stage3/run/stage9_gate/*.log` ignored)

| 명령 | 결과 |
|---|---|
| `cargo test --release` | **29 passed, 0 failed** (기존 25 + blend_sort 단위테스트 4) |
| `bash smoke_pbr9.sh` | **`PBR9 SMOKE OK`**: 19프레임·320×240, 2회 렌더 19/19 PNG md5 일치, MP4 6,791B, legacy/GGX/ext2 픽셀 최악 채널 diff **0/255**, roughness spec peak 255>55>5>1 단조, IBL sky/ground diff **163/255**·intensity0 diff 0, sortBlend true 두 순서 md5 동일(`e73c983c…`)·false 두 순서 상이, BLEND shadow on/off 커버 픽셀 차 0, maskShadow cutout shadow diff **112/255**, `PBR9_UNIFORM` 1줄(480/512/256), `PBR9 mode` 9줄, 음성 6종 지정 에러·데몬 생존, perf 8프레임 3회 중앙값 GGX 43.0 vs OFF 23.0 **ratio 1.870 ≤ 2.0** |
| `bash regress.sh` | **`BASELINE OK (4)`** (기존 4씬 PNG md5 불변) |
| `bash smoke_gltf7.sh` / `smoke_gltf8.sh` | `GLTF7 SMOKE OK`(8프레임 md5 불변) / `GLTF8 SMOKE OK`(9프레임 md5 불변) |
| `smoke.sh` · `smoke_postfx.sh` · `smoke_texlight.sh` · `smoke_multitex.sh` · `smoke_scenefinish.sh` · `smoke_gltf.sh` · `smoke_gltfext.sh` · `smoke_gltfhard.sh` · `smoke_mcp.sh` | 전부 OK(`KIT`/`POSTFX`/`TEXLIGHT`/`MULTITEX`/`SCENEFINISH`/`GLTF`/`GLTFEXT`/`GLTFHARD`, `MCP SMOKE OK pass=10 fail=0 frames=48` MP4 md5 `aad847…`·78,573B 불변) |
| `bash tear/run.sh --node` | `TEAR CONTRACT OK (7)` |
| `python3 tools/gltf_coverage_probe.py --no-build` | `summary.render_ok=10`, `failed=[]` (main에서 복사한 로컬 캐시 10종, opt-in OFF 회귀) |
| `git diff --check` | clean |

## 검수 이력

1. **1차(reviewer hy4-flash, 정적 대조 + 게이트 로그)**: `검증됨`, 지적 1건(낮음) — `stage3/README.md:502` perf 배열이 게이트 로그와 다름(중앙값·ratio는 일치). → 최종 로그값으로 수정.
   - 잔여 의심: `geometry_op` `next_id`→`next_mesh` 변경 의도 미확인.
2. **2차(reviewer hy4-flash, 수정 delta 한정)**: `검증됨`, 지적 0건. README:502가 게이트 로그:111과 정확히 일치. `geometry_op`는 `next_mesh`, canvas는 `next_id`를 쓰는 것이 맞으며 이전 코드가 canvas id와 mesh 키 충돌 가능성이었다고 확인. reviewer는 게이트를 직접 실행하지 못하고 메인 로그 정적 대조로 판정.

## 미검증·한계

- IBL은 절차적 hemisphere(sky/ground)+Karis EnvBRDF 근사만 지원: 텍스처/큐브맵/equirect/HDR 환경맵·BRDF LUT·사전필터·skybox 없음.
- 방향광은 `hw.kit.light` 주광 1개 + `hw.kit.pbr.lights` 최대 3개(합계 4)지만 그림자 맵은 주광 1개만(추가광 그림자·CSM 없음).
- `maskShadow`는 MASK(alpha cutoff)만 opt-in 캐스팅, BLEND는 여전히 그림자 미기여. PCF 3×3·1024²·bias 유지.
- PBR BLEND 정렬은 메쉬 bounds 중심 기준(교차/분할 삼각형 내부 정렬 없음); `sortBlend`/`maskShadow`/`brdf:ggx` 모두 기본 OFF로 기존 Stage 7 근사 PBR·동작 불변.
- GGX roughness는 0.04로 clamp; 성능은 320×240 8프레임 3회 중앙값 로컬 M1 16GB 측정만(대형 장면·다른 GPU·8GB 미검증).
- Khronos 10종은 opt-in OFF 회귀만 재확인(외부 표본의 GGX/IBL 품질은 미검증). planner/worker 셸 제한으로 일부 검증은 메인 실측·로그로 대체.
- `AGENTS.md` 현재 상태 문구는 정지 조건으로 수정하지 않음. 커밋·푸시는 사용자.
