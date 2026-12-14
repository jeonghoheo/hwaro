# Blender 없이 브라우저에서 3D/모션 파이프라인 구성 — TypeGPU + GSAP + 수학 라이브러리

- **기준일(전 항목 공통): 2026-12-12** (이 날짜에 npm registry·공식 문서를 직접 열어 대조)
- 조사 방법: Google AI 모드(`udm=50`) **1회 질의** → 신선도 게이트 **탈락** → 스탬프 재질의 1회(규칙상 결과는 **신선도 확정 불가**)
- 검증 원칙: AI 모드 답변은 **2차 자료**다. 아래 본문에서 ✅ = 공식 원문/패키지 레지스트리로 대조 완료, ⚠️ = 원문 대조 실패(**미확인**)
- 관련: 원래 후보였던 baku(헤드리스 Blender)는 로컬 Blender 실행 불가로 제외. 이 문서는 대체 스택의 **사실 확인**만 하고 채택 결정은 하지 않는다.

---

## ① GSAP의 3D 지원 범위와 렌더러 연동 방식

**결론: GSAP은 3D 렌더러가 아니다. "임의의 JS 객체 숫자 속성을 프레임마다 보간하는 property setter"이고, 3D는 three.js/R3F가 그린다.**

- ✅ GSAP 공식 문서는 Tween을 "high-performance property setter"로 정의한다. targets(애니메이션할 객체)와 속성을 받아 재생 헤드 위치마다 값을 계산해 대입한다. → DOM·CSS 전용이 아니므로 `mesh.position`, `material.uniforms.uTime` 같은 임의 객체 속성도 그대로 타겟이 된다.
  - 출처: https://gsap.com/docs/v3/GSAP/ (조회 2026-12-12)
- ✅ GSAP 공식 React 문서가 3D/WebGL을 명시적 사용처로 나열한다: "You can reach for GSAP to animate everything from simple DOM transitions to SVG, **three.js, canvas or WebGL**". 프레임워크 비종속(framework-agnostic)을 전면에 내세운다.
  - 출처: https://gsap.com/resources/React/ (조회 2026-12-12)
- ✅ React 쪽 표준 연동은 `@gsap/react`의 `useGSAP()` 훅이다(같은 공식 문서에 "useGSAP() Hook" 절). 패키지 실체 확인: `@gsap/react@2.1.2`, 타입 `./types/index.d.ts` 내장.
  - 출처: https://registry.npmjs.org/@gsap/react/latest (조회 2026-12-12)
- ✅ GSAP 본체 최신: `gsap@3.15.1` (2026-11-04 게시), 타입 `types/index.d.ts` 내장, 런타임 의존성 0.
  - 출처: https://registry.npmjs.org/gsap (조회 2026-12-12)
- ⚠️ **미확인**: "vanilla three.js에서는 렌더 루프(rAF/`setAnimationLoop`)가 그리고 GSAP ticker가 속성만 바꾼다"는 실행 구조 설명 — GSAP 공식 문서에 three.js 전용 어댑터/연동 페이지가 없어 **원문 대조 실패**. 개념상 위 property setter 정의에서 따라 나오는 추론일 뿐이다.
- ⚠️ **미확인**: "`useFrame` 안에서 `gsap.to()`를 만드는 것은 안티패턴", "언마운트 시 `gsap.context()`로 자동 revert" — AI 모드가 인용한 근거는 3자 블로그(annnimate.com 등)뿐. **공식 원문 미대조**.
- ✅ R3F 최신 안정판은 `@react-three/fiber@9.8.2`이고, v10은 아직 **`/next/` 문서(마이그레이션 가이드) 단계**다. AI 모드가 말한 "R3F v10"을 현행 안정판으로 쓰면 안 된다.
  - 출처: https://registry.npmjs.org/@react-three/fiber/latest , https://r3f.docs.pmnd.rs/next/migration/v10 (조회 2026-12-12)

**연동 지도(대조된 사실만):**
```
[상태값] --(GSAP tween: 숫자 보간)--> [Object3D transform / uniform / 머티리얼 파라미터]
                                              |
                                    three.js WebGPURenderer 또는 WebGLRenderer (그리기)
                                              |
                                    TypeGPU: 커스텀 셰이더·컴퓨트를 이 위에 끼움 (§③)
```

---

## ② 그래픽스 수학 라이브러리 후보 비교 (4종)

번들 크기는 **Bundlephobia API**와 **npm registry**에서 2026-12-12에 직접 받은 값이다. (AI 모드가 준 수치와 다르면 아래 값이 정답이고, 차이는 각주에 적었다.)

| 후보 | 최신 버전(게시일) | 번들 크기 (min / gzip) | 의존성 | TypeScript | 특징 |
|---|---|---|---|---|---|
| **gl-matrix** | 3.4.4 (2025-08-08) | 53,819 B / **13,638 B** | 0 | ✅ `dist/index.d.ts` 내장 | 함수형·가변(mutating) API. `Float32Array`를 in/out 인자로 직접 받아 GC 압력을 줄인다. WebGL 시대부터 쓰인 사실상 표준. |
| **wgpu-matrix** | 3.4.2 | 38,415 B / **9,231 B** | 0 | ✅ `dist/3.x/wgpu-matrix.d.ts` 내장 | **WebGPU용으로 처음부터 설계**. TypeGPU 공식 문서가 "TypeGPU와 매끄럽게 동작"한다고 명시(지원: wgpu-matrix 3.3.0+, typegpu 0.2.0+). |
| **math.gl** (`@math.gl/core`) | 5.0.6 | 69,861 B / **18,643 B** (math.gl 우산 패키지 4.1.1 기준) / `@math.gl/core` 단독 측정 불가 | 1 (`@math.gl/tasks`) | ⚠️ `types` 필드 없음, `exports`에 `./types` 서브패스 존재 — TS 해석 방식 **미확인** | OOP 클래스 기반(`Vector3`, `Matrix4`). three.js Math와 API 감성이 비슷해 이식이 쉽다. |
| **three.js 내장 Math** | three 0.187.0 (2026-10-30) | 전체 742,263 B / **185,679 B** (분리 export 없음) | 0 | ⚠️ `types` 필드 없음(별도 `@types/three` 필요 여부 **미확인**) | `Vector3/Matrix4/Quaternion` 등이 코어에 포함. `exports`에 `./math` 같은 **별도 엔트리포인트가 없다**(확인: `.`, `./webgpu`, `./tsl`, `./addons`, `./src/*` 뿐) → 수학만 쓰려면 3D 엔진 전체를 끌고 온다. |

출처: https://bundlephobia.com/api/size?package=gl-matrix · https://bundlephobia.com/api/size?package=wgpu-matrix · https://bundlephobia.com/api/size?package=math.gl · https://bundlephobia.com/api/size?package=three · https://registry.npmjs.org/{gl-matrix,wgpu-matrix,three,@math.gl/core}/latest · https://unpkg.com/three@0.187.0/package.json · https://docs.swmansion.com/TypeGPU/integration/working-with-wgpu-matrix/ (모두 조회 2026-12-12)

**AI 모드 수치 정정:**
- gl-matrix "~13.3 kB Min+Gzip" → 실제 **13,638 B gzip**(13.6 kB). 근사치로는 맞지만 표기는 부정확.
- three "181.33 kB" → 현재 three 0.187.0은 **185,679 B gzip / 742,263 B min**. 버전 차이로 어긋남.
- math.gl "`@math.gl/core` v4.1.1, 18.2 kB" → 현재 **5.0.6**. 18.6 kB는 `math.gl` 우산 패키지(4.1.1) 값이고 `@math.gl/core` 단독값은 **미확인**.
- ⚠️ **미확인**: "three.js Math 모듈만 쓸 때 약 125 kB", "클래스 상호 참조로 트리 셰이킹 제한" — 출처가 개인 블로그(2026-11-08)와 2021년 GitHub 이슈(#21667)라 **원문 대조 실패**.
- ⚠️ **미확인**: "gl-matrix는 ts 타입이 명목적 구분이 약하다", "math.gl이 three.js Math API와 호환" — 공식 문서에서 그 문장을 찾지 못했다.

**TypeGPU 조합 관점의 실무 메모(대조된 사실):** TypeGPU 공식 문서는 `wgpu-matrix`를 공식 권장 수학 라이브러리로 두고, TypeGPU 벡터/행렬(`d.vec2f`, `d.mat4x4f()`)이 `[]` 인덱스 접근이 가능해 wgpu-matrix 함수에 그대로 넘어간다고 설명한다. → 수학 라이브러리를 TypeGPU와 같이 쓸 때 **타입 변환 글루 코드가 거의 필요 없다.**
- 출처: https://docs.swmansion.com/TypeGPU/integration/working-with-wgpu-matrix/ (조회 2026-12-12)

---

## ③ TypeGPU가 이 파이프라인에서 맡을 수 있는 역할과 한계

**결론: TypeGPU = WebGPU 저수준 툴킷(셰이더 작성·버퍼/텍스처·컴퓨트·렌더 파이프라인). 씬그래프·카메라·조명은 코어에 없고, three.js 또는 TypeGPU Kit이 그 자리를 채운다.**

확인된 사실(모두 공식 문서/레지스트리 대조):

- ✅ **버전·정체**: `typegpu@0.12.12` (2026-11-26 게시), 타입 `./index.d.ts` 내장, 의존성 `tinyest`·`typed-binary`·`tsover-runtime`. 자기소개는 "**modular and open-ended toolkit for WebGPU**, with advanced type inference and the ability to write shaders in TypeScript".
  - 출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/README.md , https://registry.npmjs.org/typegpu (조회 2026-12-12)
- ✅ **컴퓨트 지원**: `'use gpu'` 지시어가 붙은 TypeScript 함수를 WGSL로 생성(`tgpu.resolve`)하고 `root.createGuardedComputePipeline(main).dispatchThreads()`로 GPU에서 실행. 즉 GPU 컴퓨트가 1급 시민이다.
  - 출처: 위 README (조회 2026-12-12)
- ✅ **렌더 지원**: 렌더 파이프라인 API가 실재한다 — 문서 인덱스에 `TgpuRenderPipeline`, `TgpuVertexFn`, `TgpuFragmentFn`, `TgpuRenderPass`, `Vertex Layouts`, `Bind Groups`, `DepthStencilAttachment`, `fullScreenTriangle` 등이 노출되고, fundamentals에 "Vertices and fragments" 장이 있다. → **저수준 렌더는 가능**, 하이레벨 머티리얼/씬 시스템은 없음.
  - 출처: https://docs.swmansion.com/TypeGPU/apis/pipelines/ , https://docs.swmansion.com/TypeGPU/fundamentals/vertices-and-fragments/ (조회 2026-12-12)
- ✅ **씬그래프 없음**: README·파이프라인 문서·상호운용 문서 어디에도 "scene graph" 개념이 없다. 대신 README가 "TypeGPU as a piece of the puzzle"이라며 기존 앱/라이브러리에 부분 적용하고 **언제든 vanilla WebGPU로 eject**하는 사용법을 전면에 둔다. → 씬그래프는 다른 도구 몫이라는 것이 문서의 태도.
  - 출처: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/README.md (조회 2026-12-12)
- ✅ **three.js와의 공식 연결고리 `@typegpu/three`**: TSL(Three.js Shading Language) 노드를 TypeGPU 함수로 작성하고 `t3.toTSL`로 TSL 노드로 변환해 `MeshBasicNodeMaterial` 등에 꽂는다. peer 요구: `three >0.126.0`, `typegpu ^0.12.8`, `@typegpu/gl ^0.12.7`. 패키지 버전 `0.12.2`.
  - ⚠️ **공식 경고(중요)**: 이 조합을 쓰면 **WebGL 폴백이 사라져 WebGPU 지원 기기에서만 동작**한다. WebGL 지원이 필요하면 별도 이슈에 요구를 남기라고 문서가 안내한다.
  - 출처: https://docs.swmansion.com/TypeGPU/ecosystem/typegpu-three/ , https://unpkg.com/@typegpu/three/package.json (조회 2026-12-12)
- ✅ **TypeGPU Kit(`@typegpu/kit`)라는 상위 모듈 세트가 신규 공개**: 카메라, 메시/인스턴스, 조명·그림자, AO, 라인, **glTF 모델**, 포스트프로세싱(bloom/exposure/tonemap/DOF/FXAA·TAA), **파티클**, 트레일, 텍스트, 프레임 루프·패스·렌더 타깃, GPU 소팅·readback·피킹, 프로파일러/디버그 패널, React Native 호스팅. 단 "device·프레임 루프·캔버스는 네가 소유"하고 모듈만 골라 쓰는 구조.
  - 출처: https://docs.swmansion.com/TypeGPU/ecosystem/typegpu-kit/ (조회 2026-12-12)
- ✅ 그 밖의 에코시스템 패키지: `@typegpu/noise`, `@typegpu/sdf`, `@typegpu/radiance-cascades`(2D GI), `@typegpu/react`, `@typegpu/gl`(experimental). → 노이즈·SDF·GI까지 1급 모듈로 있다.
  - 출처: https://docs.swmansion.com/TypeGPU/ecosystem/typegpu-noise/ , .../typegpu-sdf/ , .../typegpu-radiance-cascades/ , .../typegpu-gl/ (조회 2026-12-12)
- ⚠️ **미확인**: "물리 시뮬레이션·로컬 AI 추론 커널에 특화" — AI 모드 서술. 공식 README에 그런 특화 주장은 없다(README 예시는 컴퓨트 기반 절차 생성·시각화).
- ⚠️ **미확인**: "렌더 패스/프레임 그래프를 구축할 수 있다"는 표현 중 "프레임 그래프"라는 용어 — 문서에 그 단어는 확인하지 못했다(패스/인코더는 확인).

---

## ④ Blender 파이프라인을 대체할 때 남는 격차

전제: 위 스택으로 **런타임(그리기·애니메이션·컴퓨트)** 은 구성된다. 남는 격차는 **저작(authoring)과 오프라인 베이킹**에 집중된다.

| 영역 | 브라우저 스택이 커버하는 것(대조됨) | 남는 격차 | 근거 등급 |
|---|---|---|---|
| **모델링·토폴로지** | 절차적 생성(코드), glTF 로딩(`@typegpu/kit`의 glTF 모델 모듈) | 서브디비전 스컬프팅, 비파괴 모디파이어 스택, UV 언래핑, 리토폴로지 — **저작 도구 자체가 없다**. 코드로 정점을 만드는 것과 손으로 형태를 빚는 것은 다른 작업이다. | ⚠️ 미확인(2차 자료: fabric.so 비교글) |
| **애셋 파이프라인·베이킹** | glTF 로드·인스턴싱, 텍스처/버퍼 업로드 | 노멀맵·AO·라이트맵 사전 베이킹, 디시메이션/LOD 생성, 텍스처 압축(KTX2 등) — 런타임 실시간 대체는 GPU 비용이 크다. 실무는 **Blender에서 굽고 glTF로 내보내는 하이브리드**가 표준이라는 서술. | ⚠️ 미확인(2차 자료: threejsresources 블로그) |
| **파티클·유체** | `@typegpu/kit`에 파티클 모듈, `@typegpu/noise` 제공. WebGPU 컴퓨트로 대량 입자 연산 가능(구조상) | 오프라인 물리 캐시(Mantaflow, Geometry Nodes) 같은 **수 분짜리 시뮬레이션을 구워 쓰는 워크플로**가 없다. | ⚠️ 수치 미확인 |
| **물리·리깅** | 실시간 강체 충돌은 외부 엔진(Rapier/Jolt WASM 등) 조합으로 가능 | 소프트바디·천 시뮬, 다본 IK/FK 리깅, NLA 블렌딩·드라이버 — **저작 UI가 없어 코드/외부 툴로 우회해야 한다.** | ⚠️ 미확인(AI 모드 서술, 공식 대조 없음) |
| **애니메이션 타이밍** | GSAP 타임라인·이징·Stagger·ScrollTrigger, `useGSAP` 정리 — **이 영역은 브라우저가 오히려 우수** | Blender의 액션/NLA 저작을 코드로 옮기는 수작업 비용 | ✅ GSAP 공식 문서 |
| **렌더 표현력** | WebGPU 컴퓨트 + TypeGPU 셰이더, Kit의 AO/bloom/DOF/TAA, `@typegpu/radiance-cascades`(2D GI) | 실사급 GI·볼류메트릭·시네마틱 DoF의 품질/툴링 | ✅ 패키지 존재 확인 / 품질 비교는 ⚠️ 미확인 |

**AI 모드가 제시한 구체 수치 — 전부 미확인 처리:**
- ⚠️ "RTX 3080, 1600×900에서 30.3만 파티클 9.3ms(원활), 107만 파티클+유체 표면 119.8ms(≈9.7fps)" — 출처가 YouTube 벤치마크 영상 1건. **원문 대조 실패, 재현 불가 → 미확인. 이 수치로 성능을 판단하지 말 것.**
- ⚠️ "Blender Cycles/Eevee 베이킹 → glTF → CI에서 gltf-transform 압축이 표준" — 업계 관행 서술. 공식 1차 문서 없음.
- ⚠️ "R3F v10(기준일 2026-12-12)" — v10은 `/next/` 문서 단계이고 npm 안정판은 **9.8.2**. AI 모드 서술이 현행판을 오도한다.

---

## 이 조합의 실제 형태 (사실만으로 조립)

```
애셋:      glTF (외부 DCC/Blender에서 export)  ── 로드: three.js GLTFLoader 또는 @typegpu/kit glTF 모듈
렌더:      three.js WebGPURenderer (+ TSL 셰이더를 @typegpu/three로 TypeGPU에서 작성)
           또는 TypeGPU 단독 저수준 렌더 파이프라인 (씬그래프는 직접 구현)
컴퓨트:    TypeGPU 'use gpu' 함수 (파티클·노이즈·GI 등) — @typegpu/noise, @typegpu/sdf, @typegpu/radiance-cascades
수학:      wgpu-matrix (TypeGPU 공식 권장, 9.2 kB gzip) / gl-matrix (13.6 kB) / three 내장 Math (전체 186 kB)
모션:      GSAP 타임라인 → Object3D 속성·uniform을 직접 보간, React에서는 useGSAP()
```

**남는 판단(결정 아님, 메인 판단용 관찰):** 순수 브라우저 스택은 "**런타임 엔진**"이지 "**DCC 툴**"이 아니다. 모델·텍스처·베이킹은 여전히 외부 저작 도구가 필요하고, Blender를 못 쓰는 상황이라면 그 자리를 무엇으로 대체할지(다른 DCC, 코드 기반 절차 생성, 기성 glTF 애셋 구매)가 이 스택 **바깥의** 미해결 문제로 남는다.

---

## 출처 목록 (전부 2026-12-12 조회)

- GSAP: https://gsap.com/docs/v3/GSAP/ · https://gsap.com/resources/React/
- GSAP/React 패키지: https://registry.npmjs.org/gsap · https://registry.npmjs.org/@gsap/react/latest
- three.js: https://registry.npmjs.org/three · https://unpkg.com/three@0.187.0/package.json
- R3F: https://r3f.docs.pmnd.rs/next/migration/v10 · https://registry.npmjs.org/@react-three/fiber/latest
- TypeGPU: https://raw.githubusercontent.com/software-mansion/TypeGPU/main/README.md · https://registry.npmjs.org/typegpu · https://docs.swmansion.com/TypeGPU/apis/pipelines/ · https://docs.swmansion.com/TypeGPU/fundamentals/vertices-and-fragments/ · https://docs.swmansion.com/TypeGPU/ecosystem/typegpu-three/ · https://docs.swmansion.com/TypeGPU/ecosystem/typegpu-kit/ · https://docs.swmansion.com/TypeGPU/integration/working-with-wgpu-matrix/ · https://unpkg.com/@typegpu/three/package.json
- 수학: https://bundlephobia.com/api/size?package=gl-matrix · https://bundlephobia.com/api/size?package=wgpu-matrix · https://bundlephobia.com/api/size?package=math.gl · https://bundlephobia.com/api/size?package=three · https://registry.npmjs.org/wgpu-matrix/latest · https://registry.npmjs.org/@math.gl/core/latest
- AI 모드 1차 답변 출처(2차 자료로만 사용): gsap.com/docs/v3, gsap.com/resources/React, github.com/software-mansion/TypeGPU, glmatrix.net/docs/v4, r3f.docs.pmnd.rs/next/migration/v10, fabric.so, threejsresources.com, annnimate.com, YouTube 벤치마크 1건
