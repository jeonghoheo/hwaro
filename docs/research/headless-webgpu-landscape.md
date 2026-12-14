# headless WebGPU 지형 — 브라우저 밖에서 WebGPU로 프레임·영상 뽑기 (2026-12)

- 기준일: 2026-12-13 (모든 "확인" 값은 이 날 원문을 직접 열어 대조한 것)
- 대상 환경: 사용자 MacBook Air M1(Apple silicon, Metal) / "러스트로 쓸 수 있다면" 선호
- 조사 방법: Google AI 모드 1회 질의 → 신선도 게이트 탈락 → 기준일 주입 재질의 1회(총 2회). 재질의 결과이므로 **신선도 확정 불가**. 아래 값은 모두 AI 답변이 아니라 npm registry · GitHub API · 공식 문서 원문을 직접 fetch해 대조한 값이다. 대조 실패분은 절 끝에 `미확인`으로 남겼다.
- 판정·가격·채택 결정은 이 문서에 없다. 지형과 출처만 둔다.

---

## ① Node.js용 WebGPU 네이티브 바인딩 현황

2026-12 현재 Node.js 쪽은 **Dawn(Chromium의 C++ WebGPU 구현) 계열이 사실상 표준**이고, **wgpu-native C API 기반 JS 바인딩은 아카이브로 정리되는 흐름**이다.

| 패키지 | 최신 버전 / 발행 | 유지보수 | 성격 |
|---|---|---|---|
| `webgpu` ([registry](https://registry.npmjs.org/webgpu)) | 0.6.2 / 2026-10-02 | 활성 — [dawn-gpu/node-webgpu](https://github.com/dawn-gpu/node-webgpu) not archived, pushed 2026-10-02, ★122 | Dawn node plugin을 빌드해 npm에 배포. `create([...])`로 `backend` 지정(null/webgpu/d3d11/d3d12/metal/vulkan/opengl) ([README](https://raw.githubusercontent.com/dawn-gpu/node-webgpu/main/README.md)) |
| `webgpu-node` ([registry](https://registry.npmjs.org/webgpu-node)) | 0.2.0 / 2026-10-07 | 활성 — [monteslu/webgpu-node](https://github.com/monteslu/webgpu-node) pushed 2026-10-07, ★0 | native Dawn 기반 + `navigator.gpu`, canvas/`GPUCanvasContext`, SDL 창까지 제공(패키지 설명) |
| `@sylphx/webgpu` ([registry](https://registry.npmjs.org/@sylphx%2Fwebgpu)) | 1.0.5 / 최종 발행 2026-07-11 | **중단** — [SylphxAI/webgpu](https://github.com/SylphxAI/webgpu) archived=true, "Archived 2026-09-24 — no longer maintained; npm packages deprecated" | Rust/**wgpu** 기반 Node·Bun 바인딩이었던 것 |
| `bun-webgpu` ([registry](https://registry.npmjs.org/bun-webgpu)) | 0.1.7 / 2026-04-28 | 상태 미확인 — [kommander/bun-webgpu](https://github.com/kommander/bun-webgpu) (archived 여부 미확인) | Bun 런타임용 "Native WebGPU implementation"(패키지 설명). 백엔드 구현체(Dawn 여부) 미확인 |
| `vitest-environment-webgpu-node` ([registry](https://registry.npmjs.org/-/v1/search?text=webgpu%20node&size=25)) | 3.0.2 / 2026-11-06 | 활성 | "real headless WebGPU tests in Node (Dawn …)" — 테스트 러너용 환경. 헤드리스 렌더를 CI에 넣는 수요의 증거 |

- wgpu-native(C 쪽 원본) 최신 릴리스: **v29.0.1.1 / 2026-06-23** ([releases/latest](https://github.com/gfx-rs/wgpu-native/releases/latest)). 그 README의 바인딩 목록([README](https://raw.githubusercontent.com/gfx-rs/wgpu-native/trunk/README.md))에는 Rust/Python(pygfx/wgpu-py)/.NET/Crystal 등이 있고 **JS·Node 항목이 보이지 않았다**(2026-12-13 확인). 즉 "wgpu-native C API + JS 바인딩" 계열은 현재 사실상 비어 있고, 살아남은 JS 바인딩은 Dawn 계열이다.
- Rust 본체 `wgpu` 최신 릴리스: **v31.0.1 / 2026-12-05** ([releases/latest](https://github.com/gfx-rs/wgpu/releases/latest)). README: "pure-Rust graphics API… runs natively on Vulkan, Metal, D3D12, and OpenGL… serves as the core of the WebGPU integration in Firefox, Servo, and Deno" ([README](https://raw.githubusercontent.com/gfx-rs/wgpu/trunk/README.md)).
- M1 관점: 위 JS 바인딩 모두 macOS에서 Metal 백엔드를 쓸 수 있다(`webgpu`의 `backend=metal` 옵션은 README에 명시). 다만 `webgpu-node`는 ★0의 신생 패키지라 "유지보수 상태"를 별점·릴리스 주기로만 판단할 수 없다.
- **미확인**: 위 패키지들의 Metal 실측 성능, `bun-webgpu`의 내부 백엔드, `webgpu-node`의 실사용 사례.

---

## ② Deno의 WebGPU 지원 현황

**"불안정(unstable) 유지"가 현재 상태다. 제거된 상태도, 안정된 상태도 아니다.**

- 공식 문서 [WebGPU rendering | Deno Docs](https://docs.deno.com/runtime/desktop/webgpu/): "WebGPU is behind an unstable flag", `deno.json`에 `"unstable": ["webgpu"]`, raw 백엔드는 `{"desktop": {"backend": "raw"}}`로 선택. `Deno.BrowserWindow.getNativeWindow()`가 `Deno.UnsafeWindowSurface`를 돌려주고 거기서 `getContext("webgpu")` → `configure()`/`getCurrentTexture()`/`present()` 흐름이 동작한다. 문서 표기: "Available in Deno 2.9 / deno desktop … starting in Deno v2.9.0".
- 플래그 사전 [Unstable feature flags](https://docs.deno.com/runtime/reference/cli/unstable_flags/): `--unstable-webgpu` = "Enable the WebGPU API in the global scope, as in the browser". `deno.json`의 `unstable` 배열에는 `--unstable-` 접두사를 뺀 이름을 쓴다.
- 최신 릴리스: **Deno v2.9.9 / 2026-12-09** ([releases/latest](https://api.github.com/repos/denoland/deno/releases/latest)).
- 구조적으로 Deno의 WebGPU는 Rust `wgpu` 기반이다(wgpu README가 "the core of the WebGPU integration in … Deno"라고 명시).
- **미확인**: AI 모드 답변에 있던 "2026년 10월 Deno 프로젝트의 공식 개발 종료(1년 내 단계적 종료)" 주장 — 공식 원문을 찾지 못했다. 사실로 취급하지 말 것. 문서상 근거는 "여전히 unstable"뿐이다.
- **미확인**: `deno desktop` raw 백엔드가 headless(창 없이 오프스크린 텍스처)로도 쓰이는지. 문서 예제는 전부 창을 연다.

---

## ③ headless Chrome(puppeteer/playwright)에서 WebGPU 렌더 + 캡처

핵심은 **어떤 바이너리를 띄우느냐**로 GPU 경로가 갈린다는 점이다.

| 경로 | 바이너리 | GPU 동작 |
|---|---|---|
| Playwright 기본(headless) | 별도 `chromium headless shell` | Playwright 문서: "Playwright ships a regular Chromium build for headed operations and a separate chromium headless shell for headless mode", 그리고 "headless shell that is used in Playwright by default when running headless, so expect different behavior in some cases" ([playwright.dev/docs/browsers](https://playwright.dev/docs/browsers)). 설치 시 `--no-shell`로 헤드리스 셸 설치를 건너뛰고 일반 Chromium을 쓸 수 있다(같은 문서) |
| Chrome/Chromium 실 바이너리 + `--headless` | 일반 Chrome | [Chrome Headless mode 문서](https://developer.chrome.com/docs/chromium/headless)가 정본. 실행 형태는 `google-chrome --headless` / `open -a "Google Chrome" --args --headless`(같은 문서) |

- 소프트웨어 렌더의 실체: **SwiftShader = "a high-performance CPU-based implementation of the Vulkan 1.3 graphics API"**, 라이브러리는 Windows/Linux/macOS용으로 빌드 가능 ([google/swiftshader README](https://raw.githubusercontent.com/google/swiftshader/master/README.md)). 즉 "실 GPU(Metal) 대신 CPU" 경로는 SwiftShader(Vulkan ICD)를 통해 성립한다.
- 캡처 경로: 캔버스 픽셀은 `getCurrentTexture()` → `copyTextureToBuffer` → readback, 또는 DOM 캔버스면 `toDataURL`/`toBlob`, 또는 Playwright `page.screenshot()`/비디오 녹화. (WebGPU 텍스처는 캔버스 합성 이후에만 DOM 스크린샷에 잡히므로, 정확한 프레임이 필요하면 readback 쪽이 결정적이다 — 이 문장은 문서 대조 없이 일반 원리 서술이므로 **미확인**으로 취급할 것.)
- **미확인**: 헤드리스 셸에서 WebGPU가 실제로 Metal을 잡는지/ SwiftShader로 폴백하는지에 대한 **1차 문서**. AI 답변은 `--use-gl=angle --use-angle=swiftshader`, `--enable-unsafe-swiftshader` 플래그와 "Clearcote Labs 2026 가이드"를 근거로 들었지만, 그 글의 원문과 Chromium 공식 문서에서 해당 플래그 서술을 확인하지 못했다. M1에서 검증하려면 `chrome://gpu` 또는 `navigator.gpu.requestAdapter()`의 `adapter.info`를 출력해 백엔드를 직접 찍는 것이 가장 빠르다.

---

## ④ 순수 CPU WebGPU 구현(lavapipe·SwiftShader 등)과 용도

- **Mesa 26.3.0 / 2026-11-09**: "Mesa 26.3.0 implements the Vulkan 1.4 API" ([release notes](https://docs.mesa3d.org/relnotes/26.3.0.html)). 같은 릴리스 노트에 `lavapipe: …` 항목이 다수 등장한다(예: bindless sampler views, device memory 해제 수정 등) — Lavapipe이 계속 관리되는 Mesa의 Vulkan 소프트웨어 경로라는 증거.
- **LLVMpipe**: "software rasterizer that uses LLVM to do runtime code generation… multithreaded… up to 32 cores… **the fastest software rasterizer for Mesa**". 코드 생성 대상이 "**x86, x86-64, or ppc64le**"로 적혀 있다 ([docs.mesa3d.org/drivers/llvmpipe.html](https://docs.mesa3d.org/drivers/llvmpipe.html)). → **Apple silicon(arm64) 맥에서 CPU 경로를 계획한다면 이 서술은 그대로 적용되지 않는다.** 문서에 arm64 대상이 명시돼 있지 않다.
- **SwiftShader**: CPU Vulkan 1.3 구현, macOS 빌드 지원(위 ③ 출처와 동일).
- 용도: GPU 없는 CI/컨테이너에서의 스모크 테스트, 셰이더 정합성 검사, 결정적(deterministic) 프레임 비교. 반대로 "영상 뽑기" 같은 처리량 작업에는 부적합 — 이 판단은 문서가 아니라 용례 추론이므로 **미확인/의견**으로 둔다.
- **미확인**: "SwiftShader 대비 Lavapipe 최대 42% 빠름"(AI 답변의 벤치 주장, 원문 미대조), "Lavapipe Vulkan 1.3 적합성 인증 완료", "`VK_DRIVER_FILES`로 ICD를 지정하면 wgpu/Dawn이 코드 수정 없이 CPU로 돈다"는 절차 서술.

---

## ⑤ 기존 "서버사이드 WebGPU"·MCP 3D 데몬 사례 — 무엇을 베이스로 삼을지의 단서

- **blender-mcp** ([github.com/ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)): "Community plugin to control Blender 3D with any LLM of your choice. Not affiliated with the official Blender Foundation." — archived=false, pushed **2026-12-08**, ★**38,661**. 3D 데몬 + MCP 클라이언트 조합이 이미 대규모로 쓰인다는 가장 강한 신호.
- **rust-blender-mcp** ([npm @el4cteo/rust-blender-mcp](https://registry.npmjs.org/-/v1/search?text=blender%20mcp&size=10)): 0.5.5, "MCP server for Blender in Rust: 21 typed tools over a native bridge", **darwin-arm64 바이너리 제공**(0.5.0 / 2026-12-07, 나머지 플랫폼 0.5.5 / 2026-12-08). → "Rust로 쓰고 MCP로 노출"하는 형태의 실물 선례.
- **서버에서 WebGPU를 돌리는 실사용 선례**: `@micromodel/webgpu-node` 0.1.0 / 2026-11-20 "…on a server: WebGPU through Dawn (Vulkan, Metal, D3…)" ([npm search](https://registry.npmjs.org/-/v1/search?text=webgpu%20node&size=25)), `vitest-environment-webgpu-node` 3.0.2 / 2026-11-06(Dawn 기반 헤드리스 테스트). 즉 서버측 WebGPU는 **추론·테스트**에서 먼저 자리 잡았고, **프레임·영상 렌더** 용도는 아직 개별 구현 영역이다.
- **미확인**: 상용 렌더팜이 WebGPU를 채택한 구체 사례(공식 발표 원문 미확보). AI 답변의 "MCP 3D 파이프라인 상용화" 류 서술은 위 blender-mcp 규모 이상의 근거를 대지 못했다.

---

## 부록: M1 Air 기준으로 남는 갈림길 (사실만)

1. **Rust 선호 + Metal**: `wgpu` v31.0.1(순수 Rust, Metal 네이티브) — 프레임·영상 뽑기는 오프스크린 텍스처 + readback으로 창 없이 가능. MCP/데몬 노출은 ⑤의 rust-blender-mcp 형태를 참고.
2. **TypeScript/생태계 선호**: `webgpu`(Dawn node plugin, 0.6.2, 활성) — `backend=metal`. wgpu-native 계열 JS 바인딩(`@sylphx/webgpu`)은 아카이브됐으므로 후보에서 제외.
3. **브라우저 재사용**: Playwright/Chrome headless는 기본이 `headless shell`이고 실 Chrome 바이너리와 동작이 다르다(공식 문서 명시). WebGPU가 Metal을 잡는지 여부는 문서로 확정하지 못했고 **직접 `adapter.info`로 확인해야 한다**.
4. **CPU 경로**: lavapipe/SwiftShader는 존재하지만 llvmpipe 문서의 코드 생성 대상이 x86/x86-64/ppc64le이라 **arm64 맥 CPU 렌더는 문서 근거가 없다**.

## 출처 목록(모두 2026-12-13 직접 조회)

- npm registry: https://registry.npmjs.org/webgpu · https://registry.npmjs.org/webgpu-node · https://registry.npmjs.org/@sylphx%2Fwebgpu · https://registry.npmjs.org/bun-webgpu · https://registry.npmjs.org/-/v1/search?text=webgpu%20node&size=25
- GitHub: https://github.com/dawn-gpu/node-webgpu · https://github.com/monteslu/webgpu-node · https://github.com/SylphxAI/webgpu · https://github.com/gfx-rs/wgpu-native/releases/latest · https://github.com/gfx-rs/wgpu/releases/latest · https://github.com/ahujasid/blender-mcp · https://api.github.com/repos/denoland/deno/releases/latest
- 공식 문서: https://docs.deno.com/runtime/desktop/webgpu/ · https://docs.deno.com/runtime/reference/cli/unstable_flags/ · https://playwright.dev/docs/browsers · https://developer.chrome.com/docs/chromium/headless
- 렌더러 원문: https://docs.mesa3d.org/relnotes/26.3.0.html · https://docs.mesa3d.org/drivers/llvmpipe.html · https://raw.githubusercontent.com/google/swiftshader/master/README.md
