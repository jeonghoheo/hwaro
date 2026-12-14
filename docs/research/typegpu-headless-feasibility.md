# TypeGPU 헤드리스 실행 조건 조사 (feasibility)

- 기준일: **2026-12-13**
- 범위: TypeGPU를 브라우저(및 WebGPU 네이티브 컨텍스트) 밖에서 실행할 수 있는지 — 런타임 전제조건, 공식 문서의 서버·SSR 언급, WebGL 폴백 경로, WebGPU 구현체 주입점, 실제 사례, headless Chrome 제약.
- 방법: 1차 출처(저장소 원문 raw, 공식 문서 raw, GitHub 이슈/PR, npm 레지스트리) 직접 대조. 2차 블로그·요약글 인용 없음.
- 표기 규칙: 각 사실 끝에 `출처` + `기준일`. 두 출처를 조합해 내린 판단은 **추론**으로 명시하고 사실과 분리한다.

관련 버전: npm `typegpu` latest **0.12.12** (2026-11-26), npm `@typegpu/gl` **0.12.11** (2026-11-26).
출처: https://www.npmjs.com/package/typegpu · https://www.npmjs.com/package/@typegpu/gl (기준일 2026-12-13)

---

## ①TypeGPU 코어의 런타임 전제조건

TypeGPU 코어는 시작 시 **WebGPU 디바이스**를 요구하되, 그 디바이스를 **반드시 스스로 만들 필요는 없다**. 주입 지점이 공개 API로 열려 있다.

- `init()`는 `navigator.gpu`를 통해 어댑터/디바이스를 요청하는 경로다. 즉 `navigator.gpu`가 없는 환경에서는 이 경로가 성립하지 않는다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/packages/typegpu/src/core/root/init.ts (L396–419) (기준일 2026-12-13)
- `initFromDevice({ device })`로 **이미 만들어진 GPUDevice를 주입**해 루트를 초기화할 수 있다. 헤드리스에서 Node용 WebGPU 구현체(dawn.node 등)로 디바이스를 만들어 넘기는 경로가 여기에 해당한다.
  출처: 위와 동일 파일 `init.ts` (L396–419 영역의 `initFromDevice` 정의) (기준일 2026-12-13)
- 루트는 `root.device`로 디바이스를 외부에 노출한다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/packages/typegpu/src/core/root/init.ts (L749) (기준일 2026-12-13)
- `configureContext({ canvas })`의 `canvas`는 **선택적**이다. 캔버스 없이 디바이스/루트만으로 초기화하는 형태가 API상 허용된다는 뜻이며, 화면 출력이 필요 없는 오프스크린·서버 용도의 전제가 된다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/apps/typegpu-docs/src/content/docs/apis/roots.mdx (기준일 2026-12-13)

**노드 버전별 실패 지점(중요)**

- **Node > 20**: `navigator` 객체는 존재하지만 `.gpu`가 없다 → `navigator.gpu` 접근에서 실패.
- **Node ≤ 20**: `navigator` 자체가 없어 접근 시 throw.
  출처: https://github.com/software-mansion/TypeGPU/issues/1898 (기준일 2026-12-13)

**정리**: 코어가 요구하는 것은 "WebGPU 디바이스"이지 "브라우저"가 아니다. `navigator.gpu` 의존은 `init()` 편의 경로에 한정되고, `initFromDevice`가 우회로로 열려 있다. 단 이 우회로는 **디바이스를 공급해 줄 외부 WebGPU 구현체가 있어야** 성립한다(→ ⑤).

---

## ②공식 문서의 SSR·서버·Node 실행 관련 언급

공식 문서 **mdx 47개 전수 grep 결과, 서버에서 GPU를 실행하는 방법을 다룬 언급은 0건**이다. 즉 "서버/SSR에서 TypeGPU 렌더"는 공식 문서화된 경로가 아니다.

공식 문서에서 서버측(Node/Deno)이 등장하는 유일한 맥락은 **빌드타임 트랜스폼**이다.

- `unplugin-typegpu`의 `/node`, `/deno` 엔트리로 **동기 모듈훅(synchronous module hooks)** 을 사용하는 빌드 설정. 요구 런타임은 **Node.js 22.15+ / Deno 2.8+**. 이는 셰이더 코드 트랜스폼(빌드타임)이며 런타임 GPU 실행과 무관하다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/apps/typegpu-docs/src/content/docs/tooling/unplugin-typegpu.mdx (기준일 2026-12-13)
- SSR 관련 언급은 문서가 아니라 **`@typegpu/react` 이슈/테스트 앱**으로만 존재한다: 이슈 #2651, #1898, `apps/react-prerendering-test`.
  출처: https://github.com/software-mansion/TypeGPU/issues/2651 · https://github.com/software-mansion/TypeGPU/issues/1898 · https://github.com/software-mansion/TypeGPU/tree/main/apps/react-prerendering-test (기준일 2026-12-13)

**정리**: 문서가 보증하는 서버 사용은 "빌드타임 코드 생성"까지다. 프리렌더링/SSR에서 GPU를 실제로 돌리는 것은 문서화되지 않았고, React 프리렌더링 테스트 앱과 이슈로만 흔적이 있다.

---

## ③@typegpu/gl(WebGL 폴백)의 구동 조건과 headless-gl 조합 가능성

`@typegpu/gl`은 WebGPU가 없는 환경에서 WebGL2로 TypeGPU를 돌리는 폴백이지만, **요구 조건이 브라우저 전용 객체에 묶여 있다**.

- API: `initWithGLFallback()`, `initWithGL({ gl })` — 기존 WebGL 컨텍스트를 주입하는 형태를 제공한다.
- 필수 조건 3종: **OffscreenCanvas + WebGL 2 + `bitmaprenderer`**. `gl`은 **OffscreenCanvas가 소유한 컨텍스트**여야 한다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/apps/typegpu-docs/src/content/docs/ecosystem/typegpu-gl/index.mdx (기준일 2026-12-13)
- npm `@typegpu/gl` 0.12.11 (2026-11-26) 배포 확인.
  출처: https://www.npmjs.com/package/@typegpu/gl (기준일 2026-12-13)

### 추가 확인 (a) — headless-gl의 WebGL 버전 지원: **성공**

- `gl`은 Node.js에서 창 없이 WebGL 컨텍스트를 만든다. **WebGL 1과 WebGL 2를 모두 지원**한다.
  > "`gl` lets you create a WebGL context in Node.js without making a window or loading a full browser environment." / "**WebGL 1 and WebGL 2**, with most of their extensions"
- WebGL2 컨텍스트 생성 경로가 명시되어 있다: `createGL(64, 64, {}, { contextType: 'webgl2' })`, `canvas.getContext('webgl2', ...)`. 반환 타입은 `WebGL2RenderingContext`.
- 렌더링 백엔드는 **ANGLE**. macOS는 Metal, Windows는 D3D11, Linux는 X 서버가 있으면 OpenGL, 없으면 **CPU의 SwiftShader**.
- 한계: "Every WebGL2 method is implemented, and Khronos's WebGL 2 conformance tests run in CI, **but not all of them pass yet.**" — WebGL2 구현이 완전 통과 상태는 아니다.
- 캔버스는 자체 `HeadlessCanvas`(`createCanvas`)이며, "As on an `OffscreenCanvas`, `width` and `height` are required"라고 **OffscreenCanvas와 유사**하다고만 서술한다. 즉 OffscreenCanvas 인스턴스가 아니다.
- macOS/Windows 빌드에는 SwiftShader가 기본 포함되지 않고, Electron 43.8.6의 `libvk_swiftshader`/`vk_swiftshader_icd.json`을 `build/Release`에 복사해 넣어야 CPU 백엔드를 쓸 수 있다.
  출처: https://raw.githubusercontent.com/stackgl/headless-gl/master/README.md (L6–12, L75, L100–102, L130–142, L255–265, L313) (기준일 2026-12-13)

### 조합 판정

- **WebGL 2 요구 조건**: headless-gl이 충족한다(위 (a)).
- **OffscreenCanvas 소유 컨텍스트 요구 조건**: headless-gl은 `HeadlessCanvas`를 제공하며 그것이 OffscreenCanvas는 아니다. Node에는 `OffscreenCanvas`/`bitmaprenderer` 전역이 기본 제공되지 않는다.
- **추론**: `@typegpu/gl`을 headless-gl에 그대로 물리는 조합은 **전제조건(OffscreenCanvas 소유 컨텍스트 + bitmaprenderer) 미충족으로 성립하지 않는다**. 이를 가능하게 하려면 OffscreenCanvas를 흉내내는 심(shim)을 직접 씌워 `initWithGL({ gl })`에 넘기는 별도 작업이 필요하며, 그 성공 여부는 **검증되지 않았다**(→ 미확인 목록).
- 위 판정 중 "WebGL2 지원"은 1차 출처 대조 사실이고, "조합 불가"는 두 출처를 결합한 추론이다.

---

## ④WebGPU 구현체 주입·선택 확장점

TypeGPU는 WebGPU 구현체를 **하드코딩하지 않고 교체 가능한 지점**을 남겨 둔다.

- `initFromDevice({ device })` — 외부에서 만든 `GPUDevice`를 그대로 주입. 임의의 WebGPU 구현체(dawn.node, 브라우저, Deno의 `navigator.gpu` 등)를 꽂는 공식 통로다.
- `root.device` — 초기화된 디바이스를 다시 꺼내 다른 코드에 넘길 수 있다.
- `configureContext({ canvas })` — 캔버스가 선택적이므로, 출력 표면을 붙이지 않고 디바이스만으로 동작하는 구성이 가능하다.
- `resolve`(`tgpu.resolve`) — WGSL 코드 생성 경로는 **디바이스 없이** 동작한다. 헤드리스에서 "셰이더 문자열만 뽑는" 용도는 WebGPU 자체가 불필요하다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/apps/bun-example/index.ts (기준일 2026-12-13)
- (`init.ts` / `roots.mdx` 출처는 ①과 동일: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/packages/typegpu/src/core/root/init.ts · https://raw.githubusercontent.com/software-mansion/TypeGPU/main/apps/typegpu-docs/src/content/docs/apis/roots.mdx, 기준일 2026-12-13)

**정리**: 확장점은 "디바이스 주입" 하나로 수렴한다. 즉 헤드리스 실행 가능성은 TypeGPU가 아니라 **공급할 WebGPU 구현체가 결정**한다.

---

## ⑤브라우저 밖 실행 실제 사례·이슈

### (1) Node 실증 — TypeGPU 자체 CI

TypeGPU 자체 테스트가 **Node에서 실기기 GPU 실행**을 한다.

- 구성: npm `webgpu` **0.6.2** ("WebGPU for node", 즉 **dawn.node**) + **Lavapipe(llvmpipe)** 소프트웨어 Vulkan 드라이버, **Node 24**.
- 주의: 이 워크플로는 **`workflow_dispatch` 수동 트리거**이며 **필수 체크가 아니다**. 즉 회귀 시 자동으로 막히지 않는 경로다.
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/.github/workflows/test-gpu.yml · https://raw.githubusercontent.com/software-mansion/TypeGPU/main/packages/typegpu-testing-utility/src/gpu.ts (기준일 2026-12-13)

이는 "TypeGPU가 노드에서 돈다"는 **1차 증거**다. 단 성립 조건은 dawn.node + Lavapipe라는 **외부 스택**이며, TypeGPU만으로 되는 것이 아니다.

### (2) Bun — 코드 생성만, 디바이스 없음

- `apps/bun-example`은 **디바이스 없이 `tgpu.resolve`만** 수행한다. 즉 Bunny/Node에서 TypeGPU를 쓰는 공식 예제는 "WGSL 코드 생성" 경로이며, GPU 실행 경로가 아니다. (코드 생성은 WebGPU 불필요 — ④와 일치)
  출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/apps/bun-example/index.ts (기준일 2026-12-13)

### (3) headless Chrome — 진행 중인 PR

- PR **#3558** (open, 2026-12-11): "Load TypeGPU in headless Chrome without a bundler" — 번들러 없이 headless Chrome에서 TypeGPU를 로드하는 작업이 **아직 열려 있다**. 즉 headless Chrome 경로는 머지된 공식 지원이 아니다.
  출처: https://github.com/software-mansion/TypeGPU/pull/3558 (기준일 2026-12-13)

### (4) SSR/프리렌더링

- `@typegpu/react` 프리렌더링 테스트 앱(`apps/react-prerendering-test`)과 이슈 #2651, #1898로만 존재. 공식 문서 경로 아님(→ ②).
  출처: https://github.com/software-mansion/TypeGPU/issues/2651 · https://github.com/software-mansion/TypeGPU/issues/1898 (기준일 2026-12-13)

---

## ⑥headless Chrome 환경 제약(SwiftShader)

- headless Chrome에서 WebGPU를 쓰는 경로는 **PR #3558이 open 상태**로, 공식 문서화된 안정 경로가 아니다(→ ⑤-3).
  출처: https://github.com/software-mansion/TypeGPU/pull/3558 (기준일 2026-12-13)
- 추가 확인 (b) — headless Chrome 공식 문서 조회: **페이지 수신 성공(HTTP 200)**. 다만 해당 문서는 `--headless` 플래그 사용법(Linux/macOS/Windows, Puppeteer `--headless` 인자)만 다루며, **WebGPU·SwiftShader·GPU 관련 실행 플래그 언급은 0건**이었다. 따라서 "headless Chrome에서 WebGPU를 켜는 플래그"는 이 문서로 확인되지 않는다.
  출처: https://developer.chrome.com/docs/chromium/headless (기준일 2026-12-13, 조회 결과 200 / WebGPU 언급 0건)
- **추론(미검증)**: headless Chrome의 GPU 부재 시 소프트웨어 렌더링(SwiftShader) 경로가 WebGPU까지 커버하는지는 위 두 출처로 확정할 수 없다. WebGL에 대해서는 headless-gl 문서가 SwiftShader를 CPU 백엔드로 명시하지만, 이는 Chrome의 headless GPU 스택과 동일 구성이라는 근거가 없다.

---

## 미확인 목록

아래는 이번 조사에서 **1차 출처로 확정하지 못한** 항목이다. 추측으로 채우지 않았다.

1. **headless-gl + `@typegpu/gl` 실제 구동 여부** — OffscreenCanvas/bitmaprenderer 심(shim)을 씌워 `initWithGL({ gl })`에 넘겼을 때 동작하는지. ③의 "조합 불가"는 전제조건 미충족에 근거한 추론이며 실행 검증 없음.
2. **headless Chrome에서 WebGPU를 활성화하는 정확한 플래그** — https://developer.chrome.com/docs/chromium/headless 는 200으로 수신했으나 WebGPU 관련 내용 0건. 별도 문서/플래그 목록 대조 필요.
3. **headless Chrome의 WebGPU가 SwiftShader로 폴백되는지** — ⑥ 참조. 근거 없음.
4. **Node에서 `webgpu`(dawn.node) 0.6.2 + Lavapipe 조합의 재현성** — CI 워크플로가 `workflow_dispatch` 수동이고 필수 체크가 아니므로, 이 조합이 현재 시점에서도 그대로 성립하는지 로컬 실행으로 확인하지 않았다. Node 24 외 버전, macOS arm64에서의 동작도 미확인.
5. **`@typegpu/gl`의 비브라우저 지원 의도** — 문서에 OffscreenCanvas 필수라는 조건만 있고, Node 지원 여부를 명시한 문장은 확인하지 못했다(문서 내 명시 부재).
6. **SSR/프리렌더링의 실제 처리 방식** — `apps/react-prerendering-test`가 GPU를 실제로 호출하는지, 아니면 렌더를 건너뛰는지 코드 대조 미실시.

---

## 요약 판정

| 경로 | 성립 조건 | 상태 |
| --- | --- | --- |
| Node + dawn.node(`webgpu` 0.6.2) + Lavapipe → `initFromDevice` | 외부 WebGPU 구현체 필수, Node 24 | **실증 있음**(자체 CI, 수동 트리거) |
| Bun/Node에서 `tgpu.resolve`만 | WebGPU 불필요 | **실증 있음**(공식 예제) |
| `@typegpu/gl` + headless-gl | OffscreenCanvas + bitmaprenderer 미충족 | **추론상 불가**, 미검증 |
| headless Chrome | PR #3558 open | **미완성**, WebGPU 플래그 미확인 |
| SSR/서버 렌더 | 공식 문서 언급 0건 | **문서화되지 않음** |

**결론**: TypeGPU의 헤드리스 실행은 "코드 생성"과 "디바이스 주입" 두 축으로 갈린다. 전자는 지금도 브라우저 없이 동작하고, 후자는 **외부 WebGPU 구현체(dawn.node 등)를 공급할 수 있는지**에 전적으로 달려 있다. WebGL 폴백은 OffscreenCanvas 전제 때문에 Node에서 바로 쓰이지 않는다. 이 결론 중 실행 검증이 없는 항목은 위 미확인 목록에 남겼다.
