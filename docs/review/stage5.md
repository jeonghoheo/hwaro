# Stage 5 검수 기록 — 장면 완성도: 스페큘러·HDR 마감·그림자 (2026-12-14)

설계: `docs/design/stage5-plan.md`. 이전: `docs/review/stage4.md`.
판정: **합격** — 1차 검수 수정필요 2(낮음 2) → 전건 수정 → 재검수 2/2 닫힘, 신규 지적 0.

작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage5`, 브랜치 `feat/stage5-scenefinish`(기준 `origin/main` = `b9741d6`). **커밋·푸시 안 함(사용자 몫).**

## 단위와 증거

| 단위 | 산출물 | 실측 증거 |
|---|---|---|
| S5-A 스페큘러 | `material({specular, shininess})`, uniform eye/spec(208B), hw_spec(), CPU 미러 | t0(생략)==t1(`specular:0`) md5 `1f004cab…` · 피크 휘도 91.7→236.0 · 어두운 면 diff 0.00 · 광원 이동 피크 (145,90)→(123,110) · 음성(-1, 0) 거부 |
| S5-B HDR 마감 | `postFX({exposure, tonemap, bloom, bloomThreshold})`, Rgba16Float 파이프라인 사본, 2패스 블룸(반해상도) | exposure t6=102→t7=204 · Reinhard(4)=204(`4/5`) vs tonemap none 255 · ACES(4)=248 · 블룸 halo 5.6→68.3→d=8 5.6, 코너 delta 0 · 레거시 md5 t4==t5 `4c5bf9db…` · POSTFX_HDR 5줄 · 음성(`"foo"`, bloom 5) 거부 |
| S5-C 그림자 | `light({shadow})`, 1024² Depth32Float + comparison sampler + PCF 3×3, `m4_ortho` 프레임 AABB, 깊이 패스 | k_lit(C)=0.8493→(130,134,143), k_sh(1)=0.25→(38,40,42) · 그림자 내부 1116px 전부 기대 일치(±3) · lit 바닥 16558px max delta 0 · strength 0.5→(84,87,93) 1116px 일치 · 광원 이동 centroid 183.4→123.4(60px), 1433 newly shadowed/1126 lit again · t17==t13 `72d79aa0…`, t18==t14 `01bdbd7a…` · SHADOW 3줄 |
| 통합 | `scenes/scenefinish_scene.js`(20프레임) · `smoke_scenefinish.sh` | t19 조합(spec+shadow+reinhard+bloom) 렌더 · 2회 렌더 20/20 PNG md5 동일 · ffprobe 20 · 예산 `texture_bytes=5576704` = canvas 614400 + hdr/bloom 768000 + shadow 4194304(1회) |

## 최종 게이트 (2026-12-14, 마지막 수정 후 메인 실측)

| 명령 (`stage3/`) | 결과 |
|---|---|
| `bash smoke.sh` | `KIT SMOKE OK` · render 168ms / encode 86ms / wall 370ms (기존 161/92/361 대비 +4.3%/-6.5%/+2.5%, ±10% 이내) |
| `bash smoke_gltf.sh` | `GLTF SMOKE OK` |
| `bash smoke_postfx.sh` | `POSTFX SMOKE OK` |
| `bash smoke_texlight.sh` | `TEXLIGHT SMOKE OK` |
| `bash smoke_multitex.sh` | `MULTITEX SMOKE OK` |
| `bash smoke_scenefinish.sh` | **`SCENEFINISH SMOKE OK`** (20프레임) |
| `bash regress.sh` | **`BASELINE OK (4)`** (기존 4씬 PNG md5 불변) |
| `RUNS=5 bash tear/run.sh` | **`TEAR CONTRACT OK (7)`** — 5/5 파일, runs=5, 7초 (기존 미검증 "runs≥5 안정성" 해소) |
| `git status` 범위 | 수정 `stage3/src/engine.rs`(+1531/-40) + 신규 `docs/design/stage5-plan.md`·`stage3/scenes/scenefinish_scene.js`·`stage3/smoke_scenefinish.sh` 뿐. 금지 파일·baseline·Cargo.lock 변경 0, 새 의존성·자산 0 |

## 검수 이력

1차(reviewer, hy4-flash, 2026-12-14): 수정필요 2.

| # | 심각도 | 지적 | 수정 |
|---|---|---|---|
| 1 | 낮음 | `docs/design/stage5-plan.md:93` SHADOW 로그를 "최초 활성화 시 1줄"로 약속했으나 구현·스모크는 설정 변경마다 1줄(§2 POSTFX_HDR 문구와도 모순) | plan §3 문구를 "그림자가 실제로 그려지는 프레임의 최초 활성화/설정 변경마다 1줄"로 수정 |
| 2 | 낮음 | `stage3/src/engine.rs:4064` 섀도 맵 할당·4MB 계상·SHADOW 로그가 `light.shadow.on` 게이트라 draw 없는 2D 전용 프레임에서도 계상·로그(깊이 패스는 `shadow_on` 게이트로 미실행) | 게이트를 `shadow_on`(`light.shadow.on && !draws.is_empty()`)으로 변경 |

2차(reviewer): 2건 전부 `ok=true`, 신규 지적 0.

## 미검증·한계 (숨기지 않고 남김)

- 셀프체크 완화 2곳(의도·로그 명시): `bloom>0` 프레임은 해석적 center 검사 waiver(`ok=true`, 로그 `POSTFX_HDR_WAIVER`), 그림자 켜진 프레임은 center 정확 비교 대신 coverage(로그 `SHADOW_WAIVER`). 픽셀 정확성은 `smoke_scenefinish.sh`의 독립 픽셀 검증에 의존한다.
- 스페큘러를 텍스처·detail·glTF draw에 켠 조합, 그림자를 glTF 메시에 켠 조합은 스모크에 별도 프레임이 없다(엔진 경로는 공용 — 정적 확인만, 실측 미실행).
- `hw.kit.draw({color})` 오버라이드가 재질 specular/shininess를 유지하는 동작은 스모크 프레임 없음(코드 확인만).
- HDR/블룸/섀도 예산 초과(`texture_budget_exceeded`) 에러 경로는 64MB 캡 때문에 런타임 미실행(코드 확인만).
- Rgba16Float 렌더 타깃·filterable 샘플링과 comparison sampler는 Apple M1/Metal(wgpu 31)에서만 실측.
- 성능 ±10%는 kit 씬 1회 측정 기준(다른 씬·다른 머신 미측정).
