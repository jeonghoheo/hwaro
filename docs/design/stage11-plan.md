# Stage 11 계획 — 옵트인 클레이/툰 셰이딩 · 외곽선 · SSAA (기존 경로 비트 동일)

- 기준일: 2026-12-15
- 기준: `feat/teaser` 워크트리(HEAD `10e8966` + Stage 10 미커밋 델타). Stage 10 완료 상태에서 이어간다.
- 원칙: **전부 opt-in**. `hw.kit.clay`를 호출하지 않고 `postFX`의 `aa`/`outline`을 쓰지 않은 잡·프레임은 기존 경로·로그·픽셀이 비트 동일해야 한다. 기존 `regress.sh` baseline 4씬 md5, GLTF7/8·기존 자산 md5, 기존 스모크 합격 문자열 불변. 신규 Rust/Python 의존성 0, 네트워크 0, 새 job param 0(MCP/hwagent 스키마 변경 없음). 커밋·푸시는 사용자.
- 범례: 수식·기본값·에러 문구·로그 형식은 이 문서가 정본이다. 구현이 문서와 달라야 하면 메인에 보고 후 문서를 먼저 고친다.

## 0. 범위 (델리버러블)

- **S11-A 클레이/툰 셰이딩**: `hw.kit.clay(opts)`(host op `__hw.clay`) — 스텝/소프트 셰이딩(`toon`), 매트 클레이 재질(`clay`: wrap·grain·rim). legacy kit 경로(plain/textured/detail × shadow/no-shadow × LDR/HDR)와 glTF PBR 경로(`fs3p`/`fs3p_shadow`, MASK/BLEND 포함)에 적용.
- **S11-B 외곽선**: `hw.kit.postFX(canvas, { outline })` — 깊이 기반 실루엣/경계 외곽선. 최종 합성(HDR/tonemap/grade) **이후** 출력 해상도에서 적용되어 외곽선 색이 표시 공간 그대로 나온다.
- **S11-C AA/슈퍼샘플링**: `hw.kit.postFX(canvas, { aa })` — 1..=4 정수 배율 SSAA(내부 해상도 W*aa×H*aa 렌더 → 결정적 box downsampling). HDR/grade/FX와 조합 가능. 외곽선과 조합 시 깊이도 output 해상도로 min-resolve 후 사용.
- **S11-D 검증·문서**: `scenes/stage11_scene.js`, `scenes/stage11_aa_scene.js`, `scenes/stage11_negative_scene.js`, `smoke_stage11.sh`(외부 python3/jq 토큰 0), `examples/stage11_check.rs`(Rust PNG/픽셀 검증), Rust 단위 테스트, README/stage3 README 갱신, 전용 스모크 + 기존 회귀 게이트.

## 1. API·검증·로그

### 1.1 `hw.kit.clay(opts)` — 전역 sticky 설정 (pbr과 같은 패턴)

prelude: `clay: function (opts) { return __hw.clay(opts || {}); }`, host op 이름 `__hw.clay` → `clay_op`. 상태는 `State.clay_cfg: ClayCfg`, 기본 전부 OFF.

```text
ClayCfg { toon: ToonCfg { on: bool, bands: f32, softness: f32 },   // 기본 on=false, bands=3, softness=0.12
           clay: MatCfg  { on: bool, grain: f32, grain_scale: f32, wrap: f32, rim: f32 } }
           // 기본 on=false, grain=0.25, grain_scale=9.0, wrap=0.35, rim=0.15
```

- `opts`는 객체가 아니면 에러 `hw: kit.clay expects an options object`. 생략 필드는 이전 값 유지(sticky). 전 필드 검증 통과 후에만 한 번에 커밋(원자적). 동일 값 재호출은 로그 없음.
- `toon`:
  - `false` → `toon.on=false`(다른 값 유지). `true` → `on=true, bands=3, softness=0.12`(기본값으로 리셋). 객체 → `on=true`, 명시 필드만 갱신(생략 필드는 현재 저장값 유지; 최초에는 기본값).
  - `bands`: 유한한 정수 2..=8. 위반: `hw: kit.clay toon bands must be an integer within 2..=8`
  - `softness`: 유한수 0..=0.5. 위반: `hw: kit.clay toon softness must be within 0..=0.5`
  - 그 외 타입: `hw: kit.clay toon must be a boolean or object`
- `clay`:
  - `false` → off. `true` → `on=true` + 기본값 리셋(grain=0.25, grainScale=9, wrap=0.35, rim=0.15). 객체 → `on=true`, 명시 필드만 갱신.
  - `grain` 0..=1: `hw: kit.clay clay grain must be within 0..=1`
  - `grainScale` 0.5..=64: `hw: kit.clay clay grainScale must be within 0.5..=64`
  - `wrap` 0..=1: `hw: kit.clay clay wrap must be within 0..=1`
  - `rim` 0..=1: `hw: kit.clay clay rim must be within 0..=1`
  - 그 외 타입: `hw: kit.clay clay must be a boolean or object`
- 반환 객체: `{ ok:true, toon, bands, softness, clay, wrap, grain, grainScale, rim }` (toon/clay는 bool).
- 로그(`op_log` → result.json js_log):
  - 이 job에서 처음 성공한 순간 1회: `CLAY11_UNIFORM bytes=32 binding=1`
  - 설정이 실제로 바뀔 때마다 1회: `CLAY11 toon=<on|off> bands=<정수> softness=<f32> clay=<on|off> wrap=<f32> grain=<f32> grainScale=<f32> rim=<f32>` (Rust `{}` Display, 예: `0.12`, `0.25`, `9`). 저장 상태 기준(off여도 저장값 출력).

### 1.2 `hw.kit.postFX(canvas, cfg)` 확장 (기존 필드 불변)

prelude는 `cfg.outline`/`cfg.aa`가 **명시된 경우에만** 그대로 전달한다(coercion 금지). host `post_fx_op`는 기존 검증 뒤(커밋 전) 다음을 파싱한다. 생략/undefined/null은 기본값.

- `aa`: 정수 1..=4, 기본 1. 위반: `hw: postFX aa must be an integer within 1..=4`.
  - 캔버스 내부 크기 제한: `w*aa > 8192 || h*aa > 8192`이면 `hw: postFX aa <aa> internal size <W>x<H> exceeds 8192` (검증은 commit 전, 캔버스 상태 불변).
  - `Canvas.finish: FinishCfg { aa: u32, outline: Option<OutlineCfg> }` 기본 `{1, None}`. **postFX 호출은 매번 전체 교체**(기존 fx/hdr과 동일하게 생략 필드는 기본값).
- `outline`: 생략/null/undefined/false → off. `true` → 기본값 `{ width: 2, color: [0.08, 0.07, 0.10], threshold: 0.08 }`. 객체 → 생략 필드는 위 기본값.
  - `width`: 정수 1..=8. `hw: postFX outline width must be an integer within 1..=8`
  - `color`: 길이 3 배열, 각 유한수 0..=1. `hw: postFX outline color must be [r,g,b] within 0..=1`
  - `threshold`: 유한수 0.01..=1.0. `hw: postFX outline threshold must be within 0.01..=1`
  - 그 외 타입(숫자·문자열·배열 등): `hw: postFX outline must be a boolean or object`
- 반환 객체에 `aa`(number), `outline`(bool) 추가. 기존 반환 필드는 그대로.
- 로그: 프레임 렌더 시 `finish.on() = (aa > 1 || outline.is_some())`이고 마지막 로그와 다르면 1회
  `FINISH11 aa=<n> outline=<on|off> width=<w> threshold=<t> color=<r>,<g>,<b>` (outline off면 width=0 threshold=0 color=0,0,0). finish가 off가 되면 `finish_logged=None`으로 리셋(로그 없음).
- Waiver(각 캔버스 1회, 기존 `PBR_ALPHA_WAIVER`/`POSTFX_HDR_WAIVER` 패턴):
  - clay 활성(`toon.on || clay.on`) 프레임: `CLAY11_WAIVER clay/toon shading active; analytic pixel self-check waived; smoke_stage11 asserts the pixels`
  - finish 활성 프레임: `FINISH11_WAIVER finish passes active (aa or outline); analytic pixel self-check waived; smoke_stage11 asserts the pixels`
  - 해당 프레임 `FrameReport.ok`는 기존 `bloom_on || ...`와 함께 `true`로 처리하고 corner/center는 실제 픽셀 참조값으로 남긴다. 장면은 `!info.ok`에서 throw하므로 waiver 없이는 실패한다.

## 2. Clay uniform·바인딩 (기존 U 480B 불변)

- **`UNIFORM_BYTES = 480` 불변** (`PBR9_UNIFORM bytes=480` 로그·`smoke_pbr9.sh` 게이트 보존). 기존 per-draw `U`는 건드리지 않는다.
- `bgl3`에 **binding 1** 추가: 비-dynamic uniform, visibility FRAGMENT, `min_binding_size = CLAY_BYTES = 32`. WGSL `struct ClayU { c0: vec4<f32>, c1: vec4<f32> }; @group(0) @binding(1) var<uniform> clay: ClayU;` (같은 group/binding 번호를 다른 entry가 쓰는 기존 관례 허용).
- `Engine`에 job 수명 `clay_ubuf`(32B, UNIFORM|COPY_DST)를 두고, `cv.ubind`·`cv.shadow_ubind` 생성 시 binding 1로 함께 바인딩한다(다른 bgl3 바인드그룹은 이 둘뿐). 매 프레임 submit 전에 32B를 write.
- 유효값(프레임 기록):
  - `c0 = [style_on, toon_on, bands, softness]`, `style_on = (toon.on || clay.on) ? 1 : 0`
  - `c1 = [wrap_eff, grain_eff, scale_eff, rim_eff]`; `clay.on`이면 저장값, 아니면 `[0, 0, 9, 0]`(toon-only는 wrap/grain/rim 0).
- 프래그먼트 분기는 `if (clay.c0.x > 0.5) { clay 경로 } else { 기존 코드 원문 그대로 }`. `clay.c0.x`는 uniform이라 균일 제어 흐름(textureSample·dpdx 허용). else 분기 산술은 기존과 동일하게 유지(regress baseline md5로 검증).

### 2.1 WGSL 수식 (정본)

```text
hash(i: vec3<i32>) -> u32:
  var h = bitcast<u32>(i.x) * 374761393u
  h = (h + bitcast<u32>(i.y) * 668265263u) ^ (h >> 13u)
  h = (h * 1274126177u) ^ (h >> 16u)
  h = h + bitcast<u32>(i.z) * 2147483647u
  h = (h ^ (h >> 15u)) * 2246822519u
  h = h ^ (h >> 13u)
  return h
hashf(i) = f32(hash(i) >> 8u) / 16777215.0

value_noise(p: vec3<f32>) -> f32:
  fl = floor(p); f = p - fl; i = vec3<i32>(i32(fl.x), i32(fl.y), i32(fl.z))
  u = f*f*(3 - 2f); 8 corner = hashf(i + (0|1)^3) trilinear mix (x→y→z 순서 고정)

clay_albedo(base, wp) = base * (1.0 + (value_noise(wp * c1.z) - 0.5) * c1.y)

toon(x):
  s = max(c0.w, 0.0001)
  q = clamp(x, 0, 1); t = q * c0.z; f = floor(t); fr = t - f
  return (f + smoothstep(0.5 - s, 0.5 + s, fr)) / c0.z

clay_light(albedo, n, wp, vis):
  L = normalize(u.light.xyz); V = normalize(u.eye.xyz - wp)
  d = max((dot(n, L) + c1.x) / (1.0 + c1.x), 0.0)
  diff = d * vis
  if (c0.y > 0.5) { diff = toon(diff) }
  k = u.light.w + (1.0 - u.light.w) * diff * u.lcol.w
  rgb = albedo * u.lcol.rgb * k
  rim = c1.w * pow(1.0 - max(dot(n, V), 0.0), 3.0) * 0.5
  rgb = rgb + albedo * u.lcol.rgb * rim
  return rgb
```

- **legacy 경로**(`fs3`, `fs3t`, `fs3td`, `fs3_shadow`, `fs3t_shadow`, `fs3td_shadow`): clay 분기에서 `base`는 기존 샘플링 결과(색×텍스처×디테일), `b = clay_albedo(base, wpos)`, `rgb = clay_light(b, n, wpos, vis) + b * u.color.a`; 기존 `if (u.spec.x > 0)` 하이라이트는 유지(shadow 판은 `hw_spec_vis(n,wpos,vis)`). alpha 1.0.
- **PBR 경로**(`fs3p`, `fs3p_shadow`): `clay.c0.x > 0.5`이면 새 `hw_clay_pbr(in, vis)` 호출(우선순위: clay > ggx > legacy). `hw_pbr_shade`/`hw_pbr_shade_ggx` 본문은 무수정. `hw_clay_pbr`는 `hw_pbr_shade`와 동일하게 base/normal/occlusion/emissive 텍스처와 TBN 노멀맵을 샘플링하고(mr은 미사용) alpha=`u.pbr2.y * base_s.a`, `b = clay_albedo(u.color.rgb*base_s.rgb, wpos)`, `rgb = clay_light(b, n, wpos, vis) * occ + u.pbr1.xyz*em_s`. 반환 `vec4(rgb, alpha)`; 기존 MASK discard/BLEND alpha 처리는 fs3p 래퍼에서 그대로. clay 활성 시 PBR BRDF/GGX/추가광/IBL/금속·거칠기 스페큘러는 사용하지 않음(문서 명시).
- CPU 미러(단위 테스트/스모크 검증용): 위 수식·hash 그대로 Rust에서 재현(이미지 기대값 ±4/255 비교).

## 3. SSAA·외곽선 파이프라인 (finish 경로)

`finish_on = finish.aa > 1 || finish.outline.is_some()`. **finish_on==false 프레임은 기존 do_render 경로·할당·로그가 그대로다**(코드상 `if !finish_on { 기존 } else { ... }`로 분리). finish_on일 때만 다음을 수행한다. 해상도 W×H, 내부 Wi=W*aa, Hi=H*aa. `fmt = hdr_on ? Rgba16Float : Rgba8Unorm`.

### 3.1 신규 파이프라인·WGSL (Gpu::new에서 1회 생성)

- `bgl_resolve`: binding0 `texture_2d<f32>`(Float filterable true), binding1 uniform 16B `RU { p: vec4<f32> }`(x=ss). entry `vspost`+`fsresolve`; target `Rgba8Unorm`(`pipeline_resolve_unorm`) / `Rgba16Float`(`pipeline_resolve_hdr`). `fsresolve`: 출력 픽셀 좌표 `dst=vec2<i32>(floor(clip.xy))`, `s=i32(ru.p.x)`, 최대 4×4 루프로 `i<s && j<s`인 `textureLoad(src, dst*s+vec2(i,j), 0)` vec4 합을 `f32(s*s)`로 나눠 반환(고정 합산 순서).
- `bgl_dresolve`: binding0 `texture_depth_2d`, binding1 uniform 16B(x=ss). entry `vspost`+`fsresolve_depth`; target `R32Float`(`pipeline_resolve_depth`). `textureLoad(depth_src, dst*s+vec2(i,j), 0)`의 **min**을 구해 `vec4(min,0,0,1)` 반환(전경 깊이, raw depth 그대로).
- `bgl_outline`: binding0 `texture_2d<f32>`(filterable true, 입력 색), binding1 `texture_2d<f32>`(Float **filterable:false**, R32Float 깊이), binding2 uniform 32B `OU { p0: vec4<f32>, p1: vec4<f32> }`(p0=[width,threshold,near,far], p1=[r,g,b,0]). entry `vspost`+`fsoutline`; target `Rgba8Unorm`(`pipeline_outline`). `fsoutline`:
  - `dims = textureDimensions(outline_depth)`(vec2<i32>), `pc = clamp(pixel, 0, dims-1)`.
  - `src = textureLoad(outline_color, pc, 0)`.
  - `d0raw = textureLoad(outline_depth, pc, 0).x`; `lin(z) = near*far / max(far - z*(far-near), 1e-4)`를 center와 4탭 `pc + (±w,0)/(0,±w)`(w=i32(p0.x+0.5), clamp)에 대해 계산.
  - `rel_k = abs(dn-d0) / max(min(dn,d0), 1e-4)`, `maxrel = max(4탭)`. `maxrel > threshold`이면 `vec4(p1.rgb, 1.0)`, 아니면 `src` 반환.
- WGSL 루프/캐스팅은 명시적 i32 사용, 바인딩 번호 충돌은 기존 모듈 관례(entry별 비사용 바인딩 허용)를 따른다. 파이프라인은 depth 없음, fullscreen triangle `vspost` 재사용.

### 3.2 프레임 실행 순서 (finish_on)

메모리는 `TEXTURE_CAP_BYTES`(128MiB)와 `State.tex_bytes` 실시간 가산/차감으로 관리한다(기존 캔버스 bytes·shadow·bloom 포함). 초과 시 기존 형식의 명시 에러 `texture_budget_exceeded: finish <name> <W>x<H> needs <n> bytes, job already holds <held> bytes, cap is <cap> bytes`.

1. **scene 단계**(제출 #1): `target_view`/`depth_view`를 finish용으로 선택.
   - `aa>1`: 내부 색(Wi×Hi, fmt; RENDER_ATTACHMENT|TEXTURE_BINDING) + 내부 깊이(Wi×Hi, Depth32Float; RENDER_ATTACHMENT|TEXTURE_BINDING)를 transient로 생성(가산). scene 패스는 기존 파이프라인 선택(shadow_on/hdr_on) 그대로 이 target/depth로 렌더.
   - `aa==1`: 출력 크기 base(W×H, fmt; RENDER_ATTACHMENT|TEXTURE_BINDING)를 transient 생성, scene은 `cv.depth_view`로 렌더. `cv.depth` 생성 usage에 `TEXTURE_BINDING` 추가.
   - shadow 패스는 기존 그대로 제출 #1에 포함.
   - `outline` 있고 `aa>1`이면 **depth resolve**를 제출 #1에 포함: `depth_lin`(W×H R32Float; RENDER_ATTACHMENT|TEXTURE_BINDING)을 먼저 budget 검사 후 할당, `ss_depth_view`를 입력으로 fsresolve_depth(ss=aa) → `depth_lin`. 제출 #1 후 `ss_depth` destroy + `tex_bytes -= bytes`.
   - `outline` 없고 `aa>1`이면 제출 #1 후 `ss_depth` destroy + 차감.
   - `aa==1`이고 `outline`이면 `cv.depth_view`(ss=1) → `depth_lin`을 제출 #1에 포함.
2. **색 resolve 단계**(aa>1만, 제출 #2): `ss_depth` 해제 후 base(W×H, fmt)를 budget 검사 후 할당, fsresolve(ss=aa)로 `ss_tex_view → base_view`. 제출 #2 후 `ss_tex` destroy + 차감. (`aa==1`은 base가 이미 scene 결과)
3. **후처리 단계**(제출 #3): `scene_out = base_view`.
   - `hdr_on`: legacy `ensure_hdr`를 호출하지 않고 새 헬퍼 `ensure_hdr_finish`(cv.hdr_samp/cv.hdr_ubuf 생성, bloom 필요 시 budget 검사 후 cv.bloom_tex/view 생성·가산; **cv.hdr_tex/view는 할당하지 않음**). 기존과 동일한 HU 48B를 write. bloom pass1은 binding1=base_view, binding2=base_view인 커스텀 bind group으로 bloom_view에 렌더(bloom_on일 때); composite는 binding1=base_view, binding2=cv.bloom_view(없으면 base_view)인 커스텀 bind group + `pipeline_post_hdr`로 target=outline 있으면 `graded`(W×H Rgba8Unorm transient, budget 검사 후 할당) 아니면 `cv.view`에 렌더. POSTFX_HDR/POSTFX_HDR_WAIVER 로그는 legacy와 동일 조건으로 남긴다. `cv.hdr_logged`/`hdr_waived` 공유.
   - `!hdr_on && use_fx`: `ensure_fx`로 uniform 확보(fx_tex/view는 기존처럼 미사용), 기존과 같은 FX 16B write, 커스텀 bind group(bgl_post: Nearest sampler, binding1=base_view, binding2=cv.fx_ubuf)으로 target=graded(있으면) 또는 cv.view에 `pipeline_post`.
   - `!hdr_on && !use_fx`: outline 있으면 여기서 색 출력 없음(base가 outline 입력). outline 없으면 fsresolve(ss=1)로 base_view → cv.view 복사(resolve 파이프라인 재사용).
   - `outline` 있으면 **최종 outline 패스**: 입력 색 = graded(후처리 있었으면) 또는 base_view, 깊이 = depth_lin. uniform OU write(p0 `[width as f32, threshold, near, far]`, p1 `[color.rgb, 0]`). near/far는 `draws`에서 처음 발견되는 카메라의 `Camera.near/far`(Camera struct에 near/far 저장 추가, 없으면 0.1/200.0). target `cv.view`. 후처리 패스가 이미 있으면 같은 제출 #3에서 그 뒤에 실행.
   - readback copy는 항상 최종 `cv.view`(cv.texture)에서 수행하고 poll/map/unmap 후 transient(base, depth_lin, graded) destroy + 차감. 반환 전 `FrameReport`는 기존과 동일하게 corner/center/expected/ok 계산(waiver 처리).
4. `ensure_hdr` 재사용 호환: finish에서 bloom_view를 만들고 후에 같은 캔버스가 legacy HDR 경로로 돌아갈 때 `ensure_hdr`이 `cv.hdr_view`를 만들면서 기존 `bloom_view`가 있으면 `cv.hdr_bind = Some(hdr_bind(gpu, cv, true))`로 재바인딩하도록 보완한다(기존 동작 영향 없는 1줄 수준 수정).
5. 메모리 실측 목표(문서화용): 1920×1080, aa=2, HDR, outline, shadow에서도 단계별 해제로 128MiB 이내 동작해야 한다. (제출 #1 scene 시점 최대 ≈ canvas 16.6MB + shadow 4.2MB + ss color 66.4MB + ss depth 33.2MB + depth_lin 8.3MB = 128.6MB < 134.2MB; 이후 해제하며 진행)
   - `finish_on` 프레임은 제출이 최대 3회로 늘어나지만 픽셀 결정론은 유지(고정 순서·고정 합산).

## 4. 검증 계획 (스모크·체커·게이트)

### 4.1 `examples/stage11_check.rs` (Rust, png crate, std only; Cargo.toml [[example]] 등록)

subcommands(실패 시 exit 1, PASS/FAIL 출력):
- `pixel <png> <x> <y> <r> <g> <b> [tol]`
- `toon <png> <base_r> <base_g> <base_b> <ambient> <intensity> <bands> <min_each> <max_mid>`: 구면 프레임에서 레벨 `ambient+(1-ambient)*(k/bands)*intensity` (k=0..bands) 근처 픽셀 수를 각각 세고 각 ≥min_each, 중간(밴드 사이) 픽셀 비율 ≤max_mid, 배경 corner 확인.
- `wrap <png> <x> <y> <base_r> <base_g> <base_b> <ambient> <intensity> <ndl> <wrap> [tol=4]`: 기대 `k=ambient+(1-ambient)*((ndl+wrap)/(1+wrap))*intensity`, `rgb=base*k` (±tol, 0..255 반올림).
- `rim <off.png> <on.png> <cx> <cy> <r> <max_center_diff> <min_edge_bright>`: 중심 반경 r/3 내 차 ≤max_center_diff, 가장자리 링에서 on이 더 밝은 픽셀 차 ≥min_edge_bright인 픽셀 수 > 0.
- `grain <png> <x0> <y0> <x1> <y1> <base_r> <base_g> <base_b> <ambient> <intensity> <grain> <scale> <cam_z> <fov_deg> <w> <h> <half_w>`: 직교 큐브 정면(z=half_w, NDX/NDY→world x,y) 내부 지정 박스의 모든/표본 픽셀을 §2.1 hash·noise CPU 미러로 계산한 기대색과 ±4 비교, 픽셀 분산 > 최소값 확인(노이즈 평탄도 배제).
- `outline <off.png> <on.png> <r> <g> <b> <min_outline> <max_changed_outside_frontier>`: on의 차이 픽셀은 모두 정확히 outline 색(±1)이고, 개수 ≥min_outline; off와 on이 같은 픽셀은 변경 0; 중심(내부) 픽셀은 off와 동일; on에서 outline 색 픽셀이 off의 실루엣 경계(비배경↔배경 전이) ±2px 안에만 존재함을 스캔 검사. width 2 프레임도 별도로 넓이 증가(개수 > width1 개수*1.5) 확인.
- `box <small.png> <large.png> <factor> <tol>`: large를 factor×factor box 평균(0..255 반올림/절사 허용) 후 small과 전 픽셀 |diff| ≤ tol.
- `diff <a.png> <b.png> <min_diff_pixels>`: 두 PNG의 다른 픽셀 수 ≥min_diff_pixels. `same <a.png> <b.png>`: 전 픽셀 동일.
- (선택) `not-red <png> <x> <y>` 등은 pixel로 대체.
체커는 PNG 8-bit RGBA/RGB 정규화 디코드(mcp_stage10.rs의 decode_png 패턴 재사용), 파일명·치수 검증 포함.

### 4.2 `scenes/stage11_scene.js` (320×240, 16프레임, Math.random/시계 0)

프레임 설계(장면은 clay sticky·postFX 호출을 명시적으로 세팅; 각 프레임 `S11 FRAME t=.. probe=..` 로그, `!info.ok` throw 없음):
- t0 `legacy_ref`: clay 미호출, finish off, 카메라 [0,0,4] fov50, 빛 `{dir:[0.4,0.5,0.8], color:[1,1,1], intensity:1, ambient:0.25}`, 색큐브 A.
- t1 `clay_reset_same`: 이 전에 try/catch로 잘못된 `hw.kit.clay({toon:5})`·`hw.kit.postFX(cv,{aa:3.5})`가 에러를 던졌는지 로그(`S11 NEG_CAUGHT yes`), 이후 `hw.kit.clay({toon:false, clay:false})` 호출(POSTFX config는 t0과 동일 off 유지—postFX는 호출하지 않음). t0과 **동일 픽셀/md5**.
- t2 `toon_sphere`: `hw.kit.clay({toon:{bands:3,softness:0.02}, clay:false})`, 구(r=0.9, color [0.8,0.8,0.8]) 카메라 [0,0,3.5] fov50, 빛 `{dir:[0.3,0.4,0.85], color:[1,1,1], intensity:1, ambient:0.25}`. 체커 `toon`: base=0.8, ambient=0.25, intensity=1, bands=3, 각 레벨 ≥300px, 중간 픽셀 비율 ≤20%.
- t3 `clay_wrap`: `hw.kit.clay({toon:false, clay:{wrap:0.5, grain:0, rim:0, grainScale:9}})`, 큐브 A를 카메라 [0,0,4]에서, 빛 `{dir:[0.8660254,0,0.5], color:[1,1,1], intensity:1, ambient:0.25}` (앞면 법선 ndl=0.5). 체커 `wrap`로 중심 픽셀 공식 검증(base 큐브색, ambient 0.25, intensity 1, ndl 0.5, wrap 0.5).
- t4 `clay_norim`, t5 `clay_rim`: t2와 같은 구/빛/카메라, clay `{wrap:0,grain:0,rim:0}` vs `{wrap:0,grain:0,rim:0.6}`. 체커 `rim`.
- t6 `clay_grain`: clay `{grain:0.6, grainScale:10, wrap:0, rim:0}`, 큐브 A 정면(카메라 [0,0,4] fov50, 빛 `{dir:[0,0,1], color:[1,1,1], intensity:1, ambient:0.25}`), base color 예: [0.8,0.5,0.3], 큐브 스케일 1.0(정면 z=0.5). 체커 `grain`로 전면 박스 픽셀 CPU 미러 비교 + 분산.
- t7 `clay_pbr_off`, t8 `clay_pbr_on`: `hw.kit.gltf("assets/gltf_tex.glb")` 같은 카메라로 clay off/on(`{toon:{bands:3,softness:0.1}, clay:{wrap:0.35,grain:0.25,grainScale:9,rim:0.15}}`). 체커 `diff`(변경 픽셀 ≥500), 비배경 커버리지 확인.
- t9 `outline_off`: clay off, postFX `{}`(finish off), 큐브 A 색큐브(청록 계열, 예 [0.2,0.7,0.9]), 빛 ambient 1/intensity 0(평평한 색). 카메라 [0,0,4] fov50.
- t10 `outline_on`: 같은 큐브, `postFX(cv, { outline: { width:1, color:[1,0,0], threshold:0.08 } })`. 체커 `outline`.
- t11 `outline_w2`: 같은 큐브, `postFX(cv, { outline: { width:2, color:[1,0,0], threshold:0.08 } })`; t10 대비 outline 픽셀 수 > 1.5배.
- t12 `outline_postfx`: 같은 큐브, `postFX(cv, { brightness:0.5, exposure:1.2, tonemap:"reinhard", outline:{width:1,color:[1,0,0],threshold:0.08} })` → outline 색은 정확히 (255,0,0), 내부는 tonemap/grade 적용값(t9와 다름, 빨강 아님).
- t13 `aa2_outline_hdr`: 같은 큐브, `postFX(cv, { aa:2, exposure:1.1, tonemap:"reinhard", bloom:0.0, outline:{width:1,color:[1,0,0],threshold:0.08} })` → red outline 존재(체커 pixel/outline 계열 검사), center 비빨강, 실행 성공.
- t14 `aa2_outline_bloom`: 같은 큐브, `postFX(cv, { aa:2, exposure:1.0, tonemap:"none", bloom:0.5, bloomThreshold:0.3, outline:{width:1,color:[1,0,0],threshold:0.08} })` → outline red 존재, center 비빨강; bloom 패스 실행 검증.
- t15 `restore_legacy`: `hw.kit.clay({toon:false, clay:false})`, `postFX(cv, {})`, t0과 같은 큐브 A/카메라/빛 → **t0과 동일 픽셀/md5**.
- 로그: `S11 NEG_CAUGHT ...`, `S11 FRAME t=.. probe=.. center=.. corner=..`.

### 4.3 `scenes/stage11_aa_scene.js` (단일 프레임, 2D+3D 혼합)

- `params.width`에 따라 `aa`: W=320,H=240 → aa=2; W=160,H=120 → aa=4; W=640,H=480 → aa=1. `postFX(cv, { aa: aa })`.
- 내용: 2D `hw.tri`(예: 밝은 대각 삼각형) + 3D 구/큐브(카메라 fov/aspect 동일 4:3, 같은 NDC 배치). clear 색 고정. Math.random 0.
- 스모크: 같은 씬을 3개 해상도로 각각 1프레임 렌더 → `check box 320.png 640.png 2 2` 그리고 `check box 160.png 640.png 4 2` (양방향 커버리지: small에 각 픽셀이 0/255가 아닌 혼합값이 다수 존재 확인; 회귀 방지). 320·160 렌더는 2회씩 렌더해 md5 결정론도 확인.

### 4.4 `scenes/stage11_negative_scene.js` + 스모크 음성 케이스

시드별 1건씩 uncaught 호출로 job failed, `status` 에러 문자열에 지정 부분 포함:
1. `hw.kit.clay(5)` → `kit.clay expects an options object`
2. `toon:{bands:1}` → `kit.clay toon bands must be an integer within 2..=8`
3. `toon:{bands:3.5}` → 같은 문구
4. `toon:{softness:0.9}` → `kit.clay toon softness must be within 0..=0.5`
5. `toon:"soft"` → `kit.clay toon must be a boolean or object`
6. `clay:{grain:1.5}` → `kit.clay clay grain must be within 0..=1`
7. `clay:{grainScale:0}` → `kit.clay clay grainScale must be within 0.5..=64`
8. `clay:{wrap:-0.1}` → `kit.clay clay wrap must be within 0..=1`
9. `clay:{rim:2}` → `kit.clay clay rim must be within 0..=1`
10. `clay:3` → `kit.clay clay must be a boolean or object`
11. `postFX(cv,{aa:0})` → `postFX aa must be an integer within 1..=4`
12. `postFX(cv,{aa:2.5})` → 같은 문구
13. `postFX(cv,{aa:5})` → 같은 문구
14. `postFX(cv,{outline:{width:0}})` → `postFX outline width must be an integer within 1..=8`
15. `postFX(cv,{outline:{color:[1,0]}})` / `[2,0,0]` → `postFX outline color must be [r,g,b] within 0..=1`
16. `postFX(cv,{outline:{threshold:0}})` → `postFX outline threshold must be within 0.01..=1`
17. `postFX(cv,{outline:7})` → `postFX outline must be a boolean or object`
18. 캔버스 3000×100 + `postFX(cv,{aa:4})` → `postFX aa 4 internal size 12000x400 exceeds 8192`
- 스모크: 각 시드 job failed + 에러 부분 일치 로그; 음성 후 정상 잡 `done`, 데몬 ping 생존.

### 4.5 `smoke_stage11.sh` (python3/jq 토큰 0, 전용 네임스페이스 `run/stage11*`, `artifacts/stage11*`)

- 자체 root/socket 데몬, 자체 빌드 로그, 격리 정리(다른 run/artifacts 삭제 금지).
- main scene 320×240 16프레임 2회 렌더: 16/16 PNG md5 동일, t1==t0 및 t15==t0 md5, 서로 다른 md5 ≥12, `js_log`에 `CLAY11_UNIFORM bytes=32 binding=1` 정확히 1회, `CLAY11 ` 라인 존재 및 변화 시퀀스 확인, `FINISH11 aa=2 outline=on width=1` 라인, `CLAY11_WAIVER`/`FINISH11_WAIVER` 각 1회 이상, `S11 NEG_CAUGHT` 로그 2건.
- 체커로 §4.2 각 프레임 픽셀 검증(위 subcommand).
- aa_scene 3해상도 box 검증 + 320/160 2회 md5 일치.
- 음성 18종 + 데몬 생존 + 정상 잡.
- 성능/예산 참고 수치 기록(320×240 16프레임 및 1080p 1프레임 finish 샘플 render_ms 가능하면; 필수 아님, 미측정 시 미검증 표기).
- 마지막 줄 `STAGE11 SMOKE OK`.

### 4.6 회귀 게이트

- `cd stage3 && cargo test --release` 기존 38 + 신규 단위 테스트(≥3: toon 레벨/경계, clay hash·noise 결정성·범위, finish cfg/outline 기본값·on() 판정) 모두 pass.
- `bash smoke_stage11.sh` → `STAGE11 SMOKE OK`; 새 씬 2회 렌더 md5 일치.
- `bash regress.sh` → `BASELINE OK (4)` (4씬 PNG md5 불변).
- `bash smoke_mcp.sh` → `MCP SMOKE OK pass=10 fail=0 ... mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1` 불변.
- 기존 스모크 전부 OK(가능한 범위): `smoke_stage10.sh`, `smoke_pbr9.sh`, `smoke_scenefinish.sh`, `smoke_postfx.sh`, `smoke_gltf7.sh`, `smoke_gltf8.sh`, `smoke_gltfext.sh`, `smoke_gltfhard.sh`, `smoke_multitex.sh`, `smoke_teaser_characters.sh`, `smoke_teaser_asset.sh`, `smoke_teaser_rig.sh`, `smoke_teaser_free_asset.sh`, `tear/run.sh --node` → `TEAR CONTRACT OK (7)`. **주의**: `smoke.sh`/`smoke_gltf.sh`/`smoke_texlight.sh`는 `run/`을 비워 ignored `run/teaser_free_src`·기존 로그를 지우므로 실행하지 말 것(또는 백업/복원 보장 시만; 메인 재검증은 안전 스모크와 regress로).
- 기존 자산 md5 불변: `assets/teaser/clay_matrioshka.glb` `325549f2…`, `clay_test_character.glb` `17c11ec8…`, `free_lantern.glb` `01cad277…`; 기존 `baseline/manifest.json` 불변.
- `grep -c 'py''thon3' smoke_stage11.sh`=0, `grep -c 'jq' smoke_stage11.sh`=0. `Cargo.lock` 변경 0, `Cargo.toml`은 예제 등록만. `git diff --check` clean. 원본 사진(`stage3/run/teaser_refs/`) 미사용. AGENTS.md·커밋·푸시 금지(문서 최종 반영은 메인).

## 5. 문서

- 코드 구현 후 README.md / stage3/README.md에 Stage 11 절 추가: API(`hw.kit.clay`, postFX `aa`/`outline`), 수식·패스 순서, 로그·waiver, 한계(PBR clay는 BRDF/추가광/IBL/금속 미사용; 외곽선은 깊이 기반 3D 한정, 2D tri 비포함; aa는 1..=4·내부 8192 제한·128MiB 예산; transient 할당 비용; `visual self-check waiver`), **실측 수치·로그**.
- `docs/design/stage11-plan.md`는 이 문서. 완료 후 메인이 `docs/design/teaser-plan.md` §3.3/§6/§7/§10, `agent-pipeline-plan.md`, `AGENTS.md`, `docs/review/stage11-*.md`, `NOW.md` 갱신.

## 6. 구현·검증 델타 (2026-12-15, 구현 후 메인 기록)

- 구현 파일: `stage3/src/engine.rs`(Stage 11 전부), `stage3/examples/stage11_check.rs`, `stage3/scenes/stage11_scene.js`, `stage3/scenes/stage11_aa_scene.js`, `stage3/scenes/stage11_hd_scene.js`, `stage3/scenes/stage11_negative_scene.js`, `stage3/smoke_stage11.sh`, `stage3/Cargo.toml`(`stage11_check` 예제 등록만), `README.md`, `stage3/README.md`. 그 외 기존 씬/스모크/자산/baseline/문서 수정 없음. `Cargo.lock` 불변.
- **프레임 확장**: §4.2의 16프레임에 검증 공백을 닫기 위해 6프레임을 추가해 **22프레임**이 됐다. t16/t17 = `gltf_pbr9_roughness.glb`(needs_pbr=true) PBR clay off/on(`hw_clay_pbr` 픽셀 검증: 4 MR 패치 모두 (224,224,224), k=0.878178, t16 대비 diff 16384px), t18/t19 = clay+legacy shadow off/on(그림자 진 평면 (51,54,57)=base×0.25, 밝은 평면 (136,145,153)=k 0.667814, diff 4876px), t20/t21 = PBR clay shadow off/on(`fs3p_shadow` 분기, t17과 동일). 기존 t7/t8 probe명은 혼동 방지를 위해 `clay_tex_off`/`clay_tex_on`(legacy textured clay)으로 바꿨다.
- **1080p 최악 예산**: §4.2의 perf 샘플과 별도로 `scenes/stage11_hd_scene.js`(1920×1080, aa=2 + outline width=2 + shadow + bloom + clay/toon) 1프레임을 스모크에서 2회 렌더해 예산·실행을 검증한다. 메인 재검증: status=done 2/2, 1920×1080, PNG md5 `1830b4d1da2478a91f75a713dd2a2b74` 일치, `texture_bytes=24930304`, render_ms 194/194(실행 변동; 워커 회차 191/193·195/196).
- **발견·수정 결함**: `aa=1` + outline only(no HDR/FX) 프레임에서 finish 경로가 `graded_view.unwrap()`으로 panic하던 버그를 `oc.is_some() && post_active` 조건으로 수정(t12가 이 경로를 검증). `stage11_check`에 `dims`/`blended`/`pixdiff`/`brighter`/`outline_postfx` 등 보조 subcommand를 추가했다.
- **메인 재검증 실행(2026-12-15)**: `cargo test --release` → **42 passed; 0 failed**(신규 단위테스트 4: `clay_toon_levels_and_boundaries`, `clay_hash_noise_deterministic_and_bounded`, `finish_and_outline_defaults_and_on`, `clay_cfg_defaults_and_uniform`); `bash smoke_stage11.sh` → `STAGE11 SMOKE OK` (real 6.38–6.68 s, 로그 `run/stage11_smoke_main.log`); `bash regress.sh` → `BASELINE OK (4)`; `bash smoke_mcp.sh` → `MCP SMOKE OK pass=10 fail=0 ... mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1` 불변; `bash tear/run.sh --node` → `TEAR CONTRACT OK (7)`; `bash smoke_pbr9.sh` → `PBR9 SMOKE OK`; `bash smoke_stage10.sh` → `STAGE10 SMOKE OK`; 기존 안전 스모크 13종 OK(`run/stage11_old_summary.txt`, 각 `run/stage11_old_smoke_*.log`); 자산 md5 3종(`325549f2…`/`17c11ec8…`/`01cad277…`)·`baseline/manifest.json`(`79de9f30…`)·`Cargo.lock` 불변; `git diff --check` clean; `smoke_stage11.sh` python3/jq 토큰 0.
- **스모크 미실행**: `smoke.sh`/`smoke_gltf.sh`/`smoke_texlight.sh`는 `run/` 전체를 비워 ignored `run/teaser_free_src`·로그를 지우므로 이번 회차 의도적으로 실행하지 않았다(베이스라인 4씬은 `regress.sh`로, gltf7/8/ext/hard는 각 전용 스모크로 검증). Khronos 10종 재프로브는 캐시 부재로 미검증(Stage 8 기록은 과거 값).
