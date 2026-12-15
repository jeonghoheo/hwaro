# Stage 9 설계 — opt-in GGX PBR·4광원·절차적 hemisphere IBL·PBR BLEND 정렬·MASK 그림자

- 기준일: 2026-12-15
- 기준: `main` `b0d08da` (Stage 8 완료, Khronos glTF 10종 10/10, 검수 합격)
- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/stage9`, 브랜치 `feat/stage9`
- 선택: 사용자가 `docs/design/stage9-options.md` 후보 A로 확정 (2026-12-15) — Stage 8 options 후보 B 계승
- 원칙: **opt-in**. `hw.kit.pbr`를 호출하지 않은 잡은 기존 경로·유니폼 tail(zeros)·로그가 변하지 않는다. 기존 4씬 baseline md5, GLTF7 8프레임·GLTF8 9프레임 md5, Khronos 10/10(opt-in OFF)을 회귀 게이트로 고정. 새 Rust/Python 의존성 0, 네트워크 다운로드 0. 커밋·푸시는 사용자.

## 0. 범위 (델리버러블)

- **S9-A1 설정 표면**: host op `__hw.pbr` / JS `hw.kit.pbr(opts)` + `PbrCfg` 상태(기본 OFF) + 검증·로그. 새 바인드그룹·텍스처·예산 증가 0.
- **S9-A2 uniform 336→480B**: 기존 필드 offset 불변, tail 144B만 append. per-draw 기록 및 `PBR9_UNIFORM` 로그.
- **S9-A3 WGSL GGX 경로**: Cook-Torrance GGX, Smith-Schlick-GGX, Schlick Fresnel, 최대 4 방향광(주광 1 + 추가 3), 절차적 hemisphere IBL + Karis EnvBRDF 근사. 기존 `hw_pbr_shade` 본문은 **무수정**, GGX 별도 헬퍼만 추가하고 `u.pbr3.x > 0.5` 균일 분기로 호출.
- **S9-A4 투명·그림자**: `sortBlend` opt-in PBR BLEND 뷰 깊이 역순 정렬; `maskShadow` opt-in MASK 깊이 패스 컷아웃 캐스팅(새 depth-only pipeline 1종). PCF 3×3·1024²·bias 유지.
- **S9-A5 픽스처·씬·스모크·문서**: authored fixture 3종, `scenes/pbr9_scene.js`, `smoke_pbr9.sh`(양성 프레임 + 음성 5종 + 성능), README/stage3 README/assets README 갱신(AGENTS.md는 정지 조건에 따라 수정하지 않음).

## 1. API·상태 (S9-A1)

`hw.kit.pbr({ brdf?, ibl?, lights?, sortBlend?, maskShadow? })` — host op `__hw.pbr`. 상태는 host `State.pbr_cfg`에만 두고(JS 상태 복제 없음), **sticky**: 생략 필드는 이전 값 유지, 검증 전부 통과 후에만 한 번에 커밋(부분 갱신 없음). prelude는 `pbr: function (opts) { return __hw.pbr(opts || {}); }`로 전달.

초기값 `PbrCfg::default()`: `brdf = Legacy(0)`, `ibl_intensity = 0`, `ibl_sky = [1,1,1]`, `ibl_ground = [0.25,0.25,0.25]`, `lights = []`, `sort_blend = false`, `mask_shadow = false`.

검증(위반 시 `hw: kit.pbr ...` 명시 에러, 기존 상태 불변):
- `brdf`: 문자열 `"legacy"` 또는 `"ggx"`만.
- `ibl`: 객체. `intensity` 생략/유한수 0..=8. `sky`/`ground` 생략/길이 3 유한수 각 채널 0..=8.
- `lights`: 배열(항목 ≤3; 초과 시 `hw: kit.pbr lights: at most 3 additional lights (4 total with hw.kit.light)`). 각 항목 객체이며 `dir` 필수 길이 3 유한수·비영(영벡터 에러 문구에 `zero vector` 포함), `color` 생략/[r,g,b] 각 채널 0..=8(기본 [1,1,1]), `intensity` 생략/0..=8(기본 1). 배열이 주어지면 기존 추가광 목록을 통째로 교체(빈 배열 허용 = 추가광 0).
- `sortBlend`, `maskShadow`: 생략/boolean만.
- `lights` 개별 항목/필드의 타입 오류, NaN/Infinity, 범위 밖 값은 모두 명시 에러.

로그(`op_log`, 스크립트 종료 시 js_log에 합류):
- 이 job에서 처음 `hw.kit.pbr`가 성공한 순간 1회: `PBR9_UNIFORM bytes=480 slot_align=<u32> ualign=<u32>` (Gpu에 `uniform_align` 저장). `slot_align`이 변경 전(336B 시점) 값과 다르면 구현을 중단하고 보고한다(기대: Metal 256 정렬 → 512 유지).
- 설정이 실제로 바뀔 때마다 1회(동일 값 재호출은 로그 없음): `PBR9 mode=<legacy|ggx> lights_total=<1+len> ibl=<intensity> sort_blend=<true|false> mask_shadow=<true|false>`.

## 2. Uniform layout (S9-A2)

`struct U` 끝에 9개 vec4(144B)를 appended; `UNIFORM_BYTES = 480`; 기존 offset 0..336 불변:

| offset | 필드 | 의미 |
|---|---|---|
| 336 | `pbr3: vec4<f32>` | x = mode(0 legacy/1 ggx), y = ibl_intensity, z = total_light_count(1+extras), w = 0 예약 |
| 352 | `ibl_sky: vec4<f32>` | rgb = sky radiance, a=0 |
| 368 | `ibl_ground: vec4<f32>` | rgb = ground radiance, a=0 |
| 384/400 | `ext_light0_dir`, `ext_light0_col` | dir xyz, w=0 / rgb color, w=intensity |
| 416/432 | `ext_light1_dir`, `ext_light1_col` | 동일 |
| 448/464 | `ext_light2_dir`, `ext_light2_col` | 동일 |

- 모든 vec4 16B 정렬, struct size 480B. `bgl3`/`min_binding_size`·버퍼 바인딩 크기는 `UNIFORM_BYTES` 참조 자동 반영.
- per-draw 기록: 기존 pbr tail 뒤에 144B append. cfg OFF/legacy 또는 비-PBR mesh는 tail 전부 0.0 (레거시 산술 비트 불변). GGX ON이면 위 값 기록(빈 추가광 슬롯은 0).
- attention: `fs3p`/`fs3p_shadow`는 `u.pbr3.x > 0.5`일 때만 GGX 헬퍼 호출; legacy(`<=0.5`)는 기존 `hw_pbr_shade` 호출 그대로.

## 3. WGSL GGX 경로 (S9-A3)

새 헬퍼 `hw_pbr_shade_ggx(in, vis) -> vec4<f32>`는 기존 `hw_pbr_shade`의 샘플링/TBN/노멀맵/alpha 순서를 그대로 복제하고 조명 산술만 교체한다(기존 `hw_pbr_shade` 본문 무수정). 상수 `PI = 3.14159265`. 입력별:

- `rough = clamp(pbr0.y * mr_s.g, 0.0, 1.0)`, `r = clamp(rough, 0.04, 1.0)`, `a = r*r`, `a2 = a*a`, `metallic = clamp(pbr0.x * mr_s.b, 0,1)`, `base = color.rgb * baseTex.rgb`, `alpha = pbr2.y * baseTex.a`, `occ = mix(1, occTex.r, pbr0.z)`, `em = pbr1.xyz * emTex.rgb`, `f0 = mix(vec3(0.04), base, metallic)`.
- `n` = normal-mapped world normal (기존 `hw_pbr_shade`와 동일한 TBN 처리), `V = hw_pbr_norm(eye.xyz - wpos)`, `NdotV = max(dot(n,V),0)`.

**방향광 i** (주광 `u.light.xyz`/`u.lcol.rgb*u.lcol.w`/`vis`; 추가광 j=0..2는 `ext_lightj_dir` 정규화, `ext_lightj_col.rgb*ext_lightj_col.w`, `vis=1`; `u.pbr3.z`로 언롤 분기, 동적 인덱싱 없음):
- `L = normalize(dir)`, `NdotL = max(dot(n,L),0)`, `NdotL<=0 || NdotV<=0`이면 기여 0.
- `H = hw_pbr_norm(L+V)`, `NdotH = max(dot(n,H),0)`, `VdotH = max(dot(V,H),0)`.
- GGX NDF: `D = a2 / (PI * max(NdotH*NdotH*(a2-1)+1, 1e-6)^2)`.
- Smith-Schlick-GGX: `k = (r+1)^2 / 8`; `G1(x) = x / (x*(1-k)+k)`; `G = G1(NdotL)*G1(NdotV)`.
- Fresnel: `F = f0 + (1-f0)*(1-VdotH)^5`.
- `diffuse_brdf = (vec3(1)-F) * (1-metallic) * base / PI`; `spec_brdf = D*G*F / max(4*NdotL*NdotV, 1e-6)`; 기여 = `(diffuse_brdf + spec_brdf) * light_color * NdotL * vis`.
- 주광·추가광 모두 합산: `direct = Σ_i contrib_i` (추가광은 그림자 없음).

**ambient·IBL**:
- `diff_amb = base * (1-metallic) * light.rgb * light.ambient * occ` (기존 ambient를 별도 확산 항으로 유지; F 곱 없음).
- `ibl_scale = pbr3.y * occ`; `sky = ibl_sky.rgb`, `ground = ibl_ground.rgb`.
- 확산 IBL: `hemi_n = mix(ground, sky, clamp(0.5+0.5*n.y, 0,1)) * ibl_scale`; `ibl_diff = base*(1-metallic)*hemi_n`.
- 스페큘러 IBL: `R = reflect(-V, n)`; `hemi_r = mix(ground, sky, clamp(0.5+0.5*R.y,0,1)) * ibl_scale`.
  Karis EnvBRDF 근사(UE4 2014):
  ```
  c0 = vec4(-1, -0.0275, -0.572, 0.022)
  c1 = vec4(1, 0.0425, 1.04, -0.04)
  rr = r * c0 + c1
  a004 = min(rr.x*rr.x, exp2(-9.28 * clamp(NdotV,0,1))) * rr.x + rr.y
  AB = vec2(-1.04, 1.04) * a004 + rr.zw
  env_brdf = f0 * AB.x + AB.y   // vec3
  ```
  `ibl_spec = env_brdf * hemi_r`.
- `ibl_scale == 0`이면 IBL 항은 정확히 0.
- 최종 `rgb = direct + diff_amb + ibl_diff + ibl_spec + em`; 반환 `vec4(rgb, alpha)`; MASK discard/BLEND alpha/OPAQUE alpha 처리는 기존 `fs3p`/`fs3p_shadow`와 동일 순서.

호환 계획: 균일 분기에서 Naga/Metal 검증 실패가 2회 반복되면 `fs3p_ggx`/`fs3p_ggx_shadow` 별도 entry + PBR 파이프라인 8종 추가로 전환한다. 그래도 실패하면 중단·보고.

## 4. BLEND 정렬·MASK 그림자 (S9-A4)

**sortBlend** (기본 false):
- `sort_blend=true`일 때 두 번째 PBR BLEND 루프의 draw 인덱스 목록을 정렬: 각 draw의 `local_bounds(mesh)` 중심을 `m4_model(d.pos,d.rot,d.scale*mesh.size)`로 월드 변환 후 `depth = dot(center_world - cam.eye, cam.fwd)`; `depth` 내림차순(먼 것 먼저), 동률은 draw 인덱스 오름차순 tie-break. `f32::total_cmp` 사용, 난수·시간 없음.
- pure helper `blend_sort_order(entries: &[(usize, f32)]) -> Vec<usize>`로 분리하고 단위테스트(먼저=큰 depth, 동률 tie-break, 1개/빈 목록).
- `sort_blend=false`면 기존 draw 순서 그대로(기존 gltf7 alpha blend md5 불변).
- 정렬은 PBR BLEND에만 적용; PBR OPAQUE/MASK 루프와 legacy 경로는 불변.

**maskShadow** (기본 false):
- 새 depth-only pipeline `pipeline_shadow_pbr_mask`: layout [bgl3, bgl_pbr], vertex `vs3p`(vbuf 0 pos/nrm + uvbuf 1 uv), fragment `fs_shadow_mask`(no color targets), depth write on/LessEqual. fragment는 `textureSample(pbr_base_img, pbr_base_sampler, in.uv)`로 `baseAlpha = u.pbr2.y * base_s.a`; `baseAlpha < u.pbr0.w`이면 `discard`; 그 외 return(빈 targets 허용 형태로 컴파일 확인).
- shadow pass 분기: `maskShadow=true`이고 mesh.pbr.alpha_mode≈1(MASK)일 때만 새 pipeline + bind group 1 `pbr.bind` + uvbuf 사용; BLEND(>1.5)는 여전히 제외; OPAQUE/legacy는 기존 `pipeline_shadow` 유지. `maskShadow=false`면 기존 동작(비-OPAQUE 전부 제외) 그대로.
- shadow uniform 기록 시(항상 또는 maskShadow 활성 시) mvp 외에 `pbr0.w = alpha_cutoff`(offset 300), `pbr2.y = base_alpha`(offset 324)를 기록해 마스크 테스트가 U를 읽게 한다. mvp offset 0 불변.
- PCF 3×3, 1024² Depth32Float, bias/strength, SHADOW_BYTES 로그 불변.

## 5. 픽스처·씬·스모크 (S9-A5)

`stage3/tools/make_gltf_fixtures.py`(stdlib only, 결정적 바이트)에 authored GLB 3종 추가(기존 생성기 헬퍼 재사용, `assets/`에 저장, md5를 `assets/README.md` 기록):
1. `gltf_pbr9_roughness.glb` — MR 텍스처(needs_pbr=true 강제): 금속/유전체 × roughness 4단(0.1/0.35/0.65/1.0) 패치. 화면에서 각 패치를 1개 이상 픽셀로 probe 가능한 배치.
2. `gltf_pbr9_blend2.glb` — 서로 다른 색의 반투명 BLEND 쿼드 2장(서로 겹치고 카메라 깊이가 다름), 두 노드/prim으로 분리되어 JS에서 그리기 순서를 바꿀 수 있음.
3. `gltf_pbr9_mask_shadow.glb` — alpha cutoff 0.5의 MASK 텍스처 쿼드(절반 투명/cutout), 그림자 받는 바닥은 kit plane 등으로 구성 가능.

`stage3/scenes/pbr9_scene.js`(신규, Math.random·시계 없음) 후보 프레임:
- GGX OFF 대조(Stage 7 근사 공식 유지), GGX 단일광 roughness 4단, 추가광 2개 합산, IBL sky≠ground(위/아래 법선), IBL intensity 0 대조, BLEND 정순/역순 2프레임(sortBlend=true), BLEND shadow on/off, maskShadow=false/true MASK 프레임. 각 프레임 의미·수치를 console.log로 남김.

`stage3/smoke_pbr9.sh`(신규, `smoke_gltf8.sh` 패턴: 격리 root `run/pbr9_root`, `artifacts/pbr9`, run/pbr9_* 로그):
- 2회 렌더 전 프레임 PNG md5 동일(결정론).
- GGX 픽셀: Python 참조 구현(위 수식 독립 작성)과 채널 ±3/255; roughness 0.1→0.35→0.65→1.0 스페큘러 피크 단조 감소; 추가광 2개 합산 공식 ±3/255; IBL sky/ground 위/아래 픽셀 차 ≥20/255, intensity 0 프레임 대조 픽셀 차 0; OFF 프레임은 Stage 7 근사 공식.
- BLEND: sortBlend=true에서 near→far draw와 far→near draw 프레임 md5 동일, 겹침 중심 픽셀 합성 공식 ±3/255; sortBlend=false에서는 두 순서가 달라짐(음성 대조); shadow on/off에서 BLEND 커버 픽셀 차 0.
- MASK: maskShadow=false는 cutout 아래 바닥 lit, true는 cutout 아래 바닥 shadowed(픽셀 차 ≥20/255) 및 불투명 영역 대비; BLEND는 shadow on/off 무관.
- 로그: `PBR9_UNIFORM bytes=480 slot_align=... ualign=...` 1줄(기존 값과 동일), `PBR9 mode=ggx ...` 변경당 1회, 설정 음성 5종(추가광 4개, zero dir, intensity 9, ibl sky 범위 밖, brdf/타입 오류)이 각각 지정 에러로 실패하고 데몬 생존.
- 성능: 320×240 8프레임 동일 씬에서 GGX+4광원+IBL 잡과 OFF 잡을 3회 반복한 `render_ms` 중앙값 비 ≤2.0.
- 마지막 줄 `PBR9 SMOKE OK`.

회귀 게이트: `cargo test --release`(기존 25 + 신규 pass, 0 failed), `bash regress.sh` → `BASELINE OK (4)`, `smoke_gltf7.sh` 8/8 md5·기대값 불변, `smoke_gltf8.sh` 9/9 md5 불변, 기존 스모크 전부 OK, `tear/run.sh --node` `TEAR CONTRACT OK (7)`, `python3 tools/gltf_coverage_probe.py --no-build` 10/10(이 작업 트리에 `run/gltf_probe/samples` 10종을 main에서 복사해 둔 로컬 캐시만 사용; 네트워크 다운로드 금지). `git diff --check` clean.

## 6. 문서·검수

- 구현 후 갱신: `README.md`(Stage 9 행·빠른 시작 `smoke_pbr9.sh`·kit 표면 `hw.kit.pbr`·알려진 한계), `stage3/README.md`(Stage 9 절·API·수식·한계·실측 수치), `stage3/assets/README.md`(신규 픽스처 md5), `docs/design/webgpu-daemon-design.md` §5 Stage 9 포인터. **`AGENTS.md`는 정지 조건(권한·설정 파일)으로 수정하지 않는다.**
- 구현 worker 종료 후 메인이 전체 게이트를 직접 재실행하고 reviewer가 이번 delta만 1패스 검수 → `docs/review/stage9.md`. 지적은 국소·저위험이면 1회 수정 후 1회 재검수.
- `NOW.md`에 상태·다음 명령 갱신. 커밋·푸시는 사용자.
