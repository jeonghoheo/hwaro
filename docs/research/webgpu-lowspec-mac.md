# 구형·저사양 맥북에서 브라우저 WebGPU 실행 가능성

- 조사일(기준일): **2026-12-12**
- 조사 방식: Google AI 모드 1회 질의(신선도 게이트 통과, 출처 7건) → 수치·버전은 **공식 원문으로 재대조**
- 대조 원문: MDN browser-compat-data(main), caniuse 원본 JSON(main), web.dev, WebKit 블로그, gpuweb 위키, Apple 지원 문서, TypeGPU 공식 블로그
- 표기 규칙: ✅ = 이 문서에서 원문 대조 완료 / ⚠️ = AI 모드 2차 자료에만 있고 원문 대조 실패(미확인)

---

## ① WebGPU를 쓸 수 있는 macOS·브라우저 최소 버전

| 브라우저 | WebGPU 최소 버전 | macOS 조건 | 근거 |
|---|---|---|---|
| Chrome / Edge | **Chrome 113** (Edge 113) — ChromeOS·macOS·Windows에서 기본 활성 | Intel·Apple silicon 모두 해당(단, Chrome이 설치·실행되는 macOS여야 함) | MDN BCD `api/GPU.json`: chrome `113`(macOS 포함, 144에서 Linux 추가) https://github.com/mdn/browser-compat-data/blob/main/api/GPU.json · caniuse 원본: chrome `113: y`, edge `113: y` https://raw.githubusercontent.com/Fyrd/caniuse/main/features-json/webgpu.json |
| Safari | **Safari 26** (macOS 26 Tahoe / iOS 26 동반) | **macOS 26 Tahoe 이상에서만 기본 켜짐.** 그 이전 macOS의 Safari에서는 "WebGPU" 기능 플래그를 켜야 함 | WebKit 공식: "WebGPU has been enabled in Safari Technology Preview for over a year, and is now shipping in Safari 26.0 for macOS, iOS, iPadOS, and visionOS" https://webkit.org/blog/17333/webkit-in-safari-26-0/ · caniuse 노트#7 "only enabled by default on macOS 26 Tahoe or later" / 노트#2 "Can be enabled in Safari with the `WebGPU` feature flag" (같은 caniuse URL) · MDN BCD safari `26` |
| Firefox | **Firefox 141**(Windows 최초) / macOS는 **145**(Tahoe·Apple silicon), **147**(그 이전 macOS·Apple silicon) | **macOS Intel CPU는 지원 안 함**(BCD 명시). macOS 기본 활성은 Tahoe+Apple silicon 한정 | MDN BCD `firefox`: "Supports macOS Tahoe on Apple silicon since Firefox 145", "Supports older macOS versions on Apple silicon since Firefox 147", "**Does not support macOS on Intel CPUs**" https://github.com/mdn/browser-compat-data/blob/main/api/GPU.json · caniuse 노트#8 "Only enabled by default on Windows as well as macOS 26 Tahoe or later on Apple Silicon" · web.dev: "Firefox: … macOS Tahoe 26 on ARM64 machines, as of Firefox 145. Support for Linux, Android, and Intel-based Macs is in progress" https://web.dev/blog/webgpu-supported-major-browsers |

- WebGPU 스펙 자체의 최소 OS: **Mac(x86) macOS 10.13+**, **Mac(Apple silicon) macOS 11.0+** — gpuweb 위키 "System Requirements" (스펙은 하한일 뿐이고 "individual browsers may have their own, higher requirements") https://github.com/gpuweb/gpuweb/wiki/System-Requirements
- ⚠️ 미확인: Chrome이 현재 요구하는 **macOS 최소 버전**(Chrome 자체의 OS 지원 하한). Chrome 지원 페이지가 404로 원문 확인 실패. Chrome이 실행되는 기기라면 113+에서 WebGPU가 켜진다는 사실(BCD)과는 별개 항목.
- ⚠️ 미확인: AI 모드가 제시한 "Chrome 144+" / "Firefox 147+ / Safari 26.5+" 같은 버전 숫자는 원문과 부분 일치·불일치가 섞여 있어 **최소 버전으로는 채택하지 않음**.

## ② 인텔 맥 vs Apple silicon 맥 지원 여부

### Apple silicon (M1 이후)
- Chrome 113+ / Safari 26(macOS 26 Tahoe) / Firefox 145+(Tahoe) 또는 147+(그 이전 macOS) → **세 브라우저 모두 WebGPU 사용 가능** (위 표의 원문 근거와 동일)

### 인텔 맥 — "최대 macOS"가 진짜 병목
- macOS 26 Tahoe에 올라가는 인텔 맥은 **극소수**: MacBook Pro (16-inch, 2019), MacBook Pro (13-inch, 2020, Thunderbolt 3 4포트), iMac (Retina 5K, 27-inch, 2020), Mac Pro (2019) — Apple 지원 원문 https://support.apple.com/en-us/122867 (게시 2026-09-14)
- 그리고 **macOS Tahoe 26이 인텔 맥을 지원하는 마지막 macOS**: Apple 개발자 릴리스 노트 "macOS Tahoe 26 is the last release to support Intel based Macs" https://developer.apple.com/documentation/macos-release-notes/macos-26_4-release-notes
- 따라서 **2015~2018년 인텔 맥북**(macOS 12 Monterey 이하에서 멈춤)은:
  - Safari: macOS 26 미지원 → **Safari 26 WebGPU 불가**(이전 Safari는 플래그 필요) ❌
  - Firefox: 인텔 CPU 미지원으로 **원천 불가** ❌ (BCD 명시)
  - Chrome: **Chrome 113+ 이면 가능** ✅ (BSD/스펙 기준 macOS 10.13+, Chrome이 해당 macOS에서 실행된다는 전제)
- 2019·2020 인텔 맥(맥북프로 16" 2019, 맥북프로 13" 2020 4포트, 아이맥 2020, 맥프로 2019)은 macOS 26 Tahoe 설치 가능 → Safari 26 후보. 다만 **인텔 GPU에서 Safari 26 WebGPU가 실제로 켜지는지는 원문 미확인** ⚠️ (WebKit 블로그·caniuse 모두 인텔 예외를 명시하지 않음. 기기에서 직접 확인 필요)
- 미확인 ⚠️: Chromium의 구형 인텔 GPU/드라이버 블록리스트로 특정 기종이 차단되는지 여부(원문 대조 실패)

## ③ WebGPU가 안 될 때의 폴백 — WebGL, 그리고 TypeGPU

- **WebGL 2는 WebGPU의 현실적 폴백**이며, Safari 26은 "WebGPU supersedes WebGL on macOS, iOS, iPadOS, visionOS"라고 표현할 만큼 WebGL을 계속 보유한다 https://webkit.org/blog/17333/webkit-in-safari-26-0/
- **TypeGPU는 실험적 WebGL 폴백을 공식 제공**: TypeGPU 0.12 블로그(2026-08-12) — "`@typegpu/gl` can generate GLSL and execute a subset of TypeGPU's render API on **WebGL 2**. You can try WebGPU first and fall back automatically with one function: `import { initWithGLFallback } from '@typegpu/gl'; const root = await initWithGLFallback();` … This is still **experimental** and **does not cover compute** or the full TypeGPU API, but it can already run non-trivial render pipelines." https://docs.swmansion.com/TypeGPU/blog/typegpu-012/
- 패키지 실재 확인: `@typegpu/gl` npm 최신 버전 **0.12.11**, 설명 "WebGL and GLSL utilities for TypeGPU" https://registry.npmjs.org/@typegpu%2Fgl
- 함의(사실 정리): 폴백을 쓰면 **렌더 파이프라인은 살아나지만 compute shader·TypeGPU 전체 API는 못 쓴다**. GSAP는 DOM/2D 애니메이션 라이브러리라 GPU 백엔드와 무관하게 동작(이 문서에서 별도 대조 안 함 ⚠️).

## 기기에서 바로 확인하는 절차 (사실 확인용, 판정 아님)
1. 브라우저 콘솔: `navigator.gpu` → `undefined`면 WebGPU 없음.
2. `chrome://gpu` → "WebGPU: Hardware accelerated" / "Disabled" 확인.
3. Safari: 개발자 기능 설정에서 "WebGPU" 플래그 상태 확인(구버전 macOS인 경우).
4. macOS 버전: 사과 메뉴 → 이 Mac에 관하여(기종·칩·macOS 버전 확정 후 위 표에 대입).

## 미확인 목록 (2차 자료이거나 원문 대조 실패)
- Chrome의 macOS 최소 요구 버전(Chrome 자체 OS 하한) — 원문 404
- 인텔 GPU + Safari 26(macOS 26 Tahoe)에서 WebGPU 실제 활성 여부 — 원문에 인텔 예외 언급 없음
- Chromium 구형 인텔 GPU/드라이버 블록리스트 적용 여부
- AI 모드가 언급한 구체 버전(예: Safari 26.5, Firefox 147 "이상", Chrome 144) 중 최소 버전 주장 — BCD/caniuse와 불일치, 최소 버전으로 채택하지 않음
- GSAP의 GPU/WebGL 연동 여부 — 이번 조사 범위 밖(대조 안 함)
