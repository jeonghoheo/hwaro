# hwaro (화로)

**에이전트가 쓴 JS 씬을 받아 Metal GPU로 렌더해 PNG 시퀀스·H.264 MP4로 돌려주는 헤드리스 WebGPU 렌더 데몬.**

Rust + [wgpu](https://wgpu.rs) + [Psychoscript](https://crates.io/crates/psychoscript)(confined JS VM) + MCP.
에이전트는 TypeScript 프로젝트를 세우지 않고 **씬 스크립트 한 장**만 던진다 — 데몬이 웜 상태로 GPU를 쥐고 있고, 잡 큐·세션·스냅샷·취소를 관리한다.

```
agent (OpenCode / Rune / any MCP client)
  │   MCP stdio (6 tools)        or        unix socket JSON-lines (7 ops)
  ▼
hwarod ── warm process, one wgpu device for its whole life
  ├─ job queue        one render at a time, texture budget 128 MiB
  ├─ sessions         script + seed + params only (data-only snapshots)
  └─ render           Psychoscript VM → wgpu(Metal) → PNG frames → ffmpeg → MP4
```

![postFX 데모](docs/images/preview.gif)

*`stage3/scenes/postfx_scene.js` — 120프레임. 비네트·채도·밝기를 트윈으로 구동하고, 2패스 파이프라인이 매 프레임 적용한다. (GIF는 256px·8fps로 축소)*

## 왜 만들었나

[baku](https://github.com/anomalyco/baku)(anomalyco)는 같은 일을 Blender로 한다. Blender는 이 기기(MacBook Air M1, 16GB)에서 무겁고, 라이브러리로 쓰려면 18,853줄 패치 + GPL 전염이 따라온다.
wgpu는 처음부터 라이브러리이므로 **그 층이 통째로 사라진다** — 엔진 개조 없이 데몬을 쓸 수 있다.

- baku는 **구조·API 형상만** 참고했다(클린룸). GPL 코드는 복사하지 않았다 — `docs/research/baku-architecture-reverse.md`
- TypeGPU·three.js는 쓰지 않는다: TypeGPU는 헤드리스 실행 경로가 사실상 없고, three.js는 wgpu + 자체 kit이 이미 덮는 층을 브라우저 JS에 다시 세우는 일이다 — `docs/research/typegpu-headless-feasibility.md`

## 현재 상태

Stage 0–3 통과(2026-12-13) + Stage 4·5·6·7·8·9·10 증분 완료(2026-12-15, Stage 0~8 검수 합격; Stage 8 Khronos glTF 10종 재프로브 **10/10** — Fox skins·AnimatedMorphCube morph 포함; Stage 9 opt-in GGX PBR·4광원·절차적 hemisphere IBL·BLEND 정렬·MASK 그림자 구현·스모크 OK; Stage 10 컨택트시트·glTF loop/poseBlend·카메라 up·MCP 저작/결과/오류 표면 구현·`smoke_stage10.sh` OK, Khronos 재프로브는 캐시 부재로 이번 회차 미검증; Stage 11 옵트인 클레이/툰·깊이 외곽선·SSAA 구현·PBR clay·clay shadow·1080p 예산 검증(`smoke_stage11.sh` OK)). **설계 §5 로드맵 Stage 9까지 완료 + Stage 10 저작 표면 + Stage 11 스타일/마감 증분.**

| 단계 | 목표 | 결과 | 증거 |
|---|---|---|---|
| 0 | VM → wgpu → PNG 왕복 | 통과 | `CLEAR OK` / `TRI OK` / `PNG MATCH` |
| 1 | 지속 device, 결정적 120프레임 MP4 | 통과 | 3회 실행 산출물 바이트 동일, 552ms |
| 2 | 웜 데몬·잡 큐·복구·MCP | 통과 | 왕복 95–146ms, `kill -9` 복구 1.57s, smoke 17 PASS |
| 3 | **에이전트가 kit만으로 씬 완성** | 통과 | raw op 0건, 120프레임 62,990B, 픽셀 자체검증 |
| 4 | 회귀 게이트·텍스처 v2·2데몬 동시성 | 통과 | `BASELINE OK (4)` · `MULTITEX SMOKE OK` · `TEAR CONTRACT OK (7)` |
| 5 | 장면 완성도: 스페큘러·HDR 마감·그림자 (전부 옵트인) | 통과 | `SCENEFINISH SMOKE OK` (20프레임) · `BASELINE OK (4)` |
| 6 | glTF 실전 확장: 머티리얼·임베드 PNG 텍스처·노드 TRS 애니메이션 | 통과 | `GLTFEXT SMOKE OK` (17프레임) · `GLTFHARD SMOKE OK` (5프레임) · `GLTF SMOKE OK` · `BASELINE OK (4)` |
| 7 | glTF 재질 확장: JPEG·PBR 텍스처 슬롯·alpha MASK/BLEND·카메라 허용 | 통과 (검수 합격) | `GLTF7 SMOKE OK` (8프레임) · 실제 Khronos 10종 재측정 8/10(예산 128MiB, 프로브 하네스 자동 프레이밍·전체 노드 렌더, 남은 실패 Fox·AnimatedMorphCube, 상세 `docs/research/gltf-coverage.md`) · `BASELINE OK (4)` · `docs/review/stage7.md` |
| 8 | glTF skins(CPU)+morph targets/weights(CPU), Khronos 10/10 | 통과 (검수 합격) | `GLTF8 SMOKE OK` (9프레임, 음성 10종, 노멀 lambert 셰이딩 포함) · Khronos 10종 재측정 **10/10**(`render_ok=10`, `failed=[]`, Fox·AnimatedMorphCube PNG+MP4) · `cargo test --release` 25/25 · `BASELINE OK (4)` · `docs/research/gltf-coverage.md` · `docs/review/stage8.md` |
| 9 | opt-in GGX PBR·4광원·절차적 hemisphere IBL·PBR BLEND 정렬·MASK 그림자 | 통과 | `PBR9 SMOKE OK` (19프레임·2회 렌더 19/19 PNG md5 일치·음성 6종, perf ratio 1.870 ≤ 2.0) · `cargo test --release` 29/29 · `BASELINE OK (4)` · `GLTF7 SMOKE OK` (8프레임 md5 불변) · `GLTF8 SMOKE OK` (9프레임 md5 불변) |
| 10 | 컨택트시트·glTF loop/구간+poseBlend·카메라 up·MCP 저작/결과/오류 표면 | 통과 | `STAGE10 SMOKE OK` (8프레임 2회 md5, 시트 128x96·md5 `b0998f86...`·픽셀 오차 0, 음성 8종, MCP10 pass=14) · `HAGENT OK` · `cargo test --release` 38/38 · `BASELINE OK (4)` · `MCP SMOKE OK pass=10 fail=0` · `TEAR CONTRACT OK (7)` · 기존 스모크 전부 OK |
| 11 | 옵트인 클레이/툰 셰이딩·깊이 외곽선·SSAA (기존 경로 비트 동일) | 통과 | `STAGE11 SMOKE OK` (22프레임 2회 22/22 md5·t0=t1=t15·distinct 18, 픽셀 체커 toon/wrap/rim/grain/outline/box + PBR clay `gltf_pbr9_roughness.glb` 4패치 wrap(224,224,224, k=0.878178) + clay+legacy shadow(dark 51,54,57 / lit 136,145,153, diff 4876px), AA box diff ≤0.5/255, 1080p aa2+outline(w2)+shadow+bloom+clay/toon 2회 1920×1080 md5 일치 `1830b4d1da2478a91f75a713dd2a2b74`·render_ms 195/194 avg 194·texture_bytes 24930304, 음성 18종) · `cargo test --release` 42/42 · `BASELINE OK (4)` · `MCP SMOKE OK pass=10 fail=0` mp4 md5 불변 · `TEAR CONTRACT OK (7)` · 기존 스모크 13종 OK |

**에이전트 루프(2026-12-16, `docs/design/agent-loop-plan.md`)**: PsychoScript `=0.10.0`(+`psychoscript-std =0.8.0`) 업그레이드로 스크립트 `line:column` 진단·erasable TypeScript 옵트인(`typescript`, 세션 스냅샷 보존)·명시적 실행 상한(`Clock::ThreadCpu`, 기본 `script_timeout_ms=30000`, `1..=600000`, `slice_ms=5000`, `max_steps=50M`, `max_heap_bytes=256MiB`, 출력/결과/소스 상한) 적용. MCP 도구 6종(`hwaro_wait` 추가, `_meta.progressToken` 진행 알림·`timeout_ms`), `hwaro_result`/`hwaro_wait` `attach: full|small|none`(기본 small, 512px 정수 박스 평균 이미지 블록 + `structuredContent.attach`), 취소 잡 터미널 정리. tear 계약 8종(`script` 추가), `smoke_agentloop.sh`(`AGENTLOOP SMOKE OK pass=21 fail=0`), 단위테스트 51개.

Stage 3 이후 증분: glTF(.glb) 로더 · 포스트FX(vignette/밝기/대비/채도) · 텍스처(PNG, **밉·sRGB·detail 옵트인**) · 조명(방향광+앰비언트) · 추형(box/sphere/plane) · tear 계약 8종(2데몬 동시성·script 포함) · **회귀 baseline**(`regress.sh`, 4씬 PNG md5 고정) · **스페큘러 하이라이트·HDR 노출/톤매핑/블룸·방향광 그림자**(Stage 5, 전부 옵트인) · **glTF 임베드 PNG baseColor 텍스처·sampler·노드 TRS 애니메이션(`model.pose`)**(Stage 6) · **Stage 6 하드닝**(Khronos `BoxTextured`/`BoxAnimated` 실렌더, glTF `*Mipmap*` sampler 렌더 프레임, 임베드 텍스처 예산 초과 런타임) · **Stage 7 glTF 재질 확장**(JPEG·PBR 텍스처 슬롯·alpha MASK/BLEND·카메라 허용) · **Stage 8 glTF skins + morph targets/weights**(CPU 스키닝·모프, `GLTF_SKIN`/`GLTF_MORPH` 로그) · **Stage 9 opt-in GGX PBR**(Cook-Torrance GGX·추가 방향광 최대 3개·절차적 hemisphere IBL·`sortBlend`·`maskShadow`, `PBR9_UNIFORM`/`PBR9 mode` 로그) · **Stage 10 저작 표면**(옵트인 contact_sheet PNG, glTF `wrapTime`/`pose(...,opts)` loop·구간·`poseBlend` 1..=8 가중 nlerp, `hw.kit.camera up`, MCP width/height/contact_sheet·결과 필드·failed `isError`, hwagent `--sheet-*`) · **Stage 11 스타일/마감**(옵트인 `hw.kit.clay` 클레이/툰·`postFX` `aa` 1..=4 SSAA·깊이 기반 3D `outline`, `CLAY11`/`FINISH11` 로그·웨이버, 상세는 `stage3/README.md` Stage 11 절).

## 빠른 시작

```sh
cd stage3
cargo build --release

bash smoke.sh           # kit 씬 → 120프레임 MP4 → 픽셀 검사      → KIT SMOKE OK
bash smoke_gltf.sh      # .glb 로드 → 커버리지 → 2회 렌더 md5 일치 → GLTF SMOKE OK
bash smoke_postfx.sh    # 2패스 FX: 비네트·채도·밝기 수치 검사     → POSTFX SMOKE OK
bash smoke_texlight.sh  # 텍스처·조명 on/off 밝기 차, 경로 탈출 거부 → TEXLIGHT SMOKE OK
bash smoke_multitex.sh  # 밉·sRGB·detail 조합 픽셀 검사            → MULTITEX SMOKE OK
bash smoke_scenefinish.sh # 스페큘러·HDR 톤매핑/블룸·그림자 픽셀 검사 → SCENEFINISH SMOKE OK
bash smoke_gltfext.sh   # glTF 임베드 텍스처·sampler·노드 애니메이션 검사(음성 9종 포함) → GLTFEXT SMOKE OK
bash smoke_gltfhard.sh  # 외부 Khronos glTF 2종·glTF 밉 sampler 렌더 검사 → GLTFHARD SMOKE OK
bash smoke_gltf7.sh     # glTF JPEG·PBR 텍스처·alpha MASK/BLEND·카메라 검사(8프레임) → GLTF7 SMOKE OK
bash smoke_gltf8.sh     # glTF skins·morph targets/weights 검사(9프레임, 음성 10종, 노멀 lambert) → GLTF8 SMOKE OK
bash smoke_pbr9.sh      # Stage 9: opt-in GGX PBR·4광원·hemisphere IBL·sortBlend·maskShadow 검사(19프레임, 음성 6종) → PBR9 SMOKE OK
bash smoke_stage10.sh   # Stage 10: 컨택트시트·poseBlend/loop·카메라 up·hwagent·MCP stdio 검사 → STAGE10 SMOKE OK
bash smoke_stage11.sh   # Stage 11: 클레이/툰·깊이 외곽선·SSAA·PBR clay·clay shadow·1080p 예산·픽셀 체커·음성 18종(22프레임) → STAGE11 SMOKE OK
bash smoke_agentloop.sh # 에이전트 루프: MCP 6툴·wait progress·attach full/small/none·TS·timeout·line:column → AGENTLOOP SMOKE OK pass=N fail=0
bash smoke_mcp.sh       # MCP stdio 6툴 E2E 2회(48프레임 MP4 md5 일치) → MCP SMOKE OK pass=10 fail=0
bash tear/run.sh        # 계약 8종(순서·결정론·파라미터·취소·스냅샷·동시성·script) → TEAR CONTRACT OK (8)
bash regress.sh         # 4씬 PNG md5 회귀 게이트(baseline 대조)  → BASELINE OK (4)
```

산출물은 `stage3/artifacts/<job>/`(MP4·PNG·`result.json`), 스모크별로는 `artifacts/gltf|gltfext|gltfhard|postfx|texlight|mcp/`에 보존된다. 스모크는 자기 디렉터리만 정리한다.

## MCP로 쓰기

```sh
opencode mcp add hwaro --global -- "$PWD/stage3/target/release/hwarod" mcp
```

| 도구 | 인자 | 반환 |
|---|---|---|
| `hwaro_render` | `script`, `seed?`, `width?`/`height?`(1..=4096), `frames?`(≤3600), `fps?`(≤120), `contact_sheet?`(tiles 1..=32·tile_width 16..=512·cols 1..=8), `session?` | `{ok, job, session, status, width, height, frames, fps, contact_sheet(에코), seed, queue_depth, texture_bytes}` |
| `hwaro_status` | `job` | `queued\|running\|done\|failed`, 진행 프레임, 경과 |
| `hwaro_result` | `job` | MP4 경로(디스크 확인), `frames_dir`/`artifacts_dir`/`frame_pattern`/`png_count`, `contact_sheet`(+exists), `js_log_lines`/`js_log_tail`(마지막 20줄), `texture_bytes`, 프레임 수·바이트·wall time. failed 잡은 `ok:false`·`isError:true`·`error`·`note:"job failed (terminal)"` |
| `hwaro_snapshot` | `session`, `mode: save\|load` | 데이터 전용 스냅샷(코드+시드+파라미터) 저장·복원 |
| `hwaro_cancel` | `job` | 대기=즉시 종료, 실행 중=프레임 경계에서 정지·부분 산출물 폐기 |

소켓을 직접 쓸 때의 op: `create_session · submit · status · result · snapshot · cancel · shutdown` (줄 단위 JSON).

### MCP E2E 데모

![MCP E2E 데모](docs/images/mcp_gltf.gif)

*`stage3/scenes/mcp_demo_scene.js` — 48프레임·24fps, MCP 6툴(`hwarod mcp` stdio) 경유로 렌더한 MP4에서 만든 GIF(256px·12fps로 축소). 왼쪽 `assets/BoxTextured.glb`, 오른쪽 `assets/BoxAnimated.glb`(`pose(time)`를 프레임 수에 맞춰 루프)를 kit 바닥·조명·궤도 카메라 위에 배치한다.*

- 검증: `bash stage3/smoke_mcp.sh` → 두 고립 root에서 `MCP SMOKE OK pass=10 fail=0` 2회, 48프레임·24fps MP4 `aad847a858c42ead5cfe277df2d9ea18`(78,573B) md5 2회 일치, 48/48 PNG md5 일치. 장면·실측·로그 경로는 [`stage3/README.md`](stage3/README.md).
- GIF 재생성(MCP 산출 MP4 → `docs/images/mcp_gltf.gif`):
  ```sh
  ffmpeg -y -i stage3/artifacts/mcp/mcp_demo.mp4 \
    -vf "fps=12,scale=256:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5" \
    -loop 0 docs/images/mcp_gltf.gif
  ```

## 씬은 이렇게 생겼다

`stage3/scenes/kit_scene.js` — 회전하는 큐브 + 궤도 카메라. **kit 호출만** 쓰고 원시 지오메트리 op는 0건(스모크가 검사).

```js
const cv = hw.canvas(320, 240, [0.10, 0.20, 0.30, 1.0]);
const cam = hw.kit.camera({ fov: 50, pos: [0, 1.2, 3.4], lookAt: [0, 0, 0] });
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.9, 0.4, 0.2] });

const anim = { spin: 0 };
hw.kit.tween(anim, { from: { spin: 0 }, to: { spin: Math.PI * 2 }, dur: hw.frames() - 1, ease: "quadInOut" });

for (let t = 0; t < hw.frames(); t++) {
  hw.kit.tick(t);
  hw.kit.draw(cv, { mesh: cube, camera: cam, rot: [0, anim.spin, 0] });
  hw.renderFramePng(cv, "frame_%04d.png");
}
```

| 텍스처 + 조명 (`texlight_scene.js`) | glTF (`gltf_scene.js`) |
|---|---|
| ![texlight](docs/images/texlight.png) | ![gltf](docs/images/gltf.png) |

### kit 표면

| 층 | API |
|---|---|
| 카메라·지오메트리 | `hw.kit.camera({..., up})`(up 기본 `[0,1,0]`, 평행/영/비유한 거부) · `hw.kit.mesh` · `hw.kit.primitives.{box,sphere,plane}` · `hw.kit.gltf` |
| 재질·조명 | `hw.kit.material({color, emissive, texture, detail, specular, shininess})` · `hw.kit.texture(path, {mip, srgb})` · `hw.kit.light({dir, color, intensity, ambient, shadow})` · `hw.kit.pbr({brdf, ibl, lights, sortBlend, maskShadow})` |
| 화면 | `hw.kit.postFX(cv, {vignette, brightness, contrast, saturation, exposure, tonemap, bloom, bloomThreshold, aa, outline})` — 기본값이면 원본 단일패스, HDR 옵트인은 Rgba16Float 경로; Stage 11 `aa` 정수 1..=4 SSAA(내부 ≤8192px), `outline` 깊이 기반 3D 외곽선(기본 off) |
| 스타일 | `hw.kit.clay({toon, clay})` — 옵트인·sticky. toon 기본 off(bands 3, softness 0.12), clay 기본 off(grain 0.25, grainScale 9, wrap 0.35, rim 0.15); `true`는 기본값 리셋, 객체는 명시 필드만 갱신, 호스트가 원자적 검증 |
| 애니메이션 | `hw.kit.tween(state, {from, to, dur, ease, loop})` · `hw.kit.tick(t)` · 이징 12종 · `hw.kit.gltf(path)`의 `animations`·`duration`·`pose(t, anim?, {loop,start,end})`·`wrapTime(anim,t,opts)`·`poseBlend([{animation,time,weight}])`(1..=8) |

`tween`·`tick`·이징·추형은 **JS 프렐루드**(호스트 op 없음), 나머지는 호스트 op. 씬 JS는 ambient access가 없다 — 파일 접근도 `hw.kit.gltf`/`hw.kit.texture`의 경로 구속(상대 경로만, `..`·절대 경로 거부)을 통과해야 한다.

## 설계 결정 (요약)

- **결정론**: 같은 `script + seed + params` → 같은 산출물. 시퀀스 PNG md5·MP4 바이트까지 2회 렌더 대조로 검증한다.
- **옵트인**: 새 기능(밉·sRGB·detail·스페큘러·HDR 마감·그림자)은 명시할 때만 픽셀을 바꾼다. 기본 경로는 기존 4씬 baseline md5로 고정한다.
- **스냅샷은 데이터 전용**: 살아있는 VM 토큰·GPU 핸들은 저장하지 않는다. 세션 = 코드 + 시드 + 파라미터 → 재생·롤백 가능.
- **자원 중재**: 동시 렌더 1, 텍스처 예산 128MiB, 초과 잡은 명시적 `texture_budget_exceeded`로 거부.
- **취소**: 대기 잡은 즉시, 실행 중 잡은 프레임 경계에서. 부분 산출물은 남기지 않는다(`artifacts_removed` 로그).
- **검증은 tear**: `hwarod`를 자식 프로세스로 띄워 계약 8종(`script` 포함)을 반복 실행(`RUNS=n`). 반복 실행이 실제로 cancel 경합(TOCTOU)을 잡아내 수정으로 이어졌다 — `docs/research/tear/07-contract-suite.md`

## 저장소 구조

| 경로 | 내용 |
|---|---|
| `stage0/` | 스파이크: VM → wgpu → PNG 1장 |
| `stage1/` | 지속 device, 120프레임 MP4 파이프라인 |
| `stage2/` | 웜 데몬·잡 큐·스냅샷·MCP 5툴 (삼각형만) |
| `stage3/` | **현재 본선**: kit 층, glTF, postFX, 텍스처·조명, tear 스위트 |
| `docs/design/` | 정본 설계(§0–§10), 폐기된 대안, 단계 설계(`stage4-plan`~`stage7-plan`) |
| `docs/research/` | baku 역설계, 헤드리스 WebGPU 지형, Psychoscript API, tear 통합 등 |
| `docs/review/` | 단계별 검수 기록 |

## 요구 사항

- macOS arm64 + Metal (개발·검증: MacBook Air M1 16GB). llvmpipe arm64가 없어 소프트웨어 폴백은 쓰지 않는다.
- Rust 2021 edition, `ffmpeg`(H.264 인코딩), 선택: `opencode`(MCP 등록), Node/Bun(tear 스위트).

## 알려진 한계 / 미검증

- 텍스처: 메시당 base 1장 + 선택적 `detail` 1장(uv×2 repeat). 밉·sRGB는 **옵트인**(`{mip:true}` / `{srgb:true}`, 조합 가능). 큐브맵·텍스처 배열·압축 포맷(KTX2/Basis) 미지원.
- glTF는 `.glb` 부분집합만: `baseColorFactor` · `baseColorTexture`(임베드 PNG·JPEG — 팔레트 PNG 포함, `TEXCOORD_0`, sampler 랩/필터/밉, sRGB 업로드) · metallicRoughness/normal/occlusion/emissive 텍스처 · `emissiveFactor` · `alphaMode` OPAQUE/MASK/BLEND · `doubleSided`(엔진이 항상 양면 렌더라 사실상 무시) · 노드 TRS 애니메이션(`translation`/`rotation`/`scale`, `LINEAR`/`STEP`/`CUBICSPLINE`, 균일 월드 스케일) · **CPU skins**(`JOINTS_0`/`WEIGHTS_0` 4영향, u8/u16 joints, f32 또는 normalized u8/u16 weights, IBM, 조인트 노드 scene 0 도달) · **CPU morph targets/weights**(POSITION/NORMAL 델타, TANGENT 허용·무시, node>mesh>0 기본 weights, `weights` 애니메이션 LINEAR/STEP/CUBICSPLINE, 로컬 모프→스킨 순서). `cameras` 배열은 무시한다(카메라는 `hw.kit.camera`). 미지원(명시적 에러): `JOINTS_1`/`WEIGHTS_1` · extensions · sparse accessor · 외부 URI · KTX2/WebP · `TEXCOORD_1+` · 비-TRIANGLES · 같은 deform prim 다중 인스턴스. PBR은 근사 셰이딩(정식 metallic-roughness BRDF/IBL 없음)이고 BLEND 정렬은 없으며 비-OPAQUE mesh는 그림자에서 제외된다. PBR alpha(MASK/BLEND) 프레임은 `PBR_ALPHA_WAIVER`로 자체검사 완화(문서화); Stage 9 `hw.kit.pbr` 옵트인 시 GGX·hemisphere IBL·BLEND 정렬·MASK 그림자를 켤 수 있으나 기본은 legacy 근사 PBR이다. JPEG 의존성은 `jpeg-decoder`(MIT/Apache-2.0). Khronos `BoxTextured`(팔레트 PNG·minFilter 9986 밉)·`BoxAnimated`(무명 애니메이션) 2종은 `smoke_gltfhard.sh`로, 합성 Stage 7/8 픽스처는 `smoke_gltf7.sh`/`smoke_gltf8.sh`로 검증했다. Khronos 10종 실측은 ignored 로그 기반이며 해당 GLB는 저장소에 커밋하지 않는다(라이선스/용량). 현재 실측은 **10/10**(Fox·AnimatedMorphCube 포함 `render_ok=10`, `failed=[]`; 프로브 자동 프레이밍은 node TRS max scale 포함; 상세 `docs/research/gltf-coverage.md`). 다른 외부 glTF 파일은 미검증.
- Stage 10 한계: contact_sheet는 텍스트/프레임 라벨 없음·opt-in·같은 머신 2회 md5만 게이트(md5 일반화 불가)·memory 추정 상한은 현 dims 상한 조합에서 초과 도달 불가. glTF `poseBlend`는 1..=8 클립, rotation은 클립 순서 가중 nlerp(최단경로) 후 정규화, CPU deform 단일 패스 한계 유지. 카메라 up의 비유한 성분은 호스트 숫자 검증(`num_at`/`opt_vec3`)에서 거부. 이번 회차 Khronos 10종 캐시 부재로 재프로브 미검증.
- Stage 11 한계: 전부 opt-in이며 미사용 프레임은 기존 경로·로그·baseline md5 동일. `hw.kit.clay`는 별도 32B clay uniform(group0 binding1, U=480B 불변)으로 legacy 6 entry + PBR 2 entry에 적용된다. PBR clay는 base/normal/occlusion/emissive만 사용하고 BRDF/GGX/추가광/IBL/금속·거칠기 미사용이며, 픽셀은 t16/t17(`gltf_pbr9_roughness.glb`, 4패치 224,224,224·k=0.878178·diff 16384px)과 t20/t21(`fs3p_shadow` 분기, t17과 동일)로 검증했다(legacy textured clay는 t7/t8 `clay_tex_off`/`clay_tex_on`). clay+legacy shadow는 t18/t19 평면 dark `51,54,57`(`base*0.25`) / lit `136,145,153`(k=0.667814)·diff 4876px로 검증했다. 외곽선은 깊이 기반 3D 한정(2D `hw.tri` 미포함, 첫 draw 카메라 near/far 사용), `aa` 1..=4·내부 8192px 제한·128MiB 예산(초과 시 `texture_budget_exceeded`), finish 프레임은 transient 할당과 최대 3회 제출로 비용 증가. 예산 초과 등 finish 경로의 조기 반환 오류(잡 실패 경로)에서는 그 프레임에 이미 가산된 transient bytes가 차감되지 않을 수 있다(데몬 재시작으로 초기화). clay/finish 활성 프레임은 `CLAY11_WAIVER`/`FINISH11_WAIVER`로 자체검사 완화(픽셀은 `smoke_stage11.sh`가 검증). 실측(2026-12-15, 메인 재검증): `smoke_stage11.sh` 6.68s(실행마다 변동; 이전 메인 회차 6.38s, 워커 회차 ~7s), 22프레임 2회 22/22 md5 일치(distinct 18), AA box diff ≤0.5/255, 1080p `aa=2`+`outline width=2`+shadow+bloom+clay/toon 2회 1920×1080 md5 일치(`1830b4d1da2478a91f75a713dd2a2b74`)·render_ms 195/194 avg 194(실행 변동; 이전 메인 회차 194/194, 워커 회차 191/193·195/196)·texture_bytes 24930304, 음성 18/18, `cargo test --release` 42/42, `BASELINE OK (4)`, 기존 스모크 13종 OK. 아직 미검증: 2D tri 외곽선, 1080p 초과 해상도 및 `aa` 3/4 조합, shadow+finish 조합의 타 해상도.
- 조명: 기본은 방향광 1개 + 앰비언트(그림자 맵 1장, 1024², PCF 3×3)만이고 다중 광원·CSM·SSAO 없음. Stage 9 `hw.kit.pbr` 옵트인 한계: 절차적 hemisphere IBL만 지원(텍스처/큐브맵 IBL 없음) · 추가광 최대 3개(`lights`)는 그림자 없음 · opt-in 그림자 캐스팅은 MASK만(`maskShadow`, BLEND 제외)이고 PCF 3×3·1024²·bias 유지 · `sortBlend`는 메시 단위 깊이 정렬(교차 삼각형 미정렬) · GGX roughness 최소 0.04 · 기본 BRDF는 Stage 7 legacy 근사 유지.
- 셀프체크 완화(문서·호스트 로그 명시): 블룸 프레임은 해석적 center 검사 waiver(`POSTFX_HDR_WAIVER`), 그림자 프레임은 center coverage 완화(`SHADOW_WAIVER`) — 픽셀 정확성은 `smoke_scenefinish.sh`가 검증한다.
- 2데몬: 같은 root·소켓은 기동 시 명시적으로 거부(`ROOT IN USE` / `SOCKET IN USE`, exit 2)하고, 다른 root+sock 2데몬 병행은 계약으로 md5 일치까지 검증(2026-12-14). 프로세스당 동시 렌더는 1.
- 회귀: 기존 4씬 PNG md5는 `stage3/baseline/manifest.json`에 고정, `bash stage3/regress.sh` → `BASELINE OK (4)`. MP4 md5는 같은 머신·ffmpeg 빌드에서만 게이트(다르면 경고).
- Rune `ui outline` 결과 카드: 위젯 카탈로그에 이미지·비디오가 없어 **경로+통계 카드**로 강등 확정 — `docs/research/rune-ui-outline.md`

## 문서

- 설계 정본: [`docs/design/webgpu-daemon-design.md`](docs/design/webgpu-daemon-design.md)
- 단계 검수: [`docs/review/`](docs/review/) ([`stage8.md`](docs/review/stage8.md) · [`stage7.md`](docs/review/stage7.md)) · 단계 설계: [`stage4-plan.md`](docs/design/stage4-plan.md) · [`stage5-plan.md`](docs/design/stage5-plan.md) · [`stage6-plan.md`](docs/design/stage6-plan.md) · [`stage7-plan.md`](docs/design/stage7-plan.md) · [`stage8-plan.md`](docs/design/stage8-plan.md) · [`stage9-plan.md`](docs/design/stage9-plan.md) · [`stage10-plan.md`](docs/design/stage10-plan.md)
- tear 통합: [`docs/research/tear-integration.md`](docs/research/tear-integration.md) · [계약 스위트](docs/research/tear/07-contract-suite.md)
- stage3 스모크·검증: [`stage3/README.md`](stage3/README.md) (kit/glTF/tear와 MCP E2E `smoke_mcp.sh`)

## 라이선스

[GPL-3.0-or-later](LICENSE) — Copyright (c) 2026 jeonghoheo. baku와 같은 방식(GPL-3.0-or-later)으로 공개한다. baku 코드는 참조·복사하지 않았다(클린룸) — `docs/research/baku-architecture-reverse.md`.

직접 의존: Psychoscript(MIT, © 2026 Anomaly)·Psychoscript-std(MIT)·wgpu(MIT/Apache-2.0)·pollster(MIT/Apache-2.0)·png(MIT/Apache-2.0)·jpeg-decoder(MIT/Apache-2.0)·serde/serde_json(MIT/Apache-2.0). 전문·고지: [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md), Khronos 샘플 자산(CC BY 4.0 © 2017 Cesium): [`stage3/assets/README.md`](stage3/assets/README.md).
