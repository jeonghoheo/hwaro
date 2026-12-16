# TypeGPU / TypeGPU Kit 필요성 점검 (2026-12-15)

- 기준일: **2026-12-15** (모든 URL 이 날짜에 조회)
- 조사 질문(1문장): **"TypeGPU Kit(docs.swmansion.com/typegpu-kit)은 무엇이고, TypeGPU 최신 상황에서 헤드리스 Rust wgpu 데몬(hwaro)에 TypeGPU/typegpu-kit을 렌더러로 쓸 필요나 변경점이 있는가?"**
- 방법: `ai-mode-research` 스킬로 Google AI 모드 질의(1차 → 신선도 게이트 탈락 → 기준일 주입 1회 재질의, 총 2회). 재질의 결과는 순환 검증이라 **신선도 확정 불가**로 표기. AI 답변은 2차 자료로만 취급하고, 아래 사실은 공식 문서 원문(`.md`), npm 레지스트리, GitHub API 원문으로 직접 대조했다.
- 표기: 각 사실 끝에 출처 URL + 기준일. 출처를 조합한 판단은 **추론**, 확정 못 한 것은 **미확인**으로 분리.

---

## 1. TypeGPU Kit은 무엇인가

- **정식 명칭/사이트**: TypeGPU Kit, 공식 문서 https://docs.swmansion.com/typegpu-kit/ (Software Mansion). npm 패키지명 **`@typegpu/kit`**, latest **0.1.3** (2026-12-04T16:30Z 배포), MIT, 저장소 `software-mansion/typegpu-kit` (2026-11-19 생성, 2026-12-13T01:06Z 마지막 push).
  출처: https://registry.npmjs.org/@typegpu%2Fkit · https://api.github.com/repos/software-mansion/typegpu-kit (기준일 2026-12-15)
- **무엇인지(공식 요약)**: "Building blocks for TypeGPU. Interchangeable by design." / npm 설명 "GPU modules on TypeGPU for lit 3D scenes, post-processing, particles, text, glTF models and simulations, on the web and React Native."
  출처: https://docs.swmansion.com/typegpu-kit/index.md · https://registry.npmjs.org/@typegpu%2Fkit/latest (기준일 2026-12-15)
- **TypeGPU 기반 여부**: TypeGPU 위에 얹는 모듈 모음. peerDependency `typegpu: ^0.12.11` (현재 latest 0.12.12가 범위 충족). 런타임 dependency는 `wgpu-matrix: ^3.4.2` 1개.
  출처: https://registry.npmjs.org/@typegpu%2Fkit/latest (기준일 2026-12-15)
- **아키텍처(소유권)**: "Each module borrows your root and records into the passes you give it. You own the loop, frame and canvas." / "No module submits during a frame." — 씬그래프 프레임워크가 아니라, `create(root, options)` 팩토리가 핸들(리소스·record 메서드·destroy)을 돌려주고 사용자의 프레임/패스에 기록하는 모듈 규약(7 rules).
  출처: https://docs.swmansion.com/typegpu-kit/concepts/how-the-kit-works.md · https://docs.swmansion.com/typegpu-kit/index.md (기준일 2026-12-15)
- **React/UI 컴포넌트인지**: 아니다. `react`는 **optional peerDependency**(React Native용 선택 통합)이고, README는 "The web entries need neither tsover nor React."라고 명시. UI 컴포넌트 라이브러리가 아니라 GPU 모듈(렌더/포스트/파티클/텍스트/glTF/시뮬레이션) 모음이다.
  출처: https://raw.githubusercontent.com/software-mansion/typegpu-kit/main/README.md · https://registry.npmjs.org/@typegpu%2Fkit/latest (`peerDependenciesMeta.react.optional: true`) (기준일 2026-12-15)
- **플랫폼**: 문서 대상은 Browser(Chrome/Edge/Safari/Firefox WebGPU) + React Native(iOS/Android, react-native-webgpu). Node는 런타임 지원 플랫폼이 아니라 아래 2절의 **테스트 도구**에서만 등장.
  출처: https://docs.swmansion.com/typegpu-kit/platforms.md (기준일 2026-12-15)
- **모듈 범위(예시)**: `frames`, `targets`, `passes`, `cameras`, `lighting`, `bloom/finish/post`, `particles`, `text`, `gltf`, `skins`, `picking`, `readback`, `coroutines`, `workgroup` 등 60여 서브패스 export.
  출처: https://registry.npmjs.org/@typegpu%2Fkit/latest · https://docs.swmansion.com/typegpu-kit/modules.md (기준일 2026-12-15)
- **공개 시점(AI 답변 "2026년 11월 말" 대조)**: npm `@typegpu/kit` 최초 버전 0.0.0은 **2026-10-19**, 저장소 생성 2026-11-19, 0.1.0은 2026-11-23, 0.1.3은 2026-12-04. "11월 말"은 부정확하고 10월부터 레지스트리에 존재했다.
  출처: https://registry.npmjs.org/@typegpu%2Fkit (`time` 필드) · https://api.github.com/repos/software-mansion/typegpu-kit (기준일 2026-12-15)

## 2. TypeGPU 최신 버전·compute·헤드리스, 2026-12-13 조사 이후 변경점

- **패키지 버전(변경 없음)**: npm `typegpu` latest **0.12.12** (2026-11-26 배포), `@typegpu/gl` latest **0.12.11** (2026-11-23). 2026-12-13 조사 이후 새 릴리스 없음(최신 GitHub release v0.12.12, 2026-11-26).
  출처: https://registry.npmjs.org/typegpu · https://registry.npmjs.org/@typegpu%2Fgl/latest · https://api.github.com/repos/software-mansion/TypeGPU/releases (기준일 2026-12-15)
- **compute shader 지원(공식)**: `tgpu.computeFn({ in, workgroupSize })`로 `TgpuComputeFn`(workgroup_size 1~3차원) 정의, `root.createGuardedComputePipeline()` + `dispatchThreads()` 간단 경로, compute pass/파이프라인 API(`TgpuComputePipeline`, `TgpuComputePass`). 키트에는 workgroup reduce/scan, radix sort, live list 같은 GPU 데이터 모듈도 포함.
  출처: https://docs.swmansion.com/TypeGPU/apis/functions.md · https://docs.swmansion.com/TypeGPU/fundamentals/compute-shaders/ · https://docs.swmansion.com/typegpu-kit/modules.md (기준일 2026-12-15)
- **헤드리스 실행 경로(공식 문서)**: `tgpu.init()`는 `navigator.gpu` 기반이고, 이미 만든 디바이스를 주입하는 `tgpu.initFromDevice({ device })`, `root.device`, `root.configureContext({ canvas })`를 공식 Roots 문서가 명시. 즉 확장점은 "GPUDevice 주입"이며 공급할 WebGPU 구현체가 관건(2026-12-13 조사 결론과 동일).
  출처: https://docs.swmansion.com/TypeGPU/apis/roots.md (기준일 2026-12-15)
- **키트의 Node + dawn.node 경로(테스트 한정)**: `@typegpu/kit/testing/dawn`의 `gpuRoot()`로 dawn.node에서 테스트 실행(optional peer `webgpu: ^0.6.2`, `vitest`), `recordingRoot()`는 GPU 없이 Node에서 WGSL/명령 기록만 검증, `dawn: ['backend=null']`로 GPU 없는 CI 검증. "Node and dawn.node have no `createImageBitmap`" 같은 제약도 명시. **렌더 데몬 런타임이 아니라 테스트 도구**다.
  출처: https://docs.swmansion.com/typegpu-kit/kit/testing.md (기준일 2026-12-15)
- **headless 관련 변경(2026-12-13 이후)**:
  - PR **#3558** "test: Load TypeGPU in headless Chrome without a bundler" — **open 유지** (생성 2026-12-11, 최종 갱신 2026-12-11).
    출처: https://api.github.com/repos/software-mansion/TypeGPU/pulls/3558 · https://github.com/software-mansion/TypeGPU/pull/3558 (기준일 2026-12-15)
  - issue **#1898** "docs: Figure out what behavior we want for isGPUSupported for SSR" — **closed** (2026-12-04 갱신). 이전 문서가 인용한 이슈 상태가 바뀜.
    출처: https://api.github.com/repos/software-mansion/TypeGPU/issues/1898 (기준일 2026-12-15)
  - issue **#2651** "fix(@typegpu/react): Better SSR handling" — closed (2026-06-25 갱신).
    출처: https://api.github.com/repos/software-mansion/TypeGPU/issues/2651 (기준일 2026-12-15)
  - GitHub 이슈 검색(headless / node.js / dawn, updated:>2026-12-13) 결과 **0건**. 최신 커밋(2026-12-14)은 GLSL entry function, `@typegpu/geometry` 3D mesh endpoint 등이며 headless 관련 변경 없음.
    출처: https://api.github.com/search/issues?q=repo:software-mansion/TypeGPU+headless+updated:%3E2026-12-13 · https://api.github.com/repos/software-mansion/TypeGPU/commits (기준일 2026-12-15)
- **키트 활동**: 최신 커밋 2026-12-13 (device limits/GPU timestamp fallback, TAA, frames readback 등). 2026-12-13 이후 새 커밋/릴리스는 이번 조회에서 확인되지 않음.
  출처: https://api.github.com/repos/software-mansion/typegpu-kit/commits (기준일 2026-12-15)

## 3. hwaro(Rust wgpu 헤드리스 데몬)와의 관계 — **전부 추론**

- **(a) 대체 가능한가 — 추론: 사실상 불가/부적합.** TypeGPU는 JS/TS 라이브러리("A thin layer between JS and WebGPU/WGSL")이고 키트는 TS GPU 모듈이다. Rust wgpu 데몬을 TypeGPU로 렌더링하려면 데몬 자체를 Node/TS + dawn.node로 다시 쓰거나(2026-12-13 폐기한 안B 경로) 프로세스 경계를 새로 만들어야 한다. 공식 headless 런타임 경로는 없고 Node+dawn.node는 테스트 도구다. 현재 hwaro Stage 0~9가 Rust로 동작하므로 대체 근거 없음.
  출처: https://registry.npmjs.org/typegpu/latest (description) · https://docs.swmansion.com/typegpu-kit/kit/testing.md · 로컬 정본 `docs/research/typegpu-headless-feasibility.md`(2026-12-13) (기준일 2026-12-15)
- **(b) 추가 이점 — 추론: 낮음.** compute/렌더/포스트/파티클 기능은 TypeGPU/Kit 고유 영역이 아니라 Rust wgpu로 이미 작성 가능한 영역이고, TypeGPU TypeScript/컴포넌트 트리를 Rust wgpu 파이프라인으로 가져오는 공식 브리지는 이번에 확인한 문서에 없다. (문서의 상호운용은 WebGPU Interoperability, WESL Interoperability, wgpu-matrix이며 Rust wgpu 바인딩 아님.)
  출처: https://docs.swmansion.com/TypeGPU/ · https://docs.swmansion.com/typegpu-kit/modules.md (기준일 2026-12-15)
- **(c) 마이그레이션 비용/단점 — 추론: 큼.** 전체 GPU 레이어를 TS로 재작성, 빌드 타임 `unplugin-typegpu`(+선택 tsover) 필요, Node 실행 시 `webgpu`(dawn.node) 0.6.2 별도 설치, 키트 0.1.x는 minor마다 계약 변경이 문서화됨(0.x, API 변동). 반대로 Rust 유지 시 비용 0.
  출처: https://docs.swmansion.com/typegpu-kit/getting-started.md · https://docs.swmansion.com/typegpu-kit/getting-started.md (Coding agents/Versions 절) · https://registry.npmjs.org/@typegpu%2Fkit/latest (기준일 2026-12-15)

## 4. 에이전트용 씬 저작 파이프라인에 쓸모 있는 좁은 용도 — **추론**

1. **에이전트 스킬/문서 배포 패턴**: 키트는 `skills/typegpu-kit/SKILL.md`와 버전 일치 `.md` 문서(`docs/`, 사이트 `.md`, `llms.txt`), `npm create @typegpu/kit` 시 `AGENTS.md` 생성을 제공. TypeGPU 본체도 `node_modules/typegpu/skills/typegpu/SKILL.md`와 `AGENTS.md` 규칙 블록, 버전 일치 `.d.ts`를 강조. → hwaro가 "에이전트가 읽는 버전 일치 스킬 + 기계가 읽는 .md 문서"를 설계할 때 **형식 참고** 가능.
   출처: https://docs.swmansion.com/typegpu-kit/getting-started.md (Coding agents 절) · https://docs.swmansion.com/TypeGPU/tooling/ai-tools.md (기준일 2026-12-15)
2. **모듈 계약 설계**: "root를 빌리고 패스/인코더에 기록, 제출하지 않음, destroy는 자기 소유만 해제, 파이프라인 1개당 인스턴스 1개" 규약과 `create(root, options)` 팩토리 패턴은 씬 저작/렌더 파이프라인 API 설계 참고가 된다.
   출처: https://docs.swmansion.com/typegpu-kit/concepts/how-the-kit-works.md · https://docs.swmansion.com/typegpu-kit/modules.md (기준일 2026-12-15)
3. **GPU 없는 레코딩 테스트 + dawn.node 검증 분리**: `recordingRoot()`(GPU 없음) / `gpuRoot()`(dawn.node, null backend 존재) 2단 검증 패턴은 hwaro 테스트 전략 참고 가능.
   출처: https://docs.swmansion.com/typegpu-kit/kit/testing.md (기준일 2026-12-15)
4. 다만 위는 **참고 아이디어**이며 `@typegpu/kit`/`typegpu`를 의존성으로 추가할 이유는 아니다(TS/WebGPU 전용, Rust 데몬과 런타임 불일치).

## 미확인

1. **AI 모드 답변의 신선도** — 1차 게이트 탈락 후 기준일 주입 재질의(총 2회) → 규칙상 `신선도 확정 불가`. 답변은 "TypeGPU 기반 모듈형 WebGPU 3D 그래픽·시뮬레이션 블록 라이브러리, 2026년 11월 말 공개"였고, 공식 원문 대조로 각각 확인/정정(공개 시점은 2026-10부터).
2. **Node + dawn.node(`webgpu` 0.6.2) 상시 헤드리스 렌더 데몬 지원/성능** — macOS Apple Silicon(arm64)에서의 Metal 동작·성능·메모리 수치는 1차 출처에서 확인 못 함(이번 조사는 문서/레지스트리 대조만, 실행 검증 없음).
3. **TypeGPU 공식 문서 전체의 "Node/headless 런타임 가이드 부재" 재확인** — 2026-12-13 전수 grep 결론을 그대로 인용했고, 2026-12-15에 751개 문서 URL 전수를 재조회하지는 않음(확인한 페이지: roots, functions, compute-shaders, ai-tools, kit 문서군).
4. **`@typegpu/kit` 0.1.3의 실전 안정성/브레이킹 빈도** — 문서에 "minor release can change"라고만 명시, 실제 사용 데이터 없음.
5. **"typegpu-kit 공개 2026년 11월 말"** — npm 0.0.0 2026-10-19·저장소 2026-11-19로 반증. 공식 발표문(블로그/보도자료) 날짜는 확인하지 않음.

---

**결론: 우리 파이프라인에 TypeGPU/typegpu-kit은 필요 없다.** hwaro는 2026-12-13 결정대로 Rust wgpu + Psychoscript(안D)를 유지한다. 2026-12-15 기준 TypeGPU는 0.12.12 그대로이고 headless 경로(PR #3558 open, Node+dawn.node는 테스트 도구)에 바뀐 성공 경로가 없으며, TypeGPU Kit은 TypeGPU 기반 TS/웹·React Native용 3D GPU 모듈 모음(0.1.3)으로 Rust wgpu 데몬의 렌더러 대체나 추가 의존성 근거가 없다. 참고 가치만 있는 것: 에이전트 스킬/버전 일치 문서 배포 패턴, 모듈 계약 설계, GPU 없는 레코딩 + dawn.node 검증 분리.
