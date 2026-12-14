# hwaro (화로)

**에이전트가 쓴 JS 씬을 받아 Metal GPU로 렌더해 PNG 시퀀스·H.264 MP4로 돌려주는 헤드리스 WebGPU 렌더 데몬.**

Rust + [wgpu](https://wgpu.rs) + [Psychoscript](https://crates.io/crates/psychoscript)(confined JS VM) + MCP.
에이전트는 TypeScript 프로젝트를 세우지 않고 **씬 스크립트 한 장**만 던진다 — 데몬이 웜 상태로 GPU를 쥐고 있고, 잡 큐·세션·스냅샷·취소를 관리한다.

```
agent (OpenCode / Rune / any MCP client)
  │   MCP stdio (5 tools)        or        unix socket JSON-lines (7 ops)
  ▼
hwarod ── warm process, one wgpu device for its whole life
  ├─ job queue        one render at a time, texture budget 64 MiB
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

Stage 0–3 통과(2026-12-13) + Stage 4·5·6 증분 완료(2026-12-14, 검수 합격). **설계 §5 로드맵 전 단계 완료.**

| 단계 | 목표 | 결과 | 증거 |
|---|---|---|---|
| 0 | VM → wgpu → PNG 왕복 | 통과 | `CLEAR OK` / `TRI OK` / `PNG MATCH` |
| 1 | 지속 device, 결정적 120프레임 MP4 | 통과 | 3회 실행 산출물 바이트 동일, 552ms |
| 2 | 웜 데몬·잡 큐·복구·MCP | 통과 | 왕복 95–146ms, `kill -9` 복구 1.57s, smoke 17 PASS |
| 3 | **에이전트가 kit만으로 씬 완성** | 통과 | raw op 0건, 120프레임 62,990B, 픽셀 자체검증 |
| 4 | 회귀 게이트·텍스처 v2·2데몬 동시성 | 통과 | `BASELINE OK (4)` · `MULTITEX SMOKE OK` · `TEAR CONTRACT OK (7)` |
| 5 | 장면 완성도: 스페큘러·HDR 마감·그림자 (전부 옵트인) | 통과 | `SCENEFINISH SMOKE OK` (20프레임) · `BASELINE OK (4)` |
| 6 | glTF 실전 확장: 머티리얼·임베드 PNG 텍스처·노드 TRS 애니메이션 | 통과 | `GLTFEXT SMOKE OK` (17프레임) · `GLTFHARD SMOKE OK` (5프레임) · `GLTF SMOKE OK` · `BASELINE OK (4)` |

Stage 3 이후 증분: glTF(.glb) 로더 · 포스트FX(vignette/밝기/대비/채도) · 텍스처(PNG, **밉·sRGB·detail 옵트인**) · 조명(방향광+앰비언트) · 추형(box/sphere/plane) · tear 계약 7종(2데몬 동시성 포함) · **회귀 baseline**(`regress.sh`, 4씬 PNG md5 고정) · **스페큘러 하이라이트·HDR 노출/톤매핑/블룸·방향광 그림자**(Stage 5, 전부 옵트인) · **glTF 임베드 PNG baseColor 텍스처·sampler·노드 TRS 애니메이션(`model.pose`)**(Stage 6) · **Stage 6 하드닝**(Khronos `BoxTextured`/`BoxAnimated` 실렌더, glTF `*Mipmap*` sampler 렌더 프레임, 임베드 텍스처 예산 초과 런타임).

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
bash tear/run.sh        # 계약 7종(순서·결정론·파라미터·취소·스냅샷·동시성) → TEAR CONTRACT OK (7)
bash regress.sh         # 4씬 PNG md5 회귀 게이트(baseline 대조)  → BASELINE OK (4)
```

산출물은 `stage3/artifacts/<job>/`(MP4·PNG·`result.json`), 스모크별로는 `artifacts/gltf|gltfext|gltfhard|postfx|texlight/`에 보존된다. 스모크는 자기 디렉터리만 정리한다.

## MCP로 쓰기

```sh
opencode mcp add hwaro --global -- "$PWD/stage3/target/release/hwarod" mcp
```

| 도구 | 인자 | 반환 |
|---|---|---|
| `hwaro_render` | `script`, `seed?`, `frames?`(≤3600), `fps?`(≤120), `session?` | `{ok, job, session, status, frames, fps, seed, queue_depth, texture_bytes}` |
| `hwaro_status` | `job` | `queued\|running\|done\|failed`, 진행 프레임, 경과 |
| `hwaro_result` | `job` | MP4 경로(디스크 확인), 프레임 수, 바이트, wall time, PNG/JSON 경로 |
| `hwaro_snapshot` | `session`, `mode: save\|load` | 데이터 전용 스냅샷(코드+시드+파라미터) 저장·복원 |
| `hwaro_cancel` | `job` | 대기=즉시 종료, 실행 중=프레임 경계에서 정지·부분 산출물 폐기 |

소켓을 직접 쓸 때의 op: `create_session · submit · status · result · snapshot · cancel · shutdown` (줄 단위 JSON).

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
| 카메라·지오메트리 | `hw.kit.camera` · `hw.kit.mesh` · `hw.kit.primitives.{box,sphere,plane}` · `hw.kit.gltf` |
| 재질·조명 | `hw.kit.material({color, emissive, texture, detail, specular, shininess})` · `hw.kit.texture(path, {mip, srgb})` · `hw.kit.light({dir, color, intensity, ambient, shadow})` |
| 화면 | `hw.kit.postFX(cv, {vignette, brightness, contrast, saturation, exposure, tonemap, bloom, bloomThreshold})` — 기본값이면 원본 단일패스, HDR 옵트인은 Rgba16Float 경로 |
| 애니메이션 | `hw.kit.tween(state, {from, to, dur, ease, loop})` · `hw.kit.tick(t)` · 이징 12종 · `hw.kit.gltf(path)`의 `animations`·`duration`·`pose(t, anim?)` |

`tween`·`tick`·이징·추형은 **JS 프렐루드**(호스트 op 없음), 나머지는 호스트 op. 씬 JS는 ambient access가 없다 — 파일 접근도 `hw.kit.gltf`/`hw.kit.texture`의 경로 구속(상대 경로만, `..`·절대 경로 거부)을 통과해야 한다.

## 설계 결정 (요약)

- **결정론**: 같은 `script + seed + params` → 같은 산출물. 시퀀스 PNG md5·MP4 바이트까지 2회 렌더 대조로 검증한다.
- **옵트인**: 새 기능(밉·sRGB·detail·스페큘러·HDR 마감·그림자)은 명시할 때만 픽셀을 바꾼다. 기본 경로는 기존 4씬 baseline md5로 고정한다.
- **스냅샷은 데이터 전용**: 살아있는 VM 토큰·GPU 핸들은 저장하지 않는다. 세션 = 코드 + 시드 + 파라미터 → 재생·롤백 가능.
- **자원 중재**: 동시 렌더 1, 텍스처 예산 64MiB, 초과 잡은 명시적 `texture_budget_exceeded`로 거부.
- **취소**: 대기 잡은 즉시, 실행 중 잡은 프레임 경계에서. 부분 산출물은 남기지 않는다(`artifacts_removed` 로그).
- **검증은 tear**: `hwarod`를 자식 프로세스로 띄워 계약 7종을 반복 실행(`RUNS=n`). 반복 실행이 실제로 cancel 경합(TOCTOU)을 잡아내 수정으로 이어졌다 — `docs/research/tear/07-contract-suite.md`

## 저장소 구조

| 경로 | 내용 |
|---|---|
| `stage0/` | 스파이크: VM → wgpu → PNG 1장 |
| `stage1/` | 지속 device, 120프레임 MP4 파이프라인 |
| `stage2/` | 웜 데몬·잡 큐·스냅샷·MCP 5툴 (삼각형만) |
| `stage3/` | **현재 본선**: kit 층, glTF, postFX, 텍스처·조명, tear 스위트 |
| `docs/design/` | 정본 설계(§0–§10), 폐기된 대안 |
| `docs/research/` | baku 역설계, 헤드리스 WebGPU 지형, Psychoscript API, tear 통합 등 |
| `docs/review/` | 단계별 검수 기록 |

## 요구 사항

- macOS arm64 + Metal (개발·검증: MacBook Air M1 16GB). llvmpipe arm64가 없어 소프트웨어 폴백은 쓰지 않는다.
- Rust 2021 edition, `ffmpeg`(H.264 인코딩), 선택: `opencode`(MCP 등록), Node/Bun(tear 스위트).

## 알려진 한계 / 미검증

- 텍스처: 메시당 base 1장 + 선택적 `detail` 1장(uv×2 repeat). 밉·sRGB는 **옵트인**(`{mip:true}` / `{srgb:true}`, 조합 가능). 큐브맵·텍스처 배열·압축 포맷(KTX2/Basis) 미지원.
- glTF는 `.glb` 부분집합만: `baseColorFactor` · `baseColorTexture`(임베드 PNG만 — 팔레트 PNG 포함, `TEXCOORD_0`, sampler 랩/필터/밉, sRGB 업로드) · 노드 TRS 애니메이션(`translation`/`rotation`/`scale`, `LINEAR`/`STEP`/`CUBICSPLINE`, 균일 월드 스케일). Khronos `BoxTextured`(팔레트 PNG·minFilter 9986 밉)·`BoxAnimated`(무명 애니메이션) 2종 실렌더로 검증했다. 스킨·모프/weights·카메라·extensions·외부 URI·JPEG/WebP·alpha blend/mask·노멀/오클루전/발광/금속거칠기 텍스처·비균일 애니메이션 스케일은 명시적 에러로 거부. PBR 금속/거칠기 셰이딩은 없음(Lambert+Blinn-Phong 근사). 다른 외부 glTF 파일은 미검증.
- 조명은 방향광 1개 + 앰비언트(그림자 맵 1장, 1024²)만: 다중 광원·CSM·IBL/SSAO 없음.
- 셀프체크 완화(문서·호스트 로그 명시): 블룸 프레임은 해석적 center 검사 waiver(`POSTFX_HDR_WAIVER`), 그림자 프레임은 center coverage 완화(`SHADOW_WAIVER`) — 픽셀 정확성은 `smoke_scenefinish.sh`가 검증한다.
- 2데몬: 같은 root·소켓은 기동 시 명시적으로 거부(`ROOT IN USE` / `SOCKET IN USE`, exit 2)하고, 다른 root+sock 2데몬 병행은 계약으로 md5 일치까지 검증(2026-12-14). 프로세스당 동시 렌더는 1.
- 회귀: 기존 4씬 PNG md5는 `stage3/baseline/manifest.json`에 고정, `bash stage3/regress.sh` → `BASELINE OK (4)`. MP4 md5는 같은 머신·ffmpeg 빌드에서만 게이트(다르면 경고).
- Rune `ui outline` 결과 카드: 위젯 카탈로그에 이미지·비디오가 없어 **경로+통계 카드**로 강등 확정 — `docs/research/rune-ui-outline.md`

## 문서

- 설계 정본: [`docs/design/webgpu-daemon-design.md`](docs/design/webgpu-daemon-design.md)
- 단계 검수: [`docs/review/`](docs/review/) · 단계 설계: [`stage4-plan.md`](docs/design/stage4-plan.md) · [`stage5-plan.md`](docs/design/stage5-plan.md) · [`stage6-plan.md`](docs/design/stage6-plan.md)
- tear 통합: [`docs/research/tear-integration.md`](docs/research/tear-integration.md) · [계약 스위트](docs/research/tear/07-contract-suite.md)

## 라이선스

미정 — 공개 전에 결정한다. 의존: Psychoscript(MIT), wgpu(MIT/Apache-2.0), png(MIT/Apache-2.0).
