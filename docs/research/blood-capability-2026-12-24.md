# Blood(anomalyco/blood) 공식 능력 조사 — 2026-12-24

목표/합격기준/검증명령(가정 확정 1줄): Anomaly Blood의 FFI·GPU·브라우저·패키지·성숙도를 화로 대체 판정 근거로 기록한다 / 각 능력마다 [확인됨: 출처URL·기준일(연·월)·확인일 2026-12-24] 또는 [미확인] 분리 / 검증 명령: 공식 저장소 README·릴리스·pkg·docs를 브라우저로 직접 열람하고 로컬 툴체인 디렉터리를 대조한다(수행 완료, 아래 증거).

고정 질문 1문장: "Anomaly Blood(anomalyco/blood) 언어의 공식 FFI·GPU 바인딩·브라우저 타깃·패키지 생태계·최신 버전과 성숙도는 무엇인가?"

질의 횟수: Google 검색 1회 / AI 모드 1회 (재질의 없음)
신선도 게이트: 통과 (AI 모드 1차: latestDate 2026-12-24, ageDays 0, 출처 5건, fresh=true). AI 모드 답변은 2차 자료로만 참고하고 아래 모든 항목은 원문 링크와 대조했다.
확인일: 2026-12-24 (브라우저 열람)

## 능력별 판정표

### 1) FFI: C 동적/정적 라이브러리 연동, Rust와의 연동 수단
- [확인됨: C 라이브러리 링크 연동] `extern service` + `Ffi { symbols: [...] }` 권한 선언, `Dep { allow_ffi: true }` 없으면 외부 FFI 불가. C 빌드 설정은 `Ffi.{common,macos,linux,windows}`의 `Links: c_sources, include_dirs, c_flags, libs, lib_dirs, frameworks, ld_flags`. 출처: https://github.com/anomalyco/blood/blob/dev/docs/guide/ffi.md (dev 브랜치) · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: C ABI로 내보내기/가져오기] `@export`/`@c_fn`으로 C 호출 가능 함수 내보내기, `blood build --emit cdylib --emit-header out.h` 및 `--emit staticlib` (Apple arm64·Linux ELF 한정) 빌드, `@repr(C)` 구조체·`abi.C` derive로 C11 헤더 생성 `abi.C.c_decl`/`abi.c_header`. 트랩 확인 `blood_last_trap_code()`. 출처: 같은 ffi.md · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 정적/동적 출력물] `--emit`에 exe, cdylib, staticlib, dylib 존재 (타깃별 차이 있음; staticlib는 macos-arm64·Linux glibc/musl에서만, macos-x64 없음). dylib는 `--export-rt` 호스트용 핫리로드 이미지. 출처: https://github.com/anomalyco/blood/blob/dev/docs/targets.md · 기준일 2026-12 · 확인일 2026-12-24
- [미확인: Rust와의 직접 연동] Rust 크레이트/바이너리를 Blood에서 직접 호출하거나 Rust ABI를 쓰는 공식 문서는 원문에서 찾지 못했다. 확인 가능한 경로는 C ABI뿐이다 (Blood → C 헤더/staticlib/cdylib → Rust의 C FFI, 또는 Blood ← C 라이브러리). Rust 직접 바인딩 여부는 미확인.
- [미확인: 런타임 동적 로드] 실행 중 임의의 C 공유라이브러리를 dlopen 방식으로 여는 공식 수단(예: dlopen 래퍼 패키지)은 ffi.md·targets.md에서 확인되지 않았다. 링크 시점 연동만 확인됨.

### 2) GPU: wgpu/Metal/WebGPU 바인딩 또는 네이티브 그래픽스 패키지
- [확인됨: 네이티브 GPU UI 패키지 존재] `pkg/ui`가 GPU 위에서 네이티브 창·컨트롤을 그리며 플랫폼 하위 디렉터리(mac, linux, win, android, ios, web, gpu)를 가진다. 저장소 개요: "libraries for native UI". 출처: https://github.com/anomalyco/blood/tree/dev/pkg/ui 및 https://github.com/anomalyco/blood/blob/dev/README.md · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: wgpu는 외부 네이티브 의존으로 사용] Linux에서 ui는 `wgpu-native v29`를 `/usr/local`에 설치하고 Vulkan 드라이버·Clang 19+·Wayland/XCB/xkbcommon/FreeType/HarfBuzz/Fontconfig 개발 패키지를 요구한다. macOS는 Xcode CLT 16.3+. 출처: README.md (dev) · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: GPU 코어 추상화는 별도 패키지이나 소비자 없음] `pkg/gpu` README: "Pure-Blood, zero-FFI core primitives designed for GPU hosts (such as pkg/ui and native or WebGPU backends; currently a standalone package with no in-repo consumers)". 백엔드 드라이버 "(Metal, D3D12, Vulkan/wgpu, browser WebGPU) stay outside this package". 즉 범용 wgpu 바인딩이라기보다 ui/백엔드가 소비하는 코어 프리미티브다. 출처: https://github.com/anomalyco/blood/tree/dev/pkg/gpu · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 셰이더 ABI 생성] `pkg/abi`가 Blood 구조체에서 C11, Metal, WGSL, HLSL 헤더/프로토타입을 생성한다 (`@derive(abi.C, abi.Metal, abi.Wgsl, abi.Hlsl)`). 출처: https://github.com/anomalyco/blood/tree/dev/pkg/abi · 기준일 2026-12 · 확인일 2026-12-24
- [미확인: wgpu Rust API 1:1 바인딩 완성도 / GPGPU 컴퓨트 실전 사용] wgpu 크레이트와 1:1 대응하는 Blood 바인딩 표면, compute shader 실사용 사례는 원문에서 확인되지 않았다. Metal은 abi(헤더 생성)와 ui의 mac 백엔드 경유 확인뿐이다.

### 3) 브라우저 타깃: 웹 컴파일/실행
- [확인됨: WebAssembly 타깃 공식 지원] "It compiles to native code and WebAssembly." `wasm32-unknown`은 exe/cdylib 출력, CI 테스트됨(ui-preview), wasm-ld 필요. `wasm32-wasi`는 크로스 컴파일 전용, syscall 링크 없음. 출처: https://github.com/anomalyco/blood/blob/dev/docs/targets.md , https://github.com/anomalyco/blood/blob/dev/README.md · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 브라우저 빌드 절차와 JS 상호작용 규칙] `blood build app.main --target wasm32-wasip1` 또는 `wasm32-unknown-unknown --emit cdylib --export-memory`, 1스레드, SIMD128 기본 켜짐. JS 측 수치 규칙(u32는 signed, u64는 BigInt), `e.blood_alloc/blood_free`, `__wasm_call_ctors()` 호출 규칙 명시. 출처: ffi.md의 WebAssembly 절 · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 브라우저 UI 호스트 분리] "Browser apps use the separate ui.web package", `pkg/ui` 아래 `web/` 존재, 공식 사이트도 "the same code runs on macOS, Linux and in the browser"로 표기. 출처: README.md, https://github.com/anomalyco/blood/tree/dev/pkg/ui , https://blood-lang.org/ · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: wasm 크기 주장(벤치마크)] "Our benchmark module is 25% to 27% smaller than the Rust version after gzip compression." 출처: README.md · 기준일 2026-12 · 확인일 2026-12-24 (벤치마크 조건 원문은 README 범위 내 주장으로만 기록)
- [미확인: three.js/WebGL 직접 바인딩] ui.web 내부가 WebGPU인지 Canvas2D/WebGL인지, three.js를 대체하는 범용 3D API를 제공하는지는 이 조사에서 원문으로 확정하지 못했다. pkg에는 `shader`(WGSL fragment shaders that also run on the CPU), `image`, `materials`, `svg`가 확인되나(아래 4번), three.js급 3D 엔진 여부는 미확인.

### 4) 패키지 생태계: 공식 pkg 목록 (jsonrpc·sys 등, 그래픽스·이미지·3D 관련 포함)
- [확인됨: 모노레포 pkg/ 디렉터리에 1차 패키지 동봉] 디렉터리: https://github.com/anomalyco/blood/tree/dev/pkg · 기준일 2026-12 · 확인일 2026-12-24 (dev 브랜치 목록 기준)
- 확인된 패키지 예시 (pkg 디렉터리·README·ffi 문서에서 열람):
  - 그래픽스/영상: `gpu`, `ui`, `ui.web`, `ui.terminal`, `ui.android`, `abi`(C/Metal/WGSL/HLSL 헤더 생성), `shader` "WGSL fragment shaders that also run on the CPU", `image`/`image.cabi` "decodes, resizes and encodes images, also from C and WebAssembly", `materials` "twenty OpenPBR materials and procedural surfaces", `motion`, `color`, `svg` "parses SVG and draws it on the CPU", `timeline`, `audio`, `ffv1`, `flac`
  - 네트워킹/데이터: `jsonrpc` "(early): JSON-RPC 2.0 messages, clients and servers", `http`, `grpc`, `http.tls`, `tls`, `quic`, `otel`, `metrics`, `toml`, `yaml`, `csv`, `cbor`, `msgpack`, `proto`, `md`, `arrow`, `parquet`, `gguf`
  - DB/저장: `bsqlite`(SQLite, "also from C and WebAssembly"인 bsqlite.cabi), `pg`, `redis`(early), `kv`, `sql`, `git`(early)
  - 시스템: `std.sys` (예: `std.sys.Fs`, `std.sys.Stat`; WASI 타깃에서는 `std.sys.Stdio`만 제공), `std.os.Libc`, `std.ffi` (CStr, Ptr/MutPtr), `time`, `terminal`/`vt`/`pty`, `jni`, `objc`
  - 출처: https://github.com/anomalyco/blood/tree/dev/pkg , https://github.com/anomalyco/blood/blob/dev/README.md , https://github.com/anomalyco/blood/blob/dev/docs/guide/ffi.md · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 중앙 레지스트리 대신 모노레포 동봉 방식] 패키지는 저장소 pkg/에 함께 배포되며, 프로젝트가 컴파일러 버전을 핀하면 해당 버전을 다운로드한다 ("Blood downloads the compiler version a project pins"). 출처: README.md · 기준일 2026-12 · 확인일 2026-12-24
- [미확인: Blender/Python 연동 공식 패키지] Blender Python API용 공식 패키지·바인딩은 원문에서 확인되지 않았다. (Python 대신 C ABI 경유의 간접 연동 가능성만 1번 항목으로 확인됨; 실제 Blender 플러그인 형태 검증은 미확인)

### 5) 성숙도: 최신 버전, pre-alpha 여부, 하위호환 정책
- [확인됨: 최신 공개 릴리스 v0.0.22] Releases 페이지 최상단 "v0.0.22 Latest", 릴리스 노트 제목 "Blood 0.0.22 — Pre-alpha compiler release". 출처: https://github.com/anomalyco/blood/releases · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: early pre-alpha + 하위호환 없음 명시] README 경고: "Blood is early pre-alpha and will change a lot, with no backward compatibility before 1.0. The ownership checker has known gaps. The cryptography and TLS are unaudited. Do not use them in production." 릴리스 노트도 동일 경고 반복. 출처: https://github.com/anomalyco/blood/blob/dev/README.md , https://github.com/anomalyco/blood/releases · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 파괴적 변경이 릴리스 노트에 명시됨] v0.0.22 노트에 "Breaking changes" 절(타 패키지 priv 필드 읽기 거부, pkg/bsqlite ShmMap 봉인, pkg/regex PatternInfo 필수 필드 추가 등). 출처: https://github.com/anomalyco/blood/releases · 기준일 2026-12 · 확인일 2026-12-24
- [확인됨: 플랫폼 성숙도 차이] macOS arm64·Linux x64/arm64는 CI/릴리스 바이너리, Windows x86-64는 "Experimental". 출처: https://github.com/anomalyco/blood/blob/dev/docs/targets.md · 기준일 2026-12 · 확인일 2026-12-24
- [미확인: 1.0 시점·안정화 로드맵] 공개 로드맵 날짜는 원문에서 확정하지 못했다.

## 로컬 대조 (upstream과 구분)
- [확인됨: 로컬 툴체인 목록] `~/.blood/toolchains/`에 `v0.0.19/`, `v0.0.22/` 디렉터리 존재 (읽기 전용 확인, 확인일 2026-12-24).
- [확인됨: 로컬 기본값 = v0.0.22로 추정되는 근거] `~/.blood/default/.archive-sha256` = `c25990eff1787df0a1be04a66173f5f46c32d0c9c90766ec3b28a70d6f17d5c4` 가 `toolchains/v0.0.22/.archive-sha256`와 일치(v0.0.19는 `7cbb55da...`로 불일치).
- [미확인: `blood --version` 실행 출력] 이 조사 환경에는 셸 실행 수단(Bun.spawn 부재)이 없어 실행 출력을 얻지 못했다. 위 디렉터리·해시 대조로 대체했고, 실행 출력 자체는 미확인으로 남긴다.
- upstream HEAD(분석에 쓴 dev 브랜치 pkg/docs)와 최신 릴리스 v0.0.22는 다를 수 있다. pkg/gpu·ffi.md 등 dev 원문은 v0.0.22 이후 변경을 포함할 수 있으므로, 버전 고정 판단 시 릴리스 태그 기준 재확인이 필요하다.

## 미확인 항목 요약
1. Rust 크레이트/Rust ABI 직접 연동 (C ABI 경유만 확인)
2. 런타임 동적 로드(dlopen류) 공식 수단
3. wgpu Rust API 1:1 바인딩 완성도, GPGPU 컴퓨트 실전 사례
4. three.js 대체용 범용 3D API / ui.web 내부 렌더 백엔드 세부
5. Blender Python API 공식 패키지
6. `blood --version` 실행 출력 (셸 실행 불가로 디렉터리·해시로 대체)
7. 1.0 안정화 시점

## 출처 URL 목록 (모두 확인일 2026-12-24에 브라우저로 직접 열람)
- https://github.com/anomalyco/blood (저장소 개요·README 미리보기)
- https://github.com/anomalyco/blood/blob/dev/README.md
- https://github.com/anomalyco/blood/releases
- https://github.com/anomalyco/blood/tree/dev/pkg
- https://github.com/anomalyco/blood/tree/dev/pkg/gpu
- https://github.com/anomalyco/blood/tree/dev/pkg/abi
- https://github.com/anomalyco/blood/tree/dev/pkg/ui
- https://github.com/anomalyco/blood/blob/dev/docs/targets.md
- https://github.com/anomalyco/blood/blob/dev/docs/guide/ffi.md
- https://blood-lang.org/
폴백(websearch) 사용 여부: 사용 안 함 (브라우저 Google 검색·AI 모드 정상 동작).
판단(가격·출시·대체 결정)은 이 보고서의 범위가 아니다 — 근거만 기록한다.
