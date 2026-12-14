# Stage 5 계획 — 장면 완성도: 스페큘러·HDR 마감·그림자 (2026-12-14)

상위 정본: `webgpu-daemon-design.md` §5. 이 문서는 **Stage 5의 범위·합격 기준·비목표**만 정한다.
출발 상태: Stage 4 완료(`b9741d6`, 2026-12-14) — `BASELINE OK (4)` · `MULTITEX SMOKE OK` · `TEAR CONTRACT OK (7)`.
작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage5`, 브랜치 `feat/stage5-scenefinish`.

## 0. 결론

Stage 5 = 세 단위. **공통 원칙은 다시 옵트인(opt-in)** 이다 — 새 기능은 명시적으로 켤 때만 픽셀을 바꾼다.
그래야 S4-A 회귀 게이트(`regress.sh`, 4씬 PNG md5)가 세 단위 모두의 **무효과**를 계속 증명한다.
새 의존성·새 자산·새 호스트 op는 없다. 기존 kit 표면 3곳에 옵트인 필드만 더한다.

| 단위 | 내용 | 합격 기준 | 실패 시 |
|---|---|---|---|
| **S5-A** | 스페큘러 하이라이트: Blinn-Phong, `material({specular, shininess})` 옵트인 | `SCENEFINISH SMOKE OK` + **`BASELINE OK (4)` 유지** | 기능을 빼고 옵트인 경계를 다시 긋는다 |
| **S5-B** | HDR 마감: `postFX({exposure, tonemap, bloom, bloomThreshold})` 옵트인 — Rgba16Float 씬 타깃, Reinhard/ACES, 2패스 블룸 | `SCENEFINISH SMOKE OK` + **`BASELINE OK (4)` 유지** | 실패한 하위 기능만 빼고 나머지로 합격 기준 재확정 |
| **S5-C** | 방향광 그림자: `light({shadow})` 옵트인 — 프레임 AABB 오소그래픽 섀도 맵(1024² Depth32Float) + PCF 3×3 | `SCENEFINISH SMOKE OK` + **`BASELINE OK (4)` 유지** | 실패 원인을 남기고 기능 제거(Stage 6 후보) |

검증 표면: 기존 스모크 5종(`KIT/GLTF/POSTFX/TEXLIGHT/MULTITEX`) + 새 `smoke_scenefinish.sh`(`SCENEFINISH SMOKE OK`) + `regress.sh` + tear 계약 7종. **writer는 항상 1개**(같은 `engine.rs`를 순서대로 고친다).

## 1. S5-A — 스페큘러 하이라이트

API: `hw.kit.material({ mesh, color, emissive, texture, detail, specular, shininess })`
- `specular`: 기본 **0**, 범위 0..=4. 0이거나 생략하면 기존 셰이더 경로 **정확히 그대로**(spec 분기를 타지 않음).
- `shininess`: 기본 32, 범위 1..=256.
- 범위 밖 유한값·잘못된 타입은 JS 에러(`hw: kit.material specular ...`). 기존 `emissive` 검증 방식과 동일.
- `hw.kit.draw({color})` 오버라이드는 기존처럼 base colour·emissive만 덮고 `specular/shininess`는 재질 값을 유지한다.

수식(기존 Lambert에 가산):
- `N` = 월드 법선(기존과 동일), `L` = normalize(light.dir), `V` = normalize(eye − P_world), `H` = normalize(L + V).
- `spec_term = light.rgb * ((1 − ambient) * specular * pow(max(dot(N,H),0), shininess) * intensity * vis)`
  (`vis` = 1.0, S5-C 그림자가 켜졌을 때만 가려짐 계수).
- `rgb = base * light.rgb * k + base * emissive + spec_term` — `spec_term`은 `specular > 0`일 때만 더한다.
- 기존 식 순서 보존: `k = ambient + (1 − ambient) * d * intensity` 구조를 유지하고 `vis`는 꼬리에 곱한다(1.0 곱은 IEEE exact). 기존 미사용 시 산술 순서가 바뀌면 안 된다.

구현 제약:
- 유니폼 `U`에 `eye: vec4<f32>`(xyz=카메라 눈), `spec: vec4<f32>`(`[specular, shininess, 0, 0]`) 추가. 기본 `spec=0`.
- 텍스처·detail 파이프라인 포함 3개 fragment entry 모두 같은 spec 항을 갖는다. **파이프라인 변형 수는 3 그대로**(유니폼 분기).
- `expected_center` CPU 미러에 비텍스처 draw의 spec을 반영한다(카메라 eye·재질 specular/shininess 사용). 텍스처 draw는 기존 규칙대로 coverage-only.

스모크(S5-A 절):
1. 기본 생략 프레임과 `specular: 0` 명시 프레임 **PNG md5 동일**.
2. `specular > 0` 켠 프레임: 하이라이트 픽셀 최대 휘도가 기본 프레임보다 유의하게 상승.
3. 하이라이트에서 먼 어두운 면 픽셀은 기본 프레임과 거의 불변(diff 미소) — 전역 밝기 상승이 아님.
4. 광원 방향을 바꾼 프레임: 하이라이트 피크 위치가 이동(이전 피크 휘도 하락 또는 피크 좌표 이동).
5. 잘못된 옵션(`specular: -1` 또는 `shininess: 0`)은 잡 실패로 거부.

## 2. S5-B — HDR 포스트FX v2: 노출·톤매핑·블룸

API: `hw.kit.postFX(canvas, { vignette, brightness, contrast, saturation, exposure, tonemap, bloom, bloomThreshold })`
- `exposure`: 기본 1, 범위 0..=16.
- `tonemap`: 기본 `"none"`, 허용 `"none" | "reinhard" | "aces"`. 알 수 없는 문자열·비문자열은 에러.
- `bloom`: 기본 0, 범위 0..=4. `bloomThreshold`: 기본 1.0, 범위 0..=16.
- 범위 밖 값은 에러(기존 postFX 검증과 동일한 형태).
- **레거시 게이트**: `exposure==1 && tonemap=="none" && bloom==0`이면 기존 8비트 경로 그대로(기존 `fspost`, `Rgba8Unorm` 씬 타깃, FX_IDENTITY 단일패스 포함). 기존 `postfx_scene.js`는 이 경로라 baseline 불변.

HDR 경로(위 세 값 중 하나라도 비기본):
- 씬 패스를 `Rgba16Float` 오프스크린(w×h)에 렌더 — 2D/3D(plain/tex/detail) 파이프라인의 **Rgba16Float 타깃 사본**을 쓴다. 기존 Rgba8Unorm 파이프라인은 손대지 않는다. 셰이더 출력은 그대로(>1 값이 보존된다).
- 최종 합성 패스 → `cv.view`(Rgba8Unorm), 순서 고정:
  1. `c = scene.rgb` (linear HDR)
  2. `bloom > 0`이면 `c += bloom * blurredBright`: `bright(x) = max(x − bloomThreshold, 0)` 채널별. 블룸 버퍼는 반해상도(`max(1,w/2) × max(1,h/2)`, Rgba16Float) 1장. 패스1 = bright(scene)의 가로 분리형 홀수탭(≥5탭) 가우시안 → 블룸 버퍼, 패스2(최종 합성 안) = 그 버퍼의 세로 같은 탭 가우시안. 고정 가중치·clamp-to-edge 샘플러·반해상도 텍셀 오프셋, 결정론적.
  3. `c = c * exposure`
  4. 톤매핑: none=그대로 / reinhard=`c/(1+c)` 채널별(입력 max(c,0)) / aces= Narkowicz fit `clamp((x*(2.51x+0.03))/(x*(2.43x+0.59)+0.14), 0, 1)`, `x = max(c,0)`.
  5. 기존 등급 순서 그대로: brightness → contrast `(c−0.5)*contrast+0.5` → saturation(luma 0.2126/0.7152/0.0722 mix) → vignette `c*(1−vignette*d²)` → `clamp(0,1)`, alpha는 원 씬 alpha.
- 셀프체크: HDR 모드에서 `bloom==0`이면 CPU 미러(`apply_hdr_fx`)로 center/corner를 기존처럼 검사(tol 8/255 등 기존 fx 기준). **`bloom>0` 프레임은 이웃 샘플 때문에 해석적 검사가 불가능하므로 waiver**(`ok=true` 반환) — 대신 호스트 로그에 `POSTFX_HDR ... bloom=...`를 남기고, 픽셀 정확성은 스모크가 독립 검증한다. 문서에 명시.
- 예산·수명: HDR 타깃 `w*h*8` + 블룸 버퍼 `ceil(w/2)*ceil(h/2)*8`은 캔버스당 최초 1회 지연 할당, `tex_bytes`에 **계상**(TEXTURE_CAP 초과 시 `texture_budget_exceeded` 에러), 프레임마다 재할당·이중 계상 금지.
- 호스트 로그: HDR 모드 활성화 시 설정 변경/최초 1회 `POSTFX_HDR format=Rgba16Float tonemap=... exposure=... bloom=... threshold=...`를 op_log에 남긴다(스모크가 경로 진입을 확인).

스모크(S5-B 절):
1. **노출**: 중간 회색 평면, exposure 1 vs 2 — 디코드 픽셀이 선형 ×2 기대와 일치(±tol), 또는 공식 기반 기대값 계산 출력.
2. **Reinhard**: HDR 밝은 면(base colour > 1, 예: [4,4,4], k=1) — `4/5=0.8` → 204 부근, 톤매핑 없음(255)과 구분. 공식 계산값을 출력하고 assert.
3. **ACES**: 같은 HDR 입력 — ACES(4)≈0.973 → 248 부근, Reinhard와 구분(둘 다 공식에서 계산한 기대값과 ±tol).
4. **블룸**: 어두운 배경 위 밝은 발광체 — `bloom>0`이 `bloom==0`(또는 HDR 없음) 대비 **물체 주변 어두운 픽셀 휘도 상승**, 프레임 모서리(먼 곳)는 clear에 가깝게 유지(국소 발광이지 전역 상승 아님).
5. **레거시 무효과**: 새 필드를 생략/기본값으로 호출한 프레임이 이전 경로와 md5 동일(기존 postfx baseline 포함), `postFX(cv, {})`와 postFX 미호출 프레임 md5 동일.
6. 잘못된 옵션(`tonemap: "foo"`, `bloom: 5`)은 잡 실패.

## 3. S5-C — 방향광 그림자

API: `hw.kit.light({ dir, color, intensity, ambient, shadow })`
- `shadow`: 생략/`false` → 꺼짐(기본, 기존 경로 정확히 그대로). `true` → 기본값으로 켜짐. 객체 `{ strength?, bias? }` → 켜짐.
  - `strength`: 기본 1.0, 범위 0..=1. 직사광(확산+스페큘러)을 얼마나 가리는지.
  - `bias`: 기본 0.002, 범위 0..=0.05 (라이트 클립 깊이 단위, ref = depth − bias).
  - 범위 밖·잘못된 타입은 JS 에러.
- 상태 왕복: `const L = hw.kit.light({shadow:true}); ... hw.kit.light(L);` — 기존 필드처럼 `shadow`도 생략 시 이전 값 유지, 반환 상태 객체에 shadow 설정 포함.

리소스:
- 섀도 맵 1024×1024 `Depth32Float`(`RENDER_ATTACHMENT | TEXTURE_BINDING`), comparison sampler(`LessEqual`, Linear, clamp-to-edge). 세션/잡당 지연 1회 할당, `tex_bytes`에 4,194,304 바이트 **1회 계상**(cap 검사, 이중 계상 금지).
- 라이트 프러스텀(매 프레임, 그림자 켜진 캔버스): 현재 프레임의 모든 kit draw의 월드 AABB → 중심 `c`, 반지름 `r`(AABB 모서리 최대 거리) → 패딩 `R = max(0.5, r*1.05 + 0.01)`. `L = normalize(light.dir)`(빛 쪽 방향). eye = `c + L*(R+1)`, lookAt `c`, up=`(0,1,0)` (|L.y|>0.95면 `(0,0,1)`). 오소그래픽 x/y ∈ [−R, R], near 0.01, far `2R+2`, WebGPU depth 0..1. `lightVP = ortho * view`.
- 그림자 패스: 깊이 전용 파이프라인 1개(정점 pos만, mesh vbuf slot0, per-draw `lightVP * model` 유니폼, fragment 없음, depth compare LessEqual, write on, cull none). 메인 컬러 패스 전에 같은 encoder에서 캔버스의 모든 draw 지오메트리를 렌더, clear 1.0.
- 메인 패스 그림자 변형: plain/tex/detail 각각의 그림자 entry(`vs/fs` 쌍) + 파이프라인. 타깃 포맷 두 종류(Rgba8Unorm, S5-B의 Rgba16Float) → 그림자 파이프라인 3×2=6개 추가. **그림자 꺼진 기존 파이프라인·entry는 손대지 않는다.** 그림자 bind group = comparison sampler + `texture_depth_2d`. 유니폼 `U`에 `lightVP: mat4x4<f32>` + `shadow: vec4<f32>`(`[enabled, strength, bias, 0]`) 추가 → 총 288바이트.
- 프래그먼트: 월드 좌표 `P`. `clip = lightVP * vec4(P,1)`. `uv = (clip.x*0.5+0.5, 0.5 − clip.y*0.5)`, `depth = clip.z`. uv/depth가 [0,1] 밖이면 lit(1.0). 안이면 ref=`depth − bias`로 3×3 PCF(오프셋 ±1/1024, `textureSampleCompareLevel` 평균) → `vis = 1 − strength*(1 − pcf)`. 확산 `k = ambient + (1−ambient)*d*intensity*vis`(기존 곱 순서 유지 + 꼬리 `* vis`), spec 항에도 `vis` 곱. ambient·emissive는 불변.
- 셀프체크: 그림자 켜진 프레임은 해석적 center 정확 비교 대신 **coverage**(면 히트=비배경, 미스=배경)로 완화, corner는 기존 exact(블룸 없을 때). 문서에 명시. 스모크가 독립 픽셀 검증.
- 호스트 로그: 그림자가 실제로 그려지는 프레임(켜짐 + kit draw 존재)의 최초 활성화/설정 변경마다 `SHADOW map=1024x1024 format=Depth32Float bytes=4194304 strength=... bias=...` 1줄 op_log(프레임마다 아님 — 구현·스모크와 일치).

스모크(S5-C 절):
- 장면: 바닥 평면 + 그 위에 뜬 상자, 비스듬한 방향광(예: dir [-0.4, 0.8, 0.45] 정규화).
1. 그림자 off vs on: 바닥의 그림자 안 픽셀이 `base*(ambient)`(strength=1) 기대와 ±tol 일치, lit 바닥 영역은 off 프레임과 평균 diff 미소(자기그림자/acne 없음).
2. `strength: 0.5`: 그림자 픽셀이 `base*(ambient + (1−ambient)*d*0.5)` 기대와 일치(off·full과 구분).
3. 광원 방향 변경: 그림자 마스크가 이동 — config1에서 어둡던 픽셀이 config2에서 밝아지거나(또는 반대) 마스크 중심 이동.
4. `shadow:false` 명시 == 생략 off 프레임 md5 동일; 상태 왕복 `hw.kit.light(L)` 후에도 그림자 유지; 잘못된 값(`strength: 1.5`, `bias: -0.1`) 거부.
- 그림자 켜진 장면의 호스트 로그 `SHADOW ...` 존재 확인.

## 4. 통합 스모크·비목표·리스크

- 장면·스크립트: `stage3/scenes/scenefinish_scene.js` + `stage3/smoke_scenefinish.sh`, 판정 문자열 `SCENEFINISH SMOKE OK`. 기존 `smoke_multitex.sh`처럼 자기 root/소켓(`run/scenefinish`, `run/scenefinish.sock`)과 산출물 경로(`artifacts/scenefinish/`)만 쓰고 다른 artifacts를 지우지 않는다. 프레임은 단위별로 **뒤에 append**(기존 인덱스 의미 불변).
- 스모크는 호스트 로그(TEXTURE/POSTFX_HDR/SHADOW) + 디코드 픽셀 측정 + **2회 렌더 전체 PNG md5 동일** + ffprobe 프레임 수 + `BASELINE OK (4)`를 확인한다.
- 비목표: glTF 머티리얼·임베드 텍스처·스킨·애니메이션(Stage 6 후보), 다중 광원/다중 그림자, CSM, IBL·SSAO·DOF·모션블러, 새 의존성, 성능 최적화, 기존 4씬·`baseline/manifest.json` 값 변경.
- 리스크:
  1. `Rgba16Float` render attachment + filterable sampling이 wgpu 31/Metal에서 되는지 — S5-B 첫 빌드에서 확인. 불가면 `Rg11b10Ufloat` 검토, 둘 다 불가면 기능 축소 보고.
  2. comparison sampler + `texture_depth_2d` 레이아웃 — S5-C 첫 빌드에서 확인.
  3. 파이프라인 변형 증가(기존 3D 3 + HDR 사본 3 + 그림자 3×2 + 2D 사본) — 기존 파이프라인·entry는 추가만 하고 수정하지 않는다. 무효과는 baseline이 증명.
  4. 셀프체크 완화(블룸 waiver, 그림자 coverage) — 숨기지 말고 문서·호스트 로그에 남긴다.
  5. 예산 계상 누락(HDR/블룸/섀도) — `tex_bytes` 1회 계상·이중 계상 금지.
  6. 320×240/120 프레임 wall time ±10% 회귀 금지(Stage 4 제약 승계, 스모크 로그로 sanity 확인).

## 5. 순서와 검증

1. S5-A(worker) → `smoke_scenefinish.sh` S5-A 검사 통과 + `BASELINE OK (4)`.
2. S5-B(worker) → S5-B 프레임 append + 검사 통과 + `BASELINE OK (4)` + S5-A 검사 유지.
3. S5-C(worker) → S5-C 프레임 append + 검사 통과 + `BASELINE OK (4)` + 기존 검사 유지.
4. reviewer 1패스(delta만, 최대 7건) → 국소 수정 1회 → 재검수 1회.
5. 메인 최종 게이트: 기존 스모크 5종 + `smoke_scenefinish.sh` + `regress.sh` + `tear/run.sh`(`RUNS=3` 이상 확인) → `docs/review/stage5.md`·README·AGENTS·SKILL·NOW 갱신.

## 6. Stage 6 후보(미확정)

glTF 확장(머티리얼·임베드 텍스처·스킨·애니메이션) / 성능(파이프라인·프레임 파이프라인 재사용·GPU 타이밍) / 실사용 MCP E2E 데모 씬 / Rune 카드 실연동.
