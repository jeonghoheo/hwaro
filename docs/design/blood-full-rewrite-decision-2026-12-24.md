# Blood 전면 재작성(B안) 결정 기록 — 2026-12-24

> 상태: 1차분 착수 기록(2026-12-24). 검증 수치는 각 산출물의 실제 실행 출력 기준.
> 근거 조사: `docs/research/blood-capability-2026-12-24.md`

## 0. 결정 (결론)

- 2026-12-24, planner가 제시한 **A안(게이트형)** / **B안(전면 일괄)** 선택지에서 **사용자가 B안을 명시 선택**했다.
- B 선택 전 **게이트 손실 위험**(파일군 사이의 단계별 완료 판정 지점이 사라짐)을 고지했고, 사용자가 이를 감수하고 B를 택했다.
- 방침: hwaro의 Rust/Python/JS/sh 자산을 Blood로 **전면 재작성**한다. 단 **원본은 보존**하고 신규 Blood 파일을 먼저 완성한다. 원본 교체·삭제(전환)는 추후 별도 게이트 단계로 남긴다.
- 버전 고정: Blood **v0.0.22**만 사용한다. `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)`. v0.0.19·기본 경로 대체 금지.

## 1. 근거 요약

조사 정본 `docs/research/blood-capability-2026-12-24.md`(2026-12-24):

- Blood는 early pre-alpha(1.0 전 하위호환 없음), 최신 공개 릴리스 v0.0.22.
- FFI: C ABI(`extern service`, `Ffi { symbols }`, C 소스/프레임워크 링크) 확인. Rust 직접 연동·런타임 dlopen은 미확인.
- GPU: wgpu/Metal/WebGPU 바인딩 공식 패키지 없음(미확인). `pkg/gpu`는 백엔드 밖의 코어 프리미티브(소비자 없음), `pkg/abi`는 C/Metal/WGSL/HLSL 헤더 생성.
- 브라우저: wasm32 타깃 공식 지원. three.js급 3D API는 미확인.
- Blender Python 공식 바인딩은 미확인.

대상 규모(재작성 대상): Rust 13파일 20,358줄(`stage3/src/engine.rs` 8,165 · `glb.rs` 4,809 · `mcp.rs` 909 · `main.rs` 868, Cargo `wgpu 31.0.1`·`psychoscript 0.10`), Python 39,828줄(Blender bpy 빌더 18파일), JS 씬 38개+브라우저 three.js, mjs 측정도구, sh smoke 35개.

## 2. A안 대비 B안 — 게이트 손실과 보완

| | A안(게이트형) | B안(전면 일괄) — 채택 |
|---|---|---|
| 진행 | 파일군마다 완료 판정(빌드/테스트/패리티) 통과 후 다음 군 | 전 파일군의 신규 Blood 파일을 먼저 작성 |
| 게이트 | 군 사이 단계별 판정 지점 있음 | 군 사이 게이트 없음(손실) |
| 검증 | 군 단위 게이트 | 파일·패키지 단위 `blood check`/`blood test` + 원본 대비 diff/출력 |

게이트 손실 감수에 따른 보완 규칙:

1. **원본 무수정(additive only)** — 언제든 신규 산출물을 폐기·재작성할 수 있게 원본은 건드리지 않는다.
2. **파일 단위 완료 조건 고정** — `blood check` 통과, `blood test` 통과, 원본 대비 동치(수치 diff/출력 대조) 근거 인용.
3. **실패 규칙** — 같은 접근 2회 실패 시 해당 축을 중단하고 누락 API·에러를 근거로 보고한다.
4. **전환 분리** — 원본 교체·삭제는 이 단계에 포함하지 않고 별도 게이트(사용자 승인)로 분리한다.

## 3. 1차분 범위 (2026-12-24 착수분)

| 산출물(신규) | 원본(불변) | 내용 |
|---|---|---|
| `docs/design/blood-full-rewrite-decision-2026-12-24.md` | — | 이 결정 문서 |
| `stage3/tools/blood/package.blood`, `measure_clay_p3_rena.blood` | `stage3/tools/measure_clay_p3_rena.mjs` | GLB/build_meta 수치 리포트 이관 |
| `stage3/tools/blood/spike/unix_socket_ping.blood` | (`stage3/src/main.rs` 소켓 프로토콜) | `std.sys.Unix`/`std.sys.Net`으로 hwarod 데몬 ping |
| `stage3/tools/blood/spike/gpu_probe.blood`, `metal_readback.c` (+ `package.blood` ffi) | `stage3/src/engine.rs`(wgpu 사용처) | wgpu 심볼 대조 + Metal C ABI 8x8 고정색 readback |
| `stage3/blood/control/package.blood`, `mcp_adapter.blood` | `stage3/src/mcp.rs`(계약), `stage3/smoke_mcp.sh` | MCP stdio JSON-RPC ↔ 데몬 unix 소켓 제어면 초안 |

## 4. 파일군별 최종 이관 순서 (전면 재작성 로드맵)

각 군의 흐름: 신규 Blood 작성 → `blood check`/`blood test`/원본 대비 동치 → (별도 전환 게이트에서 원본 교체).

1. **측정·검증 도구(mjs)** — `stage3/tools/measure_*.mjs`.
   순수 데이터 변환, 원본 출력과 수치 diff가 게이트로 가장 명확. **1차분에서 `measure_clay_p3_rena.mjs` 이관 착수.**
2. **MCP 제어면** — `stage3/src/mcp.rs`(909줄) + 스모크 드라이버.
   `std.json` + `std.sys.Unix`/`std.sys.Net`만으로 구현 가능함을 초안으로 확인. 계약 게이트는 `smoke_mcp.sh`의 10단계.
3. **데몬 프로토콜·소켓·저장소** — `stage3/src/main.rs`(868줄) 중 소켓 JSON-lines dispatch, job/세션 파일 저장, 큐·pid/소켓 관리.
   렌더 워커·PsychoScript 실행은 5군 의존이므로 이 단계에서 분리한다.
4. **glTF/GLB 계층** — `stage3/src/glb.rs`(4,809줄).
   순수 파싱·변환, GPU 의존 없음. 1차분의 GLB 파서 이관으로 파일 I/O·바이너리 파싱 가능성은 확인됨.
5. **렌더 엔진** — `stage3/src/engine.rs`(8,165줄, wgpu 31.0.1·psychoscript 0.10).
   **wgpu 바인딩이 없어 최난도.** 선행 게이트: GPU 접근 전략 확정(1차분 스파이크 결과는 §5).
6. **씬·빌더·스모크** — JS 씬 38개+브라우저 three.js/PsychoScript 호스트, Python Blender 빌더 18파일(39,828줄, bpy 바인딩 미확인), sh smoke 35개.
   5군 이후. sh smoke는 각 군 전환 시 Blood `test`로 점진 대체.

순서 근거: 1→4는 GPU/Blender 의존이 없어 Blood std만으로 닫힌 루프(작성→검증)를 만들 수 있다. 5는 GPU 백엔드가 해결되어야 하므로 뒤로 미루고, 6은 PsychoScript·bpy 의존이므로 마지막이다.

## 5. 1차분 검증 결과 (2026-12-24)

실행 출력 요약(전문은 최종 보고 인용 참조):

- **measure_clay_p3_rena.blood** — `blood check` ok, `blood test` 12/12 통과. Node 원본 출력과 **바이트 동일**(4583 bytes, cmp IDENTICAL).
- **unix_socket_ping.blood** — `blood check` ok, test 포함 통과. 격리 hwarod 데몬(임시 root)에 연결해 `response={"ok":true,"pong":true,"pid":19777,"uptime_ms":12807}` / `OK pong=true` exit 0. 데몬 없는 stale 소켓은 `FAIL connect failed` exit 1.
- **gpu_probe.blood + metal_readback.c** — `blood check` ok, test 통과. engine.rs wgpu 심볼 distinct=116·occ=994(전부 누락 목록 출력), `wgpu_native_dylib=0`. Metal C ABI 셰임으로 8x8 RGBA8Unorm 클리어+readback **성공**: first/last pixel 250,128,64,255, uniform=true, match=true, `READBACK OK`.
- **MCP 제어면 초안(mcp_adapter.blood)** — `blood check` ok, `blood test` 6/6 통과. **실연결 성공**: 격리 hwarod 데몬 + `blood run` 어댑터 stdio로 11개 검증 단계 ALL STEPS OK — initialize(name=hwaro), tools/list(6종), hwaro_render(job/session 발급), hwaro_wait(done 2/2, mp4 실재), hwaro_status(100.0), hwaro_result, hwaro_cancel(running→cancel_requested→canceled), hwaro_snapshot(mode=load, loaded_session/script_bytes), snapshot(save)는 초안 스텁(-32603 not implemented). 초기 tools/list 응답이 여러 줄이라 NDJSON 계약 위반 → 한 줄로 수정 후 재검증. 초안 미구현: 데몬 auto-spawn, snapshot save, result.json 보강·attach 미리보기, progress notifications.

## 6. 원본 보존

- 기존 Rust/Python/JS/mjs/sh 파일은 수정·삭제하지 않았다. 이번 작업 산출물은 신규 파일뿐이다(`git status --short` 확인).
- Blood 패키지 로컬 스토어(`.blood/store-main`)는 `blood` 실행이 자동 생성하는 컴파일 캐시로 원본 자산이 아니다.

## 7. 남은 일

- 2군(MCP 제어면) 초안의 미구현부: 데몬 auto-spawn, `hwaro_snapshot mode=save`(세션 파일 지문), `hwaro_result`의 result.json 보강·이미지 attach, `hwaro_wait` progress notifications.
- 3군·4군 착수. 5군 선행: wgpu 바인딩 전략(C ABI FFI → Metal/wgpu-native) 결정.
- 전환 게이트: 원본 교체·삭제는 사용자 승인 후 별도 단계.

## 8. 2차분 결과 (2026-12-25 기록)

2차분(앞 worker 세션 권한 상실로 중단, 메인이 디스크에서 대조 완료) 산출물. 전부 신규 파일이며 추적 원본 수정은 없다.

| 산출물 | 대응 원본(불변) | 내용 | 검증 |
|---|---|---|---|
| `stage3/blood/control/mcp_adapter.blood` (1086줄) | `stage3/src/mcp.rs` 계약, `smoke_mcp.sh` | MCP stdio ↔ 데몬 소켓 제어면 + `hwaro_snapshot mode=save`(세션 파일 지문) + 데몬 auto-spawn | `blood test` 12/12 (control 패키지) |
| `stage3/tools/blood/measure_clay_p3_rena_b.blood` | `measure_clay_p3_rena_b.mjs` | round B 리포트(중립 회색 팔레트·lower band gaps) | `blood test` 12/12, Node 출력과 cmp IDENTICAL(4978 bytes) |
| `stage3/tools/blood/measure_clay_baseline.blood` | `measure_clay_baseline.mjs` | bust line/baseline 측정 리포트 | `blood test`·`blood run` 통과(메인 대조) |
| `stage3/tools/blood/measure_clay_ref.blood` | `measure_clay_ref.mjs` | 스타일 레퍼런스 JPEG 치수·hair HSV 측정 | `blood test`·`blood run` 통과(메인 대조) |
| `stage3/tools/blood/run_blender.blood` (154줄) | (Blender 빌더 호출 규약) | `/opt/homebrew/bin/blender -b --factory-startup --python <builder.py> [-- <outdir>]` 래퍼 | `blood test` 통과 |
| `stage3/tools/blood/smoke_regress.blood` (116줄) | `stage3/regress.sh` | `bash regress.sh` 실행 + `BASELINE OK (4)` 판정 | `blood run` → `SMOKE_REGRESS OK exit=0 baseline="BASELINE OK (4)"` |

1차분의 `measure_clay_p3_rena.blood`는 그대로 유효하다(§5).

## 9. 3차분 결과 (2026-12-25)

### 9.1 공용 MD5 모듈 — `stage3/tools/blood/md5.blood` (53줄)

- 인수인계 메모는 "Blood std에 md5 없음"이었으나, v0.0.22 `std.sig`에 `fn std.crypto.md5(data: [u8]) -> [u8; 16]`(및 `md5_into`)이 실제로 존재한다(확인: `blood show std.crypto.md5`). 자체 구현 대신 이를 감싸는 공용 모듈로 만들었다.
- 공개 API: `hex([u8])->str`, `hex_str(str)->str`, `file_hex(path)->str needs { std.sys.Fs }`.
- 테스트(3개): `"" → d41d8cd98f00b204e9800998ecf8427e`, `"abc" → 900150983cd24fb0d6963f7d28e17f72`, `"message digest"`·quick brown fox·60바이트 경계 벡터 4종 추가.

### 9.2 measure 9개 이관 (`stage3/tools/blood/measure_*.blood`)

패리티 = `node tools/<원본>.mjs [인자]` 출력 vs `blood run` 출력 `cmp` (0줄 diff, 바이트 동일).

| 신규 Blood (줄) | 원본 mjs | 인자 모드 검증 (Node 바이트) | 상태 |
|---|---|---|---|
| `measure_clay_couple.blood` (1157) | `measure_clay_couple.mjs` | 기본: 3665 B IDENTICAL | 통과 |
| `measure_clay_p2.blood` (1457) | `measure_clay_p2.mjs` | 기본 r2: 12231 B IDENTICAL | 통과 |
| `measure_clay_p3_rena_loop1.blood` (1967) | `measure_clay_p3_rena_loop1.mjs` | 기본(loop1) 6033 B, `b` 6039 B IDENTICAL | 통과 |
| `measure_clay_p3_rena_loop2.blood` (1967) | `measure_clay_p3_rena_loop2.mjs` | 기본(loop2) 6037 B, `b` 6039 B IDENTICAL | 통과 |
| `measure_clay_p3_rena_face1.blood` (2165) | `measure_clay_p3_rena_face1.mjs` | loop1 8030 B, face1 8021 B, b 8036 B, 절대경로 모드 IDENTICAL | 통과 |
| `measure_clay_p3_rena_face2.blood` (2241) | `measure_clay_p3_rena_face2.mjs` | loop1 8373 B, face2 8365 B, b 8379 B IDENTICAL | 통과 |
| `measure_clay_p3_rena_face3.blood` (2563) | `measure_clay_p3_rena_face3.mjs` | loop1 9506 B, face3 9499 B IDENTICAL | 통과 |
| `measure_clay_p3_rena_color1.blood` (2643) | `measure_clay_p3_rena_color1.mjs` | loop1 9543 B, color1 9535 B IDENTICAL | 통과 |
| `measure_clay_p3_rena_face3_turn.blood` (3343) | `measure_clay_p3_rena_face3_turn.mjs` | loop1 10080 B, turn 11015 B, b 10103 B IDENTICAL | 통과 |

- loop1/loop2: `measure_clay_p3_rena_b.blood`의 ides 파싱·read_indices를 재사용해 hairTail v8 블록(plane slice 145평면, 10-slot, clip/hugcheck)을 이관. CLI는 root(argv[0]) + mode(argv[1]), mode=`b`면 rena_proto_b 경로.
- face1/face2/face3/color1/turn은 loop1 계열 리포트를 누적 확장한 원본 구조 그대로 자체 파일로 이관(원본 mjs가 파일마다 복사본이므로 Blood도 동일하게 자기완결 구성). turn의 `JSON.stringify(clipInfo)` 키 순서·숫자/문자열 구분을 그대로 재현.
- color1은 neutral-gray 대체 계약(`COLOR1_EXPECT` 15슬롯)을 그대로 이관.
- **실행 주의(가정)**: 이 Blood v0.0.22에서 `blood run <FILE.blood>`는 같은 패키지의 다른 namespace(md5)를 이름 해석하지 못한다(`unbound_name`). `blood check`는 통과하고, 패키지 디렉터리에서 심볼 엔트리로 실행하면 정상이다. 따라서 MD5를 쓰는 couple/p2/face1/face2/face3/color1/turn은 다음 형태로 실행한다:
  `cd stage3/tools/blood && blood run hwaro_tools.measure_clay_p3_rena_face3.main -- ../.. [arg]`
  (loop1/loop2는 cross-namespace 호출이 없어 파일 경로 실행도 동일 동작한다.)

### 9.3 3차분 최종 검증

- `cd stage3/tools/blood && blood test`: picked 134, executed 94, passed 134, failed 0.
- `cd stage3/blood/control && blood test`: picked 12, passed 12, failed 0.
- `cd stage3 && bash regress.sh`: `BASELINE OK (4)` (4씬 모두 `same`, exit 0).
- `blood run tools/blood/smoke_regress.blood -- .`: `SMOKE_REGRESS OK exit=0 baseline="BASELINE OK (4)"` (직접 실행과 동일한 씬별 same/mp4 해시).
- `git status --short`: 추적 파일 수정 0건(전부 `??` 신규). 원본 Rust/Python/JS/mjs/sh 무수정.

## 10. 4차분 결과 (2026-12-25)

### 10.1 산출물 (전부 신규, 추적 원본 무수정)

| 산출물 | 대응 원본(불변) | 내용 | 검증 |
|---|---|---|---|
| `stage3/tools/blood/make_gltf_fixtures.blood` (828줄) + `zlib_shim.c` + `package.blood` ffi(zlib) | `stage3/tools/make_gltf_fixtures.py` (1,590줄) | 양성 20·음성 19 glTF fixture 생성기. PNG IDAT는 system libz `compress2` C 셰임으로 Python `zlib.compress(…, 9)`와 바이트 일치(Blood `std.compress.deflate`는 다른 스트림) | Python 원본을 임시 경로에서 실행한 산출 39개 GLB와 **바이트 동일**(임시 out vs 원본 39/39 diff 0), md5 assert 테스트 포함 · `blood test` 3/3 |
| `stage3/tools/blood/gltf_coverage_probe.blood` (2,332줄) | `stage3/tools/gltf_coverage_probe.py` (902줄) | Khronos 샘플 10종 GLB 파싱(기능·bbox/auto-fit)·격리 hwarod 기동·소켓 제출/폴링·coverage 요약. HTTP GET은 `/usr/bin/curl`(std에 HTTP/TLS 부재), 데몬 기동은 `/bin/sh` 백그라운드(`std.sys.Process`에 백그라운드 spawn 없음) | 캐시 샘플로 실행: 원본 Python `run/gltf_probe/probe.log`와 `== SUMMARY total=10 render_ok=10 failed=0`, `PASSED/FAILED/FAILURE_CLASSES/AXES`, `ROW`×10, `FEATURES`×10, `JSON_SUMMARY` 블록 **바이트 동일** · 테스트 포함 |
| `stage3/tools/blood/smoke_runner.blood` | `stage3/smoke*.sh` 35개 | 인자 smoke 이름 → `bash <name>.sh` 실행 + 스크립트별 성공 문구(스크립트 grep으로 확정한 35개 표) 검증 | 대표 2개: 원본 직접 실행(rc=0) vs 러너(rc=0) — `smoke.sh` `KIT SMOKE OK`, `smoke_gltf.sh` `== GLTF SMOKE OK`; 종료코드·성공 문구·출력 동일(빌드/렌더 타이밍·pid만 상이) · `blood test` 3/3 |
| `stage3/tools/blood/tear_runner.blood` | `stage3/tear/run.mjs` + `lib/contracts.mjs` (8계약) | determinism·warmCold·ordering·params·cancel·snapshot·concurrency·script 8계약 재구현. 소켓 프레임은 `spike/unix_socket_ping.blood`와 같은 `std.sys.Unix`/`std.sys.Net` 프리미티브, 준비 ping은 `hwaro_tools.spike.unix_socket_ping.ping_path` 재사용. 격리 temp root는 짧은 `TMPDIR/ht-<ns%1e8>`(SUN_LEN 회피), 종료·삭제까지 수행 | `bash tear/run.sh --node` → `TEAR CONTRACT OK (8)`; Blood 러너 → 8/8 ok · `TEAR CONTRACT OK (8)` (rc=0), 잔존 데몬·임시 root 0 · `blood test` 4/4 |

### 10.2 4차분 최종 검증

- `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)` (v0.0.22 고정 유지)
- `cd stage3/tools/blood && blood check .` → `ok: check`
- `cd stage3/tools/blood && blood test` → picked 142, executed 142, passed 142, failed 0, refused 0 (make_gltf_fixtures 3 · gltf_coverage_probe 5 · smoke_runner 3 · tear_runner 4 신규 포함)
- `cd stage3/blood/control && blood test` → picked 12, passed 12, failed 0
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (exit 0); `smoke_regress.blood` → `SMOKE_REGRESS OK exit=0 baseline="BASELINE OK (4)"`
- `git status --short`: 추적 파일 수정 0건(전부 `??` 신규). `git diff --name-only` 비어 있음.

### 10.3 남은 축과 재판정 조건 — 엔진·JS 씬·브라우저·CDP

(e) 엔진·JS 씬·브라우저 축은 이번에도 착수하지 않았다. CDP 스파이크는 API 확인 단계에서 멈췄다:

- Blood v0.0.22 `std` 표면에는 WebSocket·HTTP·TLS **클라이언트가 없다**: `std.sig`의 `^fn std.(http|tls|websocket).` 0건, `ws.*`는 컴파일러 진단 타입(Severity/Stage/Diagnostic/FileSpan)뿐. 네트워크는 `std.sys.Net` TCP/UDP(`socket/connect/send/recv_upto` 등)만 존재.
- 1차 패키지 인덱스(`pkg.sig`)에는 `http`(`request_text`/`ClientFetch`…), `http.tls`, `tls`가 있으나 `blood pkg add http`가 `pkg: authority approval required (no files modified)`로 막힌다(캡스 `Clock,Fs,Net,Process,Random,Scheduler` 승인 + 외부 fetch 필요). WebSocket 관련 API는 서버측 `http.write_websocket_upgrade`/`websocket_accept_key`뿐이고 클라이언트는 없다.
- 이에 CDP(WebSocket 기반 DevTools Protocol) 캡처는 시도하지 않았고, PNG 해시 대조는 미검증으로 남긴다. Node `shorts/clay-night/tools/capture.mjs` 방식(serve + headless Chrome + CDP `Page.captureScreenshot`)은 그대로 유효하다.

재판정 조건 (아래 중 하나라도 해소되면 해당 축부터 재개):

1. **wgpu/GPU 바인딩**: wgpu 31.0.1 / psychoscript 0.10을 Blood에서 호출할 경로 확보(현재 wgpu 심볼 116종 바인딩 부재, Metal C ABI 8x8 readback까지만 확인). v0.0.22 후속 버전 또는 FFI 전략 결정 시 엔진부터 재판정.
2. **PsychoScript 런타임**: 엔진 계층과 별개로 JS 씬 실행이 필요하면 PsychoScript 0.10 호스트 통합(또는 Blood 자체 씬 런타임 대체) 결정.
3. **브라우저/CDP**: WebSocket 클라이언트 확보 — (a) `pkg/http` 승인·fetch 허용으로 `http`+`pkg/tls` 도입, (b) std에 WebSocket/HTTP가 추가된 버전으로 상향, (c) `std.sys.Net` TCP 위에 WebSocket 클라이언트 수기 구현 중 하나를 결정하면 CDP 캡처 PNG 해시 대조(기존 Node capture.mjs 기준)를 재시도한다.
4. 세 조건 모두 미해소인 동안에는 측정·검증 도구·MCP·데몬 프로토콜·glTF 계층(이번까지 이관 완료)까지만 Blood 자산으로 유지하고, 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계로 남긴다.

## 11. 5차분 결과 — 라운드 비교·판정 리포트 파일럿 (2026-12-25, reviewer P0)

### 11.1 산출물 (전부 신규, 추적 원본 무수정)

| 산출물 | 내용 | 검증 |
|---|---|---|
| `stage3/tools/blood/round_report.blood` (1,482줄) | 기존 Blood measure 도구 2개(`measure_clay_p3_rena_face3`·`measure_clay_p3_rena_color1`)를 심볼 엔트리 `blood run hwaro_tools.<ns>.main -- <root> <round>`로 실행해 출력을 파싱하고, 4뷰 PNG md5(스모크 `FIXED_MD5` 고정값 대조)·`result.json` 핵심 필드·형상/색 슬롯 15/15를 대조해 `artifacts/rounds/<a>-<b>.json`을 생성. 누락·불일치가 있으면 FAIL(exit 1), 정상 PASS(exit 0), 미지 라운드 exit 2. 신규 패키지·외부 fetch 없음(md5는 기존 `hwaro_tools.md5` 재사용) | `blood check round_report.blood` → `ok: check`; `blood test` → picked 159, executed 149, passed 159, failed 0, cached 10(신규 테스트 10개 포함) |
| `stage3/artifacts/rounds/face3-color1.json` (14,291 B) | 비교표 JSON: `rounds.face3/color1`(measure 실행·stdout md5·GLB md5·structure·shape 15·color 15·metrics 27·views 4·result_json 핵심 필드), `comparison`(verdict·issues), `visual_history`(시각 판정 대기·반려 이력 유지) | 파일 실재·`comparison.verdict = "PASS"`·`missing_count = 0`·`issues = []` |

### 11.2 실행·검증 (실제 출력)

- `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)` (v0.0.22 고정 유지).
- 실행: `cd stage3/tools/blood && blood run hwaro_tools.round_report.main -- ../.. face3 color1` (exit 0)
  - `ROUND face3 measure_exit=0 glb_md5=46c38f2b13361ae5c290b522cea80f6d prims=15/15 palette=15/15 gate=neutral:ok=true primPosMd5=15/15`
  - `ROUND color1 measure_exit=0 glb_md5=a8789e9c4c693700a2cd78dfad83e60d prims=15/15 palette=15/15 gate=colorContract:ok=true primPosMd5=15/15`
  - `COMPARE shape_identical_primPosMd5=15/15 metrics_identical=27/27 views_md5_match=8/8 missing=0`
  - `ROUND_REPORT OK report=../../artifacts/rounds/face3-color1.json verdict=PASS issues=0`
- 4뷰 PNG md5(8/8 고정값 일치): face3 front `030b103bc7c19e199af39bfc26d136b2`·view34 `49323a82938c8dfe787cb7850b656b15`·side `de2acc7ff12ef3ec6dfde2254d679a03`·back `3173f2223339ac55197446e405689bb5`(= `smoke_teaser_clay_p3_rena_face3.sh` FIXED_MD5), color1 front `81d3f2aa50d38221cb43da3edd73f5ab`·view34 `0f59f9bd534b77742277ee79377c4fac`·side `fcd68b471245fa91a9cf60d65e2cd6dc`·back `2f660eaf0502ff11f71603c4e6568535`(= color1 스모크 FIXED_MD5).
- `result.json` 추출 예: face3 `job_id=j1 session_id=s1 seed=20261222 status=done width=1920 height=1080 frames=4 fps="24/1" frame_pattern=frame_%04d.png render_ms=1401 encode_ms=854 elapsed_ms=2456 texture_bytes=44362408 cap=134217728 js_log_lines=13`, `missing_fields=[]`; color1 `render_ms=1340`, `missing_fields=[]` (render_ms는 실행마다 변동).
- 누락 시 실패(음성 확인): `run/rr_neg_root`에 face3 4뷰 PNG를 뺀 복제 트리로 실행 → `COMPARE ... views_md5_match=4/8 missing=4`, `ROUND_REPORT FAIL ... verdict=FAIL issues=4`, exit 1, issues는 `face3: missing view file artifacts/clay_p3/rena_face3/{front,view34,side,back}_1080p.png` 4건.
- `cd stage3 && bash regress.sh` → 4씬 `same`(`kit/gltf/postfx/texlight`) · `DIFFSCENES` 빈 값 · `BASELINE OK (4)`.
- `git status --short`: 추적 파일 수정 0건(전부 `??` 신규: 본 문서, `stage3/blood/`, `stage3/tools/blood/`, research 2건). `stage3/artifacts/`·`stage3/run/`은 gitignore 대상.

### 11.3 파일럿 과정 기록 (있는 그대로)

- **최초 실행 FAIL(issues=2) → 파서 버그 수정 후 PASS**: 구현 직후 실행은 `missing=2`, `ROUND_REPORT FAIL issues=2`였고 issues는 `face3: metaPrimGate=OK(15 expected OK(15 pairs)`·`color1: metaPrimGate=OK(15 expected OK(15 pairs)` 2건이었다. 원인은 파서가 공백에서 토큰을 절단한 것 — 실제 Blood measure 출력 줄은 ` structure: nodes=1 meshes=1 prims=15 materials=15 images=2 textures=2 pbr_prims=10 normalTextureIndices=[0,1] imagesShared=true metaPrimGate=OK(15 pairs)`(공백 포함)이며, 단위 테스트 fixture는 처음부터 실형식(`OK(15 pairs)`)이었다. `round_report.blood`의 `metaPrimGate` 파싱만 줄 끝까지 읽도록 고쳐 `blood test` 159/159·파일럿 PASS(layout 변경 없음, 다른 .blood 파일 무수정).
- **face3 artifacts 취득(가정)**: 메인 워크트리 `stage3/artifacts/clay_p3/`에는 `rena_color1/`만 있고 `rena_face3/`가 없었다. 기존 사전 빌드 바이너리(`stage3/target/release/hwarod`·`smoke_client`, cargo 빌드 없음·`target/` 무수정)로 `scenes/teaser_clay_p3_rena_face3.js`를 스모크와 동일 파라미터(seed 20261222, 1920x1080, 4 frames)로 렌더해 `artifacts/clay_p3/rena_face3/{front,view34,side,back}_1080p.png`+`result.json`을 생성했다. 4뷰 md5가 face3 스모크 `FIXED_MD5`와 정확히 일치했고, color1도 같은 바이너리로 임시 root(`run/rr_color1_verify_root`)에 재렌더해 기존 color1 아티팩트 md5와 4/4 일치를 확인했다(기존 아티팩트 무변경).
- **시각 반려 이력 유지**: 이 리포트는 기술 대조만 자동화하며 시각 판정을 대체·변경하지 않는다. JSON `visual_history`에 `user_visual_approval="pending"`, color1 블라인드 reviewer 판정(유지 3 true·비악화 3 false·색상 조화 true), 선행 사용자 반려 4~6차(`teaser-clay-rena-round7.md`), color1=회귀 표본(새 디자인 기준 아님)을 그대로 기록했다.

### 11.4 5차분 남은 축 — 중단 기록

- 5차분 검증 확대 축(**smoke 전수 실행·빌더 전수·MCP smoke 동등성**)은 **산출물 없이 중단**됐다(메인 확인). 이번 5차분은 reviewer P0 라운드 비교·판정 리포트 파일럿 1건으로 범위를 한정했고, 위 세 축은 착수하지 않아 산출물·검증 결과가 없다. 재개 시에도 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계로 남긴다.

## 12. 6차분 결과 — 스타일 명세 파일럿: 무광 클레이 cute_v1 C (2026-12-25)

### 12.1 산출물 (전부 신규, 추적 원본 무수정)

| 산출물 | 내용 | 검증 |
|---|---|---|
| `stage3/styles/rena_clay_v1.json` (559줄) | 채택 라운드 cute_v1 C(`candidate_c.png`, md5 `06c9db35a9f6a0614fda26c02e19ac76`) 대상 스타일 명세. 모든 수치 리프 75개에 `{value, source, approval}` — 75개 전부 approved. `toon`·`clay`는 엔진 `ClayCfg`(`engine.rs` `ToonCfg`/`MatCfg`)처럼 독립 블록. `unapproved_dimensions` 11건은 디자인 스펙 §9 미정 치수로 `value: null`·`approval: unapproved`(변환 제외) | `blood run hwaro_tools.style.main -- ../../.. stage3/styles/rena_clay_v1.json verify` → `STYLE_SPEC OK id=rena_clay_v1 issues=0` (leaves=75 approved=75 unapproved_dims=11, md5_declared=md5_actual=06c9db35…) |
| `stage3/tools/blood/style.blood` (1,482줄) | `hwaro_tools.style`: std.json.Cursor 로더·검증(필수 필드 누락, 후보 md5↔실측 파일·generation_record, 미승인 항목 값 보유·확정 입력 사용, 반려 라운드 color1 참조 거부) + 결정적 변환(고정 키 순서, 빌더/씬 입력 형태 + engine_uniform) + symbol 엔트리 `main`(`verify`/`convert`). 기존 `package.blood`·기존 .blood 무수정(모듈 자동 발견) | `blood check .` → `ok: check`; `blood test .` 169/169 (신규 테스트 10개 포함), 연속 2회+추가 2회 모두 169/169 |

### 12.2 명세 출처표 요약

| 항목 | 값 | 출처 | 승인 |
|---|---|---|---|
| 기준 후보 | cute_v1 candidate_c.png, md5 `06c9db35a9f6a0614fda26c02e19ac76` | `docs/design/pilot-12s-v1-design-spec.md:12,76`; `generation_record.md:32` | approved (실측 md5 일치) |
| 생성: model / method / strength / seed | sd_xl_base_1.0_f16.ckpt / text-to-image / 1 / 20261229 | `generation_record.md:17,22,32` | approved |
| 생성: sampler / steps / cfg / seed_mode / batch / size | Euler A / 20 / 7.0 / ScaleAlike / 1 / 1024×1024 | `generation_record.md:18` | approved |
| toon | on=true, bands=3, softness=0.50 | `stage3/scenes/teaser_clay_p3_rena_face3.js:16` (face1·face2 동일) | approved |
| clay | on=true, wrap=0.55, grain=0.050, grain_scale=16, rim=0.30 | 동 `:16` | approved |
| grade | aa=1, exposure=1.12, tonemap=aces, bloom=0, bloomThreshold=0.90, brightness=1.03, contrast=1.06, saturation=1.00, vignette=0.08 | 동 `:18,19` | approved |
| light | dir [-0.45,0.55,0.70], color [1.0,0.98,0.95], intensity 1.25, ambient 0.42, shadow false | 동 `:21` | approved |
| camera | fov=26 (:22), D=1.13·EYE=0.86·LOOK=[0,0.86,0] (:23), D_LOW=0.95·EYE_LOW=0.78·LOOK_LOW=[0,0.78,0] (:24) | 동 `:22-24` | approved(파일럿 구도 인용) |
| clear | [0.070, 0.074, 0.082, 1.0] | 동 `:10` | approved |
| builder palette 11슬롯 | p3_skin `#BEBEBE`/0.88/clay_normal … p3_eye_pupil `#969696`/0.88(face3만; face1·face2는 `#B2B2B2`) … p3_coat `#BEBEBE`/0.90/fiber_normal | `stage3/tools/blender/build_clay_p3_rena_face3.py:53-63` | approved |
| head_normal_strength | 0.65 | 동 `:49` | approved |
| §9 미정 치수 11건 | value=null: 비율(머리/얼굴·목·어깨), 락 개수·굵기, 주근깨 개수·크기, 최종 색상 hex, 최종 카메라 확정, 해상도·폴리곤 예산 | `docs/design/pilot-12s-v1-design-spec.md:90` | unapproved (변환 제외) |

- `approved`는 "디자인 스펙이 확정한 치수"가 아니라 "채택 후보 체인의 기존 구현 파일(빌더·씬·generation_record)에 출처가 있는 파일럿 입력값"이라는 뜻이다(명세 `approval_policy`에 동일 기록). 디자인 스펙 §9가 미정으로 둔 비율·치수·예산은 확정값으로 승격하지 않았고 `unapproved_dimensions`에 null로만 두었다.
- 반려된 선행 게이트 color1은 명세의 어느 참조에도 쓰지 않았다. 검증기는 basis의 round/candidate/file/md5/generation_record에서 color1 토큰·반려 md5(`81d3f2aa…`, `a8789e9c…`)를 발견하면 `rejected round reference`로 거부한다.

### 12.3 검증 (실제 출력)

- `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)`
- `cd stage3/tools/blood && blood check .` → `ok: check`
- `blood test .` 연속 2회: 1회차 `picked=169 executed=169 passed=169 failed=0`; 2회차 `picked=169 executed=12 passed=169 failed=0 cached=157` (추가 2회도 `picked=169 passed=169 failed=0`)
- `blood run hwaro_tools.style.main -- ../../.. stage3/styles/rena_clay_v1.json verify` → `STYLE_SPEC id=rena_clay_v1 schema=hwaro.style/1 leaves=75 approved=75 unapproved_leaves=0 unapproved_dims=11 md5_declared=06c9db35a9f6a0614fda26c02e19ac76 md5_actual=06c9db35a9f6a0614fda26c02e19ac76` / `STYLE_SPEC OK id=rena_clay_v1 issues=0`
- 후보 해시 대조: `md5 candidate_c.png` = `06c9db35a9f6a0614fda26c02e19ac76`(= 명세 basis.md5 = generation_record 후보 표), `shasum -a 256` = `379ad022533ab2f45036868c48d80317a7ab05d74b31d612096eb940160c8576`
- 변환 2회 바이트 동일: `blood run hwaro_tools.style.main -- ../../.. … convert > style_a.json`·`style_b.json` → `cmp` exit 0, `diff | wc -l` = 0, 둘 다 md5 `f65b0832c42bdb97bd95badcb79fbff2`(3,732 B)
- 음성(CLI): basis.file을 color1 경로로 바꾼 명세 → `STYLE_SPEC FAIL id=rena_clay_v1 issues=2` exit 1(`ISSUE rejected round reference in basis.file: …rena_color1/front_1080p.png`), `STYLE_CONVERT FAIL … reason=invalid spec: rejected round reference in basis.file…` exit 1
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (메인 직접 실행 확인)
- `git status --short`: 추적 수정 0건(전부 `??` 신규: 본 문서, `stage3/styles/`, `stage3/tools/blood/`, `stage3/blood/`, research 2건). `git diff --name-only` 0줄.

### 12.4 플레이크 원인과 수정 (6차분 보완, 2026-12-25)

- **증상**: 전체 `blood test .` 실행에서 `hwaro_tools.style.symbol entry main: blood run hwaro_tools.style.main verify and convert twice`가 `1 != 0`로 간헐 실패(단독 실행은 통과).
- **원인**: 스타일 테스트 2개가 같은 고정 디렉터리 `stage3/run/style_test/`에 파일을 쓰고 각자 끝에서 `remove_tree`로 그 디렉터리를 삭제했다. 병렬 실행에서 한 테스트가 디렉터리를 지우면 다른 테스트의 `convert` 출력 쓰기/읽기가 실패해 exit 1이 났다(고정 경로 공유가 원인).
- **수정**(`style.blood` 테스트 2곳만): `std.r#test.TempDir.with_prefix("hwaro-style-conv")` / `("hwaro-style-sym")`로 실행마다 유일한 임시 디렉터리를 만들고(`std.path.join(td.path(), …)`), 테스트 끝에서 `td.close_quiet()`로 정리한다. 공유 고정 경로·`ensure_dir`·`remove_quiet` 헬퍼 제거. 남아 있던 수동 실행 산출물 `stage3/run/style_{a,b,color1}.json`은 삭제했고 `ls stage3/run/style_*` 결과 없음. `rena_clay_v1.json` 값 변경 없음.
- 수정 후 `blood check .` → `ok: check`; `blood test .` 2회 연속(1회차 executed=169, 2회차 executed=12/cached=157) 모두 `passed=169 failed=0`.

### 12.5 남은 축 — 재판정 조건 유지

- §10.3의 재판정 조건(wgpu/GPU 바인딩, PsychoScript 런타임, 브라우저/CDP WebSocket 클라이언트)과 §11.4의 중단 축(smoke 전수·빌더 전수·MCP smoke 동등성)은 **변경 없이 유지**한다. 이번 6차분은 스타일 명세 파일럿 1건만 다뤘고, 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계로 남긴다.
- 미해결로 남기는 것: 스타일 명세→실제 빌더/씬 실행 연결(명세를 빌더·씬에 주입해 렌더하는 단계)은 이번 범위 밖이며, 시각 판정은 사용자 몫이다.

## 13. 5차분 재시도 — smoke 전수 실행 배치1 (2026-12-25)

§11.4에서 산출물 없이 중단된 "smoke 전수 실행" 축을 5개 묶음 배치로 재개했다. 이 절은 그 첫 배치(batch1) 결과다. 신규 산출물은 진행 누적 JSON 1개이며 추적 원본·`smoke_runner.blood`는 수정하지 않았다.

### 13.1 배치1 결과표 (smoke_runner 경유, 실행 순서 고정)

호출: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- <smoke-name> /Users/heojeongho/Desktop/My/hwaro/stage3`

| 스크립트 | rc | 성공 문구(스크립트 출력) | markerFound | SMOKE_RUNNER elapsed_ms | 상태 |
|---|---|---|---|---|---|
| `smoke_postfx.sh` | 0 | `POSTFX SMOKE OK` | true | 6004 | ok |
| `smoke_texlight.sh` | 0 | `== TEXLIGHT SMOKE OK` | true | 3660 | ok |
| `smoke_multitex.sh` | 0 | `== MULTITEX SMOKE OK` | true | 2151 | ok |
| `smoke_scenefinish.sh` | 0 | `SCENEFINISH SMOKE OK` | true | 5071 | ok |
| `smoke_gltfext.sh` | 0 | `GLTFEXT SMOKE OK` | true | 5303 | ok |

- 러너 최종 줄(그대로): `SMOKE_RUNNER OK smoke=smoke_postfx exit=0 marker="POSTFX SMOKE OK" elapsed_ms=6004`, `... smoke=smoke_texlight ... elapsed_ms=3660`, `... smoke=smoke_multitex ... elapsed_ms=2151`, `... smoke=smoke_scenefinish ... elapsed_ms=5071`, `... smoke=smoke_gltfext ... elapsed_ms=5303`
- 스크립트별 성공 문구는 실행 전 각 스크립트에서 grep으로 재확인했다(`smoke_postfx.sh:294`, `smoke_texlight.sh:514`, `smoke_multitex.sh:355`, `smoke_scenefinish.sh:890`, `smoke_gltfext.sh:610`).
- 스크립트별 stdout 전체는 `stage3/artifacts/blood_batches/logs/<name>_runner.log`에 보존(gitignore 대상).
- 스크립트들의 `cargo build --release --bins --examples`는 소스 무변경 no-op 빌드다(4차분 전례와 동일).

### 13.2 대조군 — `smoke_postfx.sh` 원본 직접 실행 vs 러너 경유

| 실행 | rc | 마지막 성공 문구 | mp4 md5 |
|---|---|---|---|
| 원본 직접: `cd stage3 && bash smoke_postfx.sh` (6s) | 0 | `POSTFX SMOKE OK` | `e876a922716d11d0126f0c142c69fdc9` |
| 러너 경유: `blood run hwaro_tools.smoke_runner.main -- smoke_postfx <stage3 abs>` (6s) | 0 | `POSTFX SMOKE OK` + `SMOKE_RUNNER OK ... elapsed_ms=6004` | `e876a922716d11d0126f0c142c69fdc9` |

- 두 로그를 타이밍 줄(`build_ms`/`render_wall_ms`)만 빼고 diff하면 차이는 1줄(`build_ms=577 render_wall_ms=4077` vs `build_ms=503 render_wall_ms=4266`, 같은 줄의 `mp4_bytes=82722 md5=e876a922716d11d0126f0c142c69fdc9` 동일)뿐이다. 종료 코드·성공 문구·산출 mp4 해시가 일치한다.

### 13.3 실행 기록·사용법 확정

- **호출 인자**: `stage3_dir`은 절대 경로(또는 `.`)로 넘긴다. 러너는 `cwd=dir`로 bash를 띄우며 스크립트 인자가 `${dir}/${base}.sh`이므로, `../..` 같은 상대 경로를 넘기면 `bash: ../../smoke_postfx.sh: No such file or directory`(`SMOKE_RUNNER FAIL smoke=smoke_postfx status=code=127 markerFound=false`, rc=1)로 실패한다. 첫 postfx 시도에서 이 사용법 오류를 1회 냈고(스크립트는 실행되지 않음), 절대 경로로 고쳐 5개 전수 실행했다. 러너 코드 결함은 아니므로 `smoke_runner.blood`는 수정하지 않았다.
- **진행 누적 파일**: `stage3/artifacts/blood_batches/smoke_batch1.json` — 스크립트마다 완료 즉시 갱신(이름·rc·markerFound·elapsed_ms·러너 줄·로그 경로). 보고가 유실돼도 이 파일로 진행분을 복원할 수 있다. 같은 폴더 `logs/`에 스크립트별 원문 로그와 `regress.log`.
- **잔여물**: 데몬 프로세스 잔존 없음(기존 `hwarod mcp` 외). `stage3/run/hwaro.sock` 소켓 파일만 남으며(프로세스 없음) smoke 스크립트 자체 동작 범위다.

### 13.4 batch1 최종 확인

- `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)` (v0.0.22 고정).
- 시작 기준선 `cd stage3/tools/blood && blood test .` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157`; 종료 후 재실행도 동일(169/169 유지).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`, `DIFFSCENES` 빈 값, `BASELINE OK (4)` (exit 0).
- `git status --short`: 추적 파일 수정 0건(전부 `??` 신규: 본 문서, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`, research 2건). `git diff --name-only` 0줄. `stage3/artifacts/`는 gitignore 대상.

### 13.5 남은 배치 계획 (잔여 smoke 28개, 35개 중 완료 7 = 4차분 2 + batch1 5)

| 배치 | 대상 smoke (`stage3/smoke_*.sh`) | 수 |
|---|---|---|
| 완료(4차분) | `smoke`, `smoke_gltf` | 2 |
| 완료(batch1) | `smoke_postfx`, `smoke_texlight`, `smoke_multitex`, `smoke_scenefinish`, `smoke_gltfext` | 5 |
| batch2 | `smoke_agentloop`, `smoke_gltf7`, `smoke_gltf8`, `smoke_gltfhard`, `smoke_mcp`, `smoke_pbr9` | 6 |
| batch3 | `smoke_stage10`, `smoke_stage11`, `smoke_teaser_asset`, `smoke_teaser_body`, `smoke_teaser_characters` | 5 |
| batch4 | `smoke_teaser_clay_couple`, `smoke_teaser_clay_jeongho`, `smoke_teaser_clay_p2`, `smoke_teaser_clay_p2_r3`, `smoke_teaser_clay_rena`, `smoke_teaser_free_asset`, `smoke_teaser_rig` | 7 |
| batch5 | `smoke_teaser_clay_p3_rena`, `smoke_teaser_clay_p3_rena_b`, `smoke_teaser_clay_p3_rena_color1`, `smoke_teaser_clay_p3_rena_face1`, `smoke_teaser_clay_p3_rena_face2` | 5 |
| batch6 | `smoke_teaser_clay_p3_rena_face3`, `smoke_teaser_clay_p3_rena_face3_turn`, `smoke_teaser_clay_p3_rena_face_base`, `smoke_teaser_clay_p3_rena_loop1`, `smoke_teaser_clay_p3_rena_loop2` | 5 |

- 각 배치도 같은 방식으로 `stage3/artifacts/blood_batches/smoke_batch<N>.json`에 스크립트 완료 즉시 누적하고, 실패는 중단하지 않고 사유를 기록한 뒤 나머지를 계속한다. 배치별 완료 후 `regress.sh`·`blood test .`·`git status`(추적 수정 0) 확인을 반복한다.
- §10.3 재판정 조건과 §11.4의 나머지 중단 축(빌더 전수·MCP smoke 동등성)은 변경 없이 유지한다. 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.

## 14. 5차분 재시도 — smoke 전수 실행 배치2 (2026-12-25)

§13의 배치 계획을 이어 배치2 5개를 러너 경유로 실행했다. 실행 순서는 고정: `smoke_gltf7.sh` → `smoke_gltf8.sh` → `smoke_gltfhard.sh` → `smoke_pbr9.sh` → `smoke_stage10.sh`. 신규 산출물은 진행 누적 JSON 1개와 로그이며 추적 원본·`smoke_runner.blood`는 수정하지 않았다(결함 없음).

### 14.1 배치2 결과표 (smoke_runner 경유, 실행 순서 고정)

호출: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- <smoke-name> /Users/heojeongho/Desktop/My/hwaro/stage3`

| 스크립트 | rc | 성공 문구(스크립트 출력) | markerFound | SMOKE_RUNNER elapsed_ms | 상태 |
|---|---|---|---|---|---|
| `smoke_gltf7.sh` | 0 | `GLTF7 SMOKE OK` | true | 2513 | ok |
| `smoke_gltf8.sh` | 0 | `GLTF8 SMOKE OK` | true | 4798 (1차) / 3879 (대조 재실행) | ok |
| `smoke_gltfhard.sh` | 0 | `GLTFHARD SMOKE OK` | true | 2211 | ok |
| `smoke_pbr9.sh` | 0 | `PBR9 SMOKE OK` | true | 4912 | ok |
| `smoke_stage10.sh` | 0 | `STAGE10 SMOKE OK` | true | 3896 | ok |

- 러너 최종 줄(그대로): `SMOKE_RUNNER OK smoke=smoke_gltf7 exit=0 marker="GLTF7 SMOKE OK" elapsed_ms=2513`, `SMOKE_RUNNER OK smoke=smoke_gltf8 exit=0 marker="GLTF8 SMOKE OK" elapsed_ms=4798`, `SMOKE_RUNNER OK smoke=smoke_gltfhard exit=0 marker="GLTFHARD SMOKE OK" elapsed_ms=2211`, `SMOKE_RUNNER OK smoke=smoke_pbr9 exit=0 marker="PBR9 SMOKE OK" elapsed_ms=4912`, `SMOKE_RUNNER OK smoke=smoke_stage10 exit=0 marker="STAGE10 SMOKE OK" elapsed_ms=3896`
- 성공 문구는 실행 전 grep으로 재확인했다(`smoke_gltf7.sh:536`, `smoke_gltf8.sh:459`, `smoke_gltfhard.sh:649`, `smoke_pbr9.sh:776`, `smoke_stage10.sh:265`).
- 스크립트별 stdout 전체는 `stage3/artifacts/blood_batches/logs/<name>_runner.log`에 보존, 누적 기록은 `stage3/artifacts/blood_batches/smoke_batch2.json`.
- `smoke_gltfhard.sh`의 Khronos 샘플 캐시: 리포 로컬 `assets/BoxTextured.glb`(md5 `81b635f879b8095e5eba7d255cabb3ab`, 스크립트 기대값과 일치)·`assets/BoxAnimated.glb`(md5 `98dc0ea4fd7fd556ff1c250d5dd2087b`)가 이미 존재하고 스크립트에 네트워크 취득 줄(curl/wget/http)이 없어 오프라인으로 통과했다(스크립트 내 md5 보존 검사 ok).

### 14.2 대조군 — `smoke_gltf8.sh` 원본 직접 실행 vs 러너 경유

| 실행 | rc | 마지막 성공 문구 | mp4 md5 | 프레임 PNG md5 |
|---|---|---|---|---|
| 원본 직접: `cd stage3 && bash smoke_gltf8.sh` (4s) | 0 | `GLTF8 SMOKE OK` | `d9b1b997b6e42faca7c6d460d4b838cc` | 9/9 줄 동일(`t0=607e886e...`) |
| 러너 경유: `blood run hwaro_tools.smoke_runner.main -- smoke_gltf8 <stage3 abs>` | 0 | `GLTF8 SMOKE OK` + `SMOKE_RUNNER OK ... elapsed_ms=3879` | `d9b1b997b6e42faca7c6d460d4b838cc` | 9/9 줄 동일(`t0=607e886e...`) |

- 두 로그를 러너 마지막 줄만 빼고 diff하면 차이는 5~7행의 데몬 pid·`elapsed_ms`/`t_ms`뿐이다(8줄 diff = 3줄 교체). 종료 코드·성공 문구·mp4 해시·프레임 md5 줄이 일치한다.
- 대조 재실행이 `gltf8_runner.log`를 덮어썼으므로(3879ms), batch2 JSON의 배치 항목에는 1차 러너 줄(4798ms)과 `first_run_runner_line`을 함께 남겼다.

### 14.3 batch2 최종 확인

- 시작·종료 기준선 `cd stage3/tools/blood && blood test .` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157` (169/169 유지).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`, `DIFFSCENES` 빈 값, `BASELINE OK (4)` (exit 0, 3s).
- `git status --short`: 추적 파일 수정 0건(전부 `??`: 본 문서, research 2건, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`). `git diff --name-only` 0줄.
- 데몬 잔존 없음(기존 `hwarod mcp` 외). `stage3/run/hwaro.sock` 정적 파일은 배치2 시작 전부터 있던 것(프로세스 없음)이고 스크립트별 소켓은 각 스크립트가 정리했다.

### 14.4 남은 배치 계획 (잔여 smoke 23개, 35개 중 완료 12 = 4차분 2 + batch1 5 + batch2 5)

| 배치 | 대상 smoke (`stage3/smoke_*.sh`) | 수 |
|---|---|---|
| 완료(4차분) | `smoke`, `smoke_gltf` | 2 |
| 완료(batch1) | `smoke_postfx`, `smoke_texlight`, `smoke_multitex`, `smoke_scenefinish`, `smoke_gltfext` | 5 |
| 완료(batch2) | `smoke_gltf7`, `smoke_gltf8`, `smoke_gltfhard`, `smoke_pbr9`, `smoke_stage10` | 5 |
| batch3 | `smoke_agentloop`, `smoke_mcp`, `smoke_stage11` | 3 |
| batch4 | `smoke_teaser_asset`, `smoke_teaser_body`, `smoke_teaser_characters`, `smoke_teaser_free_asset` | 4 |
| batch5 | `smoke_teaser_clay_couple`, `smoke_teaser_clay_jeongho`, `smoke_teaser_clay_p2`, `smoke_teaser_clay_p2_r3`, `smoke_teaser_clay_rena`, `smoke_teaser_rig` | 6 |
| batch6 | `smoke_teaser_clay_p3_rena`, `smoke_teaser_clay_p3_rena_b`, `smoke_teaser_clay_p3_rena_color1`, `smoke_teaser_clay_p3_rena_face1`, `smoke_teaser_clay_p3_rena_face2` | 5 |
| batch7 | `smoke_teaser_clay_p3_rena_face3`, `smoke_teaser_clay_p3_rena_face3_turn`, `smoke_teaser_clay_p3_rena_face_base`, `smoke_teaser_clay_p3_rena_loop1`, `smoke_teaser_clay_p3_rena_loop2` | 5 |

- `smoke_teaser_clay_p2_r3`는 러너 마커가 `smoke_teaser_clay_p2`와 같은 `CLAY P2 SMOKE OK`다(`smoke_runner.blood` `marker_for` 확인).
- §13.5의 batch2 초안(6개: agentloop·gltf7·gltf8·gltfhard·mcp·pbr9)과 달리, 배치2는 지시된 고정 순서 5개(gltf7→gltf8→gltfhard→pbr9→stage10)로 실행했고 `smoke_agentloop`·`smoke_mcp`는 batch3로, `smoke_stage10`은 batch2로 옮겼다.
- 각 배치도 같은 방식으로 `smoke_batch<N>.json`에 스크립트 완료 즉시 누적하고, 실패는 중단하지 않고 사유를 기록한 뒤 계속한다. 배치별 완료 후 `regress.sh`·`blood test .`·`git status`(추적 수정 0) 확인을 반복한다.
- §10.3 재판정 조건과 §11.4의 나머지 중단 축(빌더 전수·MCP smoke 동등성)은 변경 없이 유지한다. 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.

## 15. 5차분 재시도 — smoke 전수 실행 배치3 (2026-12-25)

§14의 배치 계획을 이어 배치3 5개를 러너 경유로 실행했다. 실행 순서 고정: `smoke_stage11.sh` → `smoke_agentloop.sh` → `smoke_mcp.sh` → `smoke_teaser_asset.sh` → `smoke_teaser_body.sh`. 신규 산출물은 진행 누적 JSON 1개(`stage3/artifacts/blood_batches/smoke_batch3.json`)와 `logs/`이며 추적 원본·`smoke_runner.blood`는 수정하지 않았다(결함 없음).

### 15.1 배치3 결과표 (smoke_runner 경유, 실행 순서 고정)

호출: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- <smoke-name> /Users/heojeongho/Desktop/My/hwaro/stage3`

| 스크립트 | rc | 성공 문구(스크립트 출력) | markerFound | SMOKE_RUNNER elapsed_ms | 상태 |
|---|---|---|---|---|---|
| `smoke_stage11.sh` | 0 | `STAGE11 SMOKE OK` | true | 6441 | ok |
| `smoke_agentloop.sh` | 0 | `AGENTLOOP SMOKE OK pass=21 fail=0` | true | 7657 | ok |
| `smoke_mcp.sh` | 0 | `MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1` | true | 26060 | ok |
| `smoke_teaser_asset.sh` | 0 | `TEASER ASSET OK` | true | 5344 | ok |
| `smoke_teaser_body.sh` | 1 | `TEASER BODY FAILED (4 check(s))` | false | 8869 | failed (미확인) |

- 러너 최종 줄(그대로): `SMOKE_RUNNER OK smoke=smoke_stage11 exit=0 marker="STAGE11 SMOKE OK" elapsed_ms=6441`, `SMOKE_RUNNER OK smoke=smoke_agentloop exit=0 marker="AGENTLOOP SMOKE OK" elapsed_ms=7657`, `SMOKE_RUNNER OK smoke=smoke_mcp exit=0 marker="MCP SMOKE OK pass=10 fail=0" elapsed_ms=26060`, `SMOKE_RUNNER OK smoke=smoke_teaser_asset exit=0 marker="TEASER ASSET OK" elapsed_ms=5344`, `SMOKE_RUNNER FAIL smoke=smoke_teaser_body status=code=1 markerFound=false elapsed_ms=8869`.
- 성공 문구는 실행 전 grep으로 재확인했다(`smoke_stage11.sh:374`, `smoke_agentloop.sh:70`, `smoke_mcp.sh:110`·`:121`, `smoke_teaser_asset.sh:173`, `smoke_teaser_body.sh:339`).
- 스크립트별 stdout 전체는 `stage3/artifacts/blood_batches/logs/`(`stage11_runner.log`, `stage11_direct.log`, `agentloop_runner.log`, `mcp_runner.log`, `teaser_asset_runner.log`, `teaser_body_runner.log`, `regress.log`)에 보존.
- `smoke_agentloop.sh`·`smoke_mcp.sh`는 MCP E2E 포함으로 각각 7.7s·26.1s 걸렸고 타임아웃 없이 1회차 통과했다. `smoke_mcp.sh`는 run1/run2 MP4 md5(`aad847a858c42ead5cfe277df2d9ea18`)가 일치했다.
- `smoke_teaser_asset.sh`: Blender 5.3.0 헤드리스가 `assets/teaser/clay_matrioshka.glb`를 결정론적으로 재빌드(md5 `325549f2a6281c01dffb3c909fc5d8b7`, 2회 빌드 동일)했고, 재빌드 결과가 추적 중인 원본과 바이트 동일(git status 무변경)했다.
- **`smoke_teaser_body.sh` 실패(미확인)**: Blender 빌드 2회가 모두 `FileNotFoundError: stage3/run/teaser_body_src/mpfb2/src/mpfb/data/3dobjs/base.obj`로 실패했다. 해당 경로는 gitignored `run/` 아래 MPFB2 소스(고정 커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`) 전제이며 디렉터리 자체가 없고, hwaro 안에 사본이 없으며 스모크·빌드 스크립트에 네트워크 취득 로직도 없다. 이로 인한 FAIL 4건: `blender build 1 failed`, `blender build 2 failed`, `glb md5 mismatch jeongho: assets=499e21407feb177ebfb76efb23c65631 build1= build2=`, `glb md5 mismatch lena: assets=7f516708f633ede57015832f00d19d58 build1= build2=`. 기존 body GLB(`jeongho_body.glb`·`lena_body.glb`)는 존재하며 렌더·검증 파트는 전부 통과했다(13/13 프레임 1920x1080, 2회 렌더 13/13 md5 동일, 13샷 고유, 픽셀 검사 ok, `result.json` status=done, 데몬 종료·소켓 제거). 에셋 부재가 아니라 **재빌드 전제(MPFB2 소스) 부재**가 원인이며, 허용 범위 밖 소스 확보가 필요해 우회하지 않고 failed/미확인으로 분리했다.

### 15.2 대조군 — `smoke_stage11.sh` 원본 직접 실행 vs 러너 경유

| 실행 | rc | 마지막 성공 문구 | 1080p 산출 md5 줄 |
|---|---|---|---|
| 원본 직접: `cd stage3 && bash smoke_stage11.sh` (5s) | 0 | `STAGE11 SMOKE OK` | `md5=1830b4d1da2478a91f75a713dd2a2b74 ... render_ms=126/132 avg=129 texture_bytes=24930304` |
| 러너 경유: `blood run hwaro_tools.smoke_runner.main -- smoke_stage11 <stage3 abs>` | 0 | `STAGE11 SMOKE OK` + `SMOKE_RUNNER OK ... elapsed_ms=6441` | `md5=1830b4d1da2478a91f75a713dd2a2b74 ... render_ms=127/122 avg=124 texture_bytes=24930304` |

- 두 로그를 러너 마지막 줄만 빼고 diff하면 차이는 3줄 교체(3행 데몬 pid 97464 vs 99598, 75행 perf reference `render_ms=74` vs `102`, 78행 hd `render_ms=127/122` vs `126/132`)뿐이다. 종료 코드·성공 문구·1080p 산출 md5(`1830b4d1da2478a91f75a713dd2a2b74`)가 일치한다.

### 15.3 batch3 최종 확인

- 시작·종료 기준선 `cd stage3/tools/blood && blood test .` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157` (169/169 유지).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`, `DIFFSCENES` 빈 값, `BASELINE OK (4)` (exit 0, 3s).
- `git status --short`: 추적 파일 수정 0건(전부 `??`: 본 문서, research 2건, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`). `git diff --name-only` 0줄.
- 배치3 실행 네임스페이스(`run/mcp_root*`, `run/agentloop_root`, `run/stage11_*`, `run/teaser_*`)에 데몬 잔존 없음. 시작 전부터 있던 opencode 서비스 자식 `hwarod mcp` 7개(11:34)는 건드리지 않았다. 실행 중 12:08:07에 8번째 `hwarod mcp`(cwd `stage3/artifacts/pilot_12s_v1/design_reconfirm/local_transfer_v2`)가 나타났으나 다른 opencode 세션 소속으로 배치3 산출 네임스페이스와 무관하다. `stage3/run/hwaro.sock` 정적 파일은 배치3 전부터 있던 것(프로세스 없음).

### 15.4 남은 배치 계획 (잔여 smoke 18개, 35개 중 완료 16 + 미확인 1 = 4차분 2 + batch1 5 + batch2 5 + batch3 4)

| 배치 | 대상 smoke (`stage3/smoke_*.sh`) | 수 |
|---|---|---|
| 완료(4차분) | `smoke`, `smoke_gltf` | 2 |
| 완료(batch1) | `smoke_postfx`, `smoke_texlight`, `smoke_multitex`, `smoke_scenefinish`, `smoke_gltfext` | 5 |
| 완료(batch2) | `smoke_gltf7`, `smoke_gltf8`, `smoke_gltfhard`, `smoke_pbr9`, `smoke_stage10` | 5 |
| 완료(batch3) | `smoke_stage11`, `smoke_agentloop`, `smoke_mcp`, `smoke_teaser_asset` | 4 |
| 미확인(batch3) | `smoke_teaser_body` — MPFB2 소스 `stage3/run/teaser_body_src/mpfb2`(커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`) 복원 후 재실행 필요 | 1 |
| batch4 | `smoke_teaser_characters`, `smoke_teaser_free_asset`, `smoke_teaser_rig`, `smoke_teaser_clay_couple`, `smoke_teaser_clay_jeongho`, `smoke_teaser_clay_p2` | 6 |
| batch5 | `smoke_teaser_clay_p2_r3`, `smoke_teaser_clay_rena`, `smoke_teaser_clay_p3_rena`, `smoke_teaser_clay_p3_rena_b`, `smoke_teaser_clay_p3_rena_color1`, `smoke_teaser_clay_p3_rena_face1` | 6 |
| batch6 | `smoke_teaser_clay_p3_rena_face2`, `smoke_teaser_clay_p3_rena_face3`, `smoke_teaser_clay_p3_rena_face3_turn`, `smoke_teaser_clay_p3_rena_face_base`, `smoke_teaser_clay_p3_rena_loop1`, `smoke_teaser_clay_p3_rena_loop2` | 6 |

- §14.4의 batch4~7 초안(4+6+5+5)을 잔여 18개를 batch4~6 각 6개로 다시 나눴다. 티저 클레이 스크립트들도 Blender 재빌드를 포함하면 `run/teaser_*_src` 계열 전제가 없어 같은 유형으로 실패할 수 있으니, 각 배치 실행 전에 스크립트별 사전 경로를 확인하고 실패는 중단 없이 사유 기록 후 계속한다.
- `smoke_teaser_body`는 전제 소스 복원 전까지 미확인으로 남기고, 복원되면 단독 재실행 후 `smoke_batch3.json`·본 절을 갱신한다.
- 각 배치도 같은 방식으로 `smoke_batch<N>.json`에 스크립트 완료 즉시 누적하고, 실패는 중단하지 않고 사유를 기록한 뒤 계속한다. 배치별 완료 후 `regress.sh`·`blood test .`·`git status`(추적 수정 0) 확인을 반복한다.
- §10.3 재판정 조건과 §11.4의 나머지 중단 축(빌더 전수·MCP smoke 동등성)은 변경 없이 유지한다. 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.

## 16. 5차분 재시도 — smoke 전수 실행 배치4 (2026-12-25)

§15의 배치 계획을 이어 배치4 6개를 러너 경유로 실행했다. 실행 순서 고정: `smoke_teaser_characters.sh` → `smoke_teaser_free_asset.sh` → `smoke_teaser_rig.sh` → `smoke_teaser_clay_couple.sh` → `smoke_teaser_clay_jeongho.sh` → `smoke_teaser_clay_p2.sh`. 신규 산출물은 진행 누적 JSON 1개(`stage3/artifacts/blood_batches/smoke_batch4.json`)와 `logs/`이며 추적 원본·`smoke_runner.blood`는 수정하지 않았다(결함 없음).

### 16.1 배치4 결과표 (smoke_runner 경유, 실행 순서 고정)

호출: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- <smoke-name> /Users/heojeongho/Desktop/My/hwaro/stage3`

| 스크립트 | rc | 성공 문구(스크립트 출력) | markerFound | SMOKE_RUNNER elapsed_ms | 상태 |
|---|---|---|---|---|---|
| `smoke_teaser_characters.sh` | 0 | `TEASER CHARACTERS OK` | true | 2781 | ok |
| `smoke_teaser_free_asset.sh` | 1 | `== TEASER FREE ASSET FAILED: missing input source` | false | 9 | failed (미확인) |
| `smoke_teaser_rig.sh` | 0 | `TEASER RIG OK` | true | 4215 | ok |
| `smoke_teaser_clay_couple.sh` | 0 | `CLAY COUPLE SMOKE OK` | true | 5812 | ok |
| `smoke_teaser_clay_jeongho.sh` | 0 | `CLAY JEONGHO SMOKE OK` | true | 11824 | ok |
| `smoke_teaser_clay_p2.sh` | 0 | `CLAY P2 SMOKE OK` | true | 6123 | ok |

- 러너 최종 줄(그대로): `SMOKE_RUNNER OK smoke=smoke_teaser_characters exit=0 marker="TEASER CHARACTERS OK" elapsed_ms=2781`, `SMOKE_RUNNER FAIL smoke=smoke_teaser_free_asset status=code=1 markerFound=false elapsed_ms=9`, `SMOKE_RUNNER OK smoke=smoke_teaser_rig exit=0 marker="TEASER RIG OK" elapsed_ms=4215`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_couple exit=0 marker="CLAY COUPLE SMOKE OK" elapsed_ms=5812`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_jeongho exit=0 marker="CLAY JEONGHO SMOKE OK" elapsed_ms=11824`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p2 exit=0 marker="CLAY P2 SMOKE OK" elapsed_ms=6123`.
- 성공 문구는 실행 전 grep으로 재확인했다(`smoke_teaser_characters.sh:136`, `smoke_teaser_free_asset.sh:219`, `smoke_teaser_rig.sh:218`, `smoke_teaser_clay_couple.sh:250`, `smoke_teaser_clay_jeongho.sh:192`, `smoke_teaser_clay_p2.sh:304`).
- 스크립트별 stdout 전체는 `stage3/artifacts/blood_batches/logs/`(`teaser_characters_runner.log`, `teaser_free_asset_runner.log`, `teaser_rig_runner.log`, `teaser_clay_couple_runner.log`, `teaser_clay_jeongho_runner.log`, `teaser_clay_jeongho_direct.log`, `teaser_clay_p2_runner.log`, `regress.log`)에 보존.
- `smoke_teaser_characters.sh`: 5프레임 1280x720, 2회 렌더 md5 동일(`t0=e6a601f7…`, `t1=016c598d…`, `t2=722de8e7…`, `t3=7eaef96a…`, `t4=a0d78619…`), `TEASER CHARACTERS OK`.
- **`smoke_teaser_free_asset.sh` 실패(미확인)**: 입력 소스 `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` 부재로 0단계에서 즉시 종료했다(rc=1, 9ms). 스크립트는 이 경로 아래 CC0 Poly Haven Lantern_01 1k glTF(+bin+텍스처)를 전제하며, gitignored `run/teaser_free_src/` 디렉터리 자체가 없고 hwaro 안에 `Lantern_01` 사본이 없으며(`find -iname` 0건) 스크립트에 네트워크 취득 로직도 없다. Blender·렌더 단계 전에 중단되어 `assets/teaser/free_lantern.glb`(md5 `01cad277a5d5d24dc28a7121807d7b5c`)는 변경되지 않았다. 소스 취득은 허용 범위 밖이라 우회하지 않고 failed/미확인으로 분리했다.
- `smoke_teaser_rig.sh`: Blender 5.3.0이 `assets/teaser/clay_test_character.glb`를 2회 결정론적으로 재빌드(md5 `17c11ec89a1d527874d5a55fb40238f0`, bytes 122676, 재빌드 전 md5와 동일)했고 5프레임 1280x720 2회 렌더 동일, `TEASER RIG OK`.
- `smoke_teaser_clay_couple.sh`: 7프레임 1920x1080, 2회 렌더 md5 동일, 고정 md5 7/7 일치(`5ffc5c40…`, `26349ed5…`, `19bff5d1…`, `88fdafec…`, `264efca2…`, `0ae2efff…`, `bbf8711f…`), `CLAY COUPLE SMOKE OK`.
- `smoke_teaser_clay_jeongho.sh`: Blender 5.3.0이 `assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`를 2회 결정론적으로 재빌드(glb md5 `5a78314921c821a47195d180238dea90`, checks=25_all_pass)했고 재빌드 결과가 추적 중인 원본과 바이트 동일(git 무변경), 1080p 2회 렌더 md5 `ac4190696fb029fec6e9b9f5c5e6a741` 동일, `CLAY JEONGHO SMOKE OK`.
- `smoke_teaser_clay_p2.sh`: 원본 4 + P2 r1/r2 4 GLB md5 불변식 8/8 통과(prim gate 포함), 9프레임 1920x1080 2회 렌더 md5 동일·9샷 고유, `texture_bytes=63888720`, `CLAY P2 SMOKE OK`.

### 16.2 대조군 — `smoke_teaser_clay_jeongho.sh` 원본 직접 실행 vs 러너 경유

| 실행 | rc | 마지막 성공 문구 | 빌드 md5 / 1080p 렌더 md5 |
|---|---|---|---|
| 원본 직접: `cd stage3 && bash smoke_teaser_clay_jeongho.sh` (12s) | 0 | `CLAY JEONGHO SMOKE OK` | glb `5a78314921c821a47195d180238dea90`, 1080p `ac4190696fb029fec6e9b9f5c5e6a741` (`render_ms=145/140 texture_bytes=27773608`) |
| 러너 경유: `blood run hwaro_tools.smoke_runner.main -- smoke_teaser_clay_jeongho <stage3 abs>` | 0 | `CLAY JEONGHO SMOKE OK` + `SMOKE_RUNNER OK ... elapsed_ms=11824` | glb `5a78314921c821a47195d180238dea90`, 1080p `ac4190696fb029fec6e9b9f5c5e6a741` (`render_ms=147/131 texture_bytes=27773608`) |

- 두 로그(18줄 vs 19줄)를 diff하면 차이는 3줄 교체(9행 소켓 pid 2771 vs 2239, 11행 데몬 pid 2818 vs 2296, 16행 `render_ms=145/140` vs `147/131`)와 러너 마지막 줄 1줄 추가뿐이다. 종료 코드·성공 문구·빌드 md5·1080p 렌더 md5가 일치한다.

### 16.3 batch4 최종 확인

- 시작·종료 기준선 `cd stage3/tools/blood && blood test .` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157` (169/169 유지).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`, `DIFFSCENES` 빈 값, `BASELINE OK (4)` (exit 0, 3s).
- `git status --short`: 추적 파일 수정 0건(전부 `??`: 본 문서, research 2건, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`). `git diff --name-only` 0줄. Blender 재빌드 대상 추적 파일 5개(`clay_test_character.glb`, `jeongho_clay.glb`, `build_meta.json`, `README.md`, `free_lantern.glb`) 모두 실행 전후 md5 동일(바이트 동일).
- 데몬 잔존 없음: 배치4 실행 중 띄운 데몬·Blender 프로세스 0, `/tmp/clay_*_smoke_*.sock`·`run/teaser_{rig,chars,free}.sock` 모두 제거됨. 시작 전부터 있던 `hwarod mcp` 8개(PID 70849..70894, 97346)는 그대로이며 배치4 네임스페이스와 무관하다. `stage3/run/hwaro.sock` 정적 파일은 배치4 전부터 있던 것(프로세스 없음).

### 16.4 남은 배치 계획 (잔여 smoke 12개, 35개 중 완료 21 + 미확인 2 = 4차분 2 + batch1 5 + batch2 5 + batch3 4 + batch4 5)

| 배치 | 대상 smoke (`stage3/smoke_*.sh`) | 수 |
|---|---|---|
| 완료(4차분) | `smoke`, `smoke_gltf` | 2 |
| 완료(batch1) | `smoke_postfx`, `smoke_texlight`, `smoke_multitex`, `smoke_scenefinish`, `smoke_gltfext` | 5 |
| 완료(batch2) | `smoke_gltf7`, `smoke_gltf8`, `smoke_gltfhard`, `smoke_pbr9`, `smoke_stage10` | 5 |
| 완료(batch3) | `smoke_stage11`, `smoke_agentloop`, `smoke_mcp`, `smoke_teaser_asset` | 4 |
| 완료(batch4) | `smoke_teaser_characters`, `smoke_teaser_rig`, `smoke_teaser_clay_couple`, `smoke_teaser_clay_jeongho`, `smoke_teaser_clay_p2` | 5 |
| 미확인(batch3) | `smoke_teaser_body` — MPFB2 소스 `stage3/run/teaser_body_src/mpfb2`(커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`) 복원 후 단독 재실행 필요 | 1 |
| 미확인(batch4) | `smoke_teaser_free_asset` — CC0 Poly Haven Lantern_01 1k glTF 소스 `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` 복원 후 단독 재실행 필요 | 1 |
| batch5 | `smoke_teaser_clay_p2_r3`, `smoke_teaser_clay_rena`, `smoke_teaser_clay_p3_rena`, `smoke_teaser_clay_p3_rena_b`, `smoke_teaser_clay_p3_rena_color1`, `smoke_teaser_clay_p3_rena_face1` | 6 |
| batch6 | `smoke_teaser_clay_p3_rena_face2`, `smoke_teaser_clay_p3_rena_face3`, `smoke_teaser_clay_p3_rena_face3_turn`, `smoke_teaser_clay_p3_rena_face_base`, `smoke_teaser_clay_p3_rena_loop1`, `smoke_teaser_clay_p3_rena_loop2` | 6 |

- `smoke_teaser_body` 보류 사유 재기재: Blender 재빌드 전제인 MPFB2 소스(`run/teaser_body_src/mpfb2/src/mpfb/data/3dobjs/base.obj`, 커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`)가 gitignored `run/` 아래에 없고 hwaro 안에 사본·네트워크 취득 로직이 없어 미확인이다(렌더 파트 13/13은 통과). 소스 복원 후 단독 재실행한다.
- `smoke_teaser_free_asset` 보류 사유: 위 16.1과 같이 CC0 Poly Haven Lantern_01 1k glTF 원본 소스(`run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` + bin + 텍스처)가 없어 0단계에서 중단됐다. 소스 복원 후 단독 재실행한다.
- `smoke_teaser_clay_p2_r3`는 러너 마커가 `smoke_teaser_clay_p2`와 같은 `CLAY P2 SMOKE OK`다(`smoke_runner.blood` `marker_for` 확인).
- 남은 12개는 위 batch5·batch6 각 6개로 확정했다. 각 배치 실행 전 스크립트별 사전 경로(빌드 스크립트·소스·에셋)를 확인하고, 실패는 중단 없이 사유 기록 후 계속한다. 각 배치 완료 후 `regress.sh`·`blood test .`·`git status`(추적 수정 0) 확인을 반복한다.
- §10.3 재판정 조건과 §11.4의 나머지 중단 축(빌더 전수·MCP smoke 동등성)은 변경 없이 유지한다. 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.

## 17. 5차분 재시도 — smoke 전수 실행 배치5 (2026-12-25)

§16.4의 배치5 6개를 러너 경유로 실행했다. 실행 순서 고정: `smoke_teaser_clay_p2_r3.sh` → `smoke_teaser_clay_rena.sh` → `smoke_teaser_clay_p3_rena.sh` → `smoke_teaser_clay_p3_rena_b.sh` → `smoke_teaser_clay_p3_rena_color1.sh` → `smoke_teaser_clay_p3_rena_face1.sh`. 신규 산출물은 진행 누적 JSON 1개(`stage3/artifacts/blood_batches/smoke_batch5.json`)와 `logs/`이며 추적 원본·`smoke_runner.blood`는 수정하지 않았다(결함 없음).

### 17.1 배치5 결과표 (smoke_runner 경유, 실행 순서 고정)

호출: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- <smoke-name> /Users/heojeongho/Desktop/My/hwaro/stage3`

| 스크립트 | rc | 성공 문구(스크립트 출력) | markerFound | SMOKE_RUNNER elapsed_ms | 상태 |
|---|---|---|---|---|---|
| `smoke_teaser_clay_p2_r3.sh` | 0 | `CLAY P2 SMOKE OK` | true | 7048 | ok |
| `smoke_teaser_clay_rena.sh` | 0 | `CLAY RENA SMOKE OK` | true | 14427 | ok |
| `smoke_teaser_clay_p3_rena.sh` | 0 | `CLAY P3 RENA PROTO SMOKE OK` | true | 3430 | ok |
| `smoke_teaser_clay_p3_rena_b.sh` | 0 | `CLAY P3 RENA PROTO B SMOKE OK` | true | 3328 | ok |
| `smoke_teaser_clay_p3_rena_color1.sh` | 0 | `CLAY P3 RENA COLOR1 SMOKE OK` | true | 4769 | ok |
| `smoke_teaser_clay_p3_rena_face1.sh` | 0 | `CLAY P3 RENA FACE1 SMOKE OK` | true | 4225 | ok |

- 러너 최종 줄(그대로): `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p2_r3 exit=0 marker="CLAY P2 SMOKE OK" elapsed_ms=7048`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_rena exit=0 marker="CLAY RENA SMOKE OK" elapsed_ms=14427`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena exit=0 marker="CLAY P3 RENA PROTO SMOKE OK" elapsed_ms=3430`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_b exit=0 marker="CLAY P3 RENA PROTO B SMOKE OK" elapsed_ms=3328`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_color1 exit=0 marker="CLAY P3 RENA COLOR1 SMOKE OK" elapsed_ms=4769`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_face1 exit=0 marker="CLAY P3 RENA FACE1 SMOKE OK" elapsed_ms=4225`.
- 성공 문구는 실행 전 grep으로 재확인했다(`smoke_teaser_clay_p2_r3.sh:311`, `smoke_teaser_clay_rena.sh:189`, `smoke_teaser_clay_p3_rena.sh:272`, `smoke_teaser_clay_p3_rena_b.sh:273`, `smoke_teaser_clay_p3_rena_color1.sh:303`, `smoke_teaser_clay_p3_rena_face1.sh:279`).
- 사전 경로 확인: 6개 스크립트의 에셋·씬·`tools/blender/build_clay_rena.py` 모두 존재(소스 부재 없음). 실패 0건.
- 스크립트별 stdout 전체는 `stage3/artifacts/blood_batches/logs/`(`teaser_clay_p2_r3_runner.log`, `teaser_clay_rena_runner.log`, `teaser_clay_p3_rena_runner.log`, `teaser_clay_p3_rena_b_runner.log`, `teaser_clay_p3_rena_color1_runner.log`, `teaser_clay_p3_rena_color1_direct.log`, `teaser_clay_p3_rena_face1_runner.log`, `regress_batch5.log`)에 보존.
- `smoke_teaser_clay_p2_r3.sh`: 원본 4 + P2 r1/r2/r3 GLB md5 불변식 8/8 통과, prim gate 24/25쌍, 9프레임 1920x1080 2회 렌더 md5 동일·9샷 고유, 고정 md5 9/9 일치(`f23b00b1…`, `602a263d…`, `8c756b5d…`, `7215e4e8…`, `1628cf3d…`, `887205a7…`, `fe94573f…`, `7f0a500c…`, `62405c99…`), `texture_bytes=63888720`, `render_ms=1413/1742`, `CLAY P2 SMOKE OK`.
- `smoke_teaser_clay_rena.sh`: Blender 5.3.0이 `assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`를 2회 결정론적으로 재빌드(glb md5 `e33d491621160224187270d2cb42e4b2`, bytes 7589680, checks=25_all_pass, 2차 빌드는 `run/clay_rena_rebuild`)했고, 재빌드 후 3파일 md5가 실행 전 추적 md5와 모두 동일(바이트 동일, git 무변경). 1080p 2회 렌더 md5 `9250b3077b64a4615054c600ecd713ad` 동일, `render_ms=200/185`, `texture_bytes=31920808`, `CLAY RENA SMOKE OK`.
- `smoke_teaser_clay_p3_rena.sh`: P3 proto A md5 `4dd69ae997e6e41153606b65b71dc0a0` 불변, prim gate 15쌍, 4뷰 1920x1080 2회 렌더 md5 동일·고정 md5 4/4(`2cb87652…`, `786a38fd…`, `cd60dad2…`, `db1d53b5…`), `texture_bytes=44362408`, `render_ms=553/408`, `CLAY P3 RENA PROTO SMOKE OK`.
- `smoke_teaser_clay_p3_rena_b.sh`: P3 proto B md5 `e48ab41daaea9bfff71e8f42ebe6080c` 불변(proto A 보존 확인), prim gate 15쌍, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`abd6f87d…`, `8481568f…`, `3caaad21…`, `41b2d68c…`), `texture_bytes=44362408`, `render_ms=420/416`, `CLAY P3 RENA PROTO B SMOKE OK`.
- `smoke_teaser_clay_p3_rena_color1.sh`: color1 md5 `a8789e9c4c693700a2cd78dfad83e60d` 불변(loop1/loop2/face1/face2/face3/face3_turn/proto A·B 보존 확인), prim gate 15쌍×2, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`81d3f2aa…`, `0f59f9bd…`, `fcd68b47…`, `2f660eaf…`), `texture_bytes=44362408`, `render_ms=881/749`, `CLAY P3 RENA COLOR1 SMOKE OK`.
- `smoke_teaser_clay_p3_rena_face1.sh`: face1 md5 `f2492c139076a313312bc2110db97f62` 불변, prim gate 15쌍, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`543ee7d9…`, `e78c66f9…`, `f17211c2…`, `96944580…`), `texture_bytes=44362408`, `render_ms=756/762`, `CLAY P3 RENA FACE1 SMOKE OK`.

### 17.2 대조군 — `smoke_teaser_clay_p3_rena_color1.sh` 원본 직접 실행 vs 러너 경유

| 실행 | rc | 마지막 성공 문구 | 고정 뷰 md5(4/4) | render_ms · texture_bytes |
|---|---|---|---|---|
| 원본 직접: `cd stage3 && bash smoke_teaser_clay_p3_rena_color1.sh` (5s, 41줄) | 0 | `CLAY P3 RENA COLOR1 SMOKE OK` | `81d3f2aa…`, `0f59f9bd…`, `fcd68b47…`, `2f660eaf…` | `790/853` · `44362408` |
| 러너 경유: `blood run hwaro_tools.smoke_runner.main -- smoke_teaser_clay_p3_rena_color1 <stage3 abs>` (5s, 42줄) | 0 | `CLAY P3 RENA COLOR1 SMOKE OK` + `SMOKE_RUNNER OK ... elapsed_ms=4769` | 동일 4/4 | `881/749` · `44362408` |

- 두 로그(41줄 vs 42줄)를 diff하면 차이는 2줄 교체(31행 소켓 pid 5228 vs 4924·데몬 pid 5372 vs 5068, 39행 `render_ms=790/853` vs `881/749`)와 러너 마지막 줄 1줄 추가뿐이다. 종료 코드·성공 문구·고정 뷰 md5 4/4·texture_bytes가 일치한다.

### 17.3 batch5 최종 확인

- 시작·종료 기준선 `cd stage3/tools/blood && blood test .` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157` (169/169 유지).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`, `DIFFSCENES` 빈 값, `BASELINE OK (4)` (exit 0, 3s).
- `git status --short`: 추적 파일 수정 0건(전부 `??`: 본 문서, research 2건, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`). `git diff --name-only` 0줄. Blender 재빌드 대상 추적 파일 3개(`assets/teaser/clay/rena_clay.glb`, `build_meta.json`, `README.md`) 모두 실행 전후 md5 동일(바이트 동일).
- 데몬 잔존 없음: batch5 실행 중 띄운 데몬·Blender 프로세스 0, `/tmp/clay_*_smoke_*.sock` 없음. 시작 전부터 있던 `hwarod mcp` 8개(PID 70849, 70857, 70865, 70871, 70880, 70885, 70894, 97346)는 그대로이며 배치5 네임스페이스와 무관하다. `stage3/run/hwaro.sock` 정적 파일은 배치5 전부터 있던 것(프로세스 없음).

### 17.4 남은 배치 계획 (잔여 smoke 8개: 35개 중 완료 27 + 미확인 2)

| 배치 | 대상 smoke (`stage3/smoke_*.sh`) | 수 |
|---|---|---|
| 완료(4차분) | `smoke`, `smoke_gltf` | 2 |
| 완료(batch1) | `smoke_postfx`, `smoke_texlight`, `smoke_multitex`, `smoke_scenefinish`, `smoke_gltfext` | 5 |
| 완료(batch2) | `smoke_gltf7`, `smoke_gltf8`, `smoke_gltfhard`, `smoke_pbr9`, `smoke_stage10` | 5 |
| 완료(batch3) | `smoke_stage11`, `smoke_agentloop`, `smoke_mcp`, `smoke_teaser_asset` | 4 |
| 완료(batch4) | `smoke_teaser_characters`, `smoke_teaser_rig`, `smoke_teaser_clay_couple`, `smoke_teaser_clay_jeongho`, `smoke_teaser_clay_p2` | 5 |
| 완료(batch5) | `smoke_teaser_clay_p2_r3`, `smoke_teaser_clay_rena`, `smoke_teaser_clay_p3_rena`, `smoke_teaser_clay_p3_rena_b`, `smoke_teaser_clay_p3_rena_color1`, `smoke_teaser_clay_p3_rena_face1` | 6 |
| 미확인(batch3) | `smoke_teaser_body` — MPFB2 소스 `stage3/run/teaser_body_src/mpfb2`(커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`) 복원 후 단독 재실행 필요 | 1 |
| 미확인(batch4) | `smoke_teaser_free_asset` — CC0 Poly Haven Lantern_01 1k glTF 소스 `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` 복원 후 단독 재실행 필요 | 1 |
| batch6(잔여 6개) | `smoke_teaser_clay_p3_rena_face2.sh`, `smoke_teaser_clay_p3_rena_face3.sh`, `smoke_teaser_clay_p3_rena_face3_turn.sh`, `smoke_teaser_clay_p3_rena_face_base.sh`, `smoke_teaser_clay_p3_rena_loop1.sh`, `smoke_teaser_clay_p3_rena_loop2.sh` | 6 |

- batch6 확정 파일명(실존 확인, 실행 순서 고정): `smoke_teaser_clay_p3_rena_face2.sh`(`CLAY P3 RENA FACE2 SMOKE OK`, 281행), `smoke_teaser_clay_p3_rena_face3.sh`(`CLAY P3 RENA FACE3 SMOKE OK`, 283행), `smoke_teaser_clay_p3_rena_face3_turn.sh`(`CLAY P3 RENA FACE3 TURN SMOKE OK`, 297행), `smoke_teaser_clay_p3_rena_face_base.sh`(`CLAY P3 RENA FACE BASE SMOKE OK`, 277행), `smoke_teaser_clay_p3_rena_loop1.sh`(`CLAY P3 RENA LOOP1 SMOKE OK`, 275행), `smoke_teaser_clay_p3_rena_loop2.sh`(`CLAY P3 RENA LOOP2 SMOKE OK`, 277행). 6개 모두 grep 결과 BLENDER·소스 취득 토큰 0으로 렌더·불변식 검증형이다.
- batch6도 같은 방식으로 `smoke_batch6.json`에 스크립트 완료 즉시 누적하고, 실패는 중단 없이 사유를 기록한 뒤 계속한다. 완료 후 `regress.sh`·`blood test .`·`git status`(추적 수정 0) 확인을 반복한다.
- `smoke_teaser_body` 보류 사유 재기재: Blender 재빌드 전제인 MPFB2 소스(`run/teaser_body_src/mpfb2/src/mpfb/data/3dobjs/base.obj`, 커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`)가 gitignored `run/` 아래에 없고 hwaro 안에 사본·네트워크 취득 로직이 없어 미확인이다(렌더 파트 13/13은 통과). 소스 복원 후 단독 재실행한다.
- `smoke_teaser_free_asset` 보류 사유 재기재: CC0 Poly Haven Lantern_01 1k glTF 원본 소스(`run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` + bin + 텍스처)가 없어 0단계에서 중단됐다(rc=1, 9ms). 소스 복원 후 단독 재실행한다.
- §10.3 재판정 조건과 §11.4의 나머지 중단 축(빌더 전수·MCP smoke 동등성)은 변경 없이 유지한다. 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.

## 18. 5차분 재시도 — smoke 전수 실행 배치6 (마지막 배치) 및 전수 총괄 (2026-12-25)

§17.4의 배치6 6개를 러너 경유로 실행했다. 실행 순서 고정: `smoke_teaser_clay_p3_rena_face2.sh` → `smoke_teaser_clay_p3_rena_face3.sh` → `smoke_teaser_clay_p3_rena_face3_turn.sh` → `smoke_teaser_clay_p3_rena_face_base.sh` → `smoke_teaser_clay_p3_rena_loop1.sh` → `smoke_teaser_clay_p3_rena_loop2.sh`. 신규 산출물은 진행 누적 JSON 1개(`stage3/artifacts/blood_batches/smoke_batch6.json`)와 `logs/`이며 추적 원본·`smoke_runner.blood`는 수정하지 않았다(결함 없음). 6개 모두 Blender 재빌드·소스 취득 토큰이 없어(grep `blender|build_clay` = 0건) 재빌드는 없었고, 에셋 22개(p3 glb+meta 18 + 원본/바디 4) md5는 실행 전후 바이트 동일이다.

### 18.1 배치6 결과표 (smoke_runner 경유, 실행 순서 고정)

호출: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- <smoke-name> /Users/heojeongho/Desktop/My/hwaro/stage3`

| 스크립트 | rc | 성공 문구(스크립트 출력) | markerFound | SMOKE_RUNNER elapsed_ms | 상태 |
|---|---|---|---|---|---|
| smoke_teaser_clay_p3_rena_face2.sh | 0 | `CLAY P3 RENA FACE2 SMOKE OK` | true | 5332 | ok |
| smoke_teaser_clay_p3_rena_face3.sh | 0 | `CLAY P3 RENA FACE3 SMOKE OK` | true | 4945 | ok |
| smoke_teaser_clay_p3_rena_face3_turn.sh | 0 | `CLAY P3 RENA FACE3 TURN SMOKE OK` | true | 6725 | ok |
| smoke_teaser_clay_p3_rena_face_base.sh | 0 | `CLAY P3 RENA FACE BASE SMOKE OK` | true | 4786 | ok |
| smoke_teaser_clay_p3_rena_loop1.sh | 0 | `CLAY P3 RENA LOOP1 SMOKE OK` | true | 3690 | ok |
| smoke_teaser_clay_p3_rena_loop2.sh | 0 | `CLAY P3 RENA LOOP2 SMOKE OK` | true | 3916 | ok |

- 러너 최종 줄(그대로): `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_face2 exit=0 marker="CLAY P3 RENA FACE2 SMOKE OK" elapsed_ms=5332`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_face3 exit=0 marker="CLAY P3 RENA FACE3 SMOKE OK" elapsed_ms=4945`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_face3_turn exit=0 marker="CLAY P3 RENA FACE3 TURN SMOKE OK" elapsed_ms=6725`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_face_base exit=0 marker="CLAY P3 RENA FACE BASE SMOKE OK" elapsed_ms=4786`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_loop1 exit=0 marker="CLAY P3 RENA LOOP1 SMOKE OK" elapsed_ms=3690`, `SMOKE_RUNNER OK smoke=smoke_teaser_clay_p3_rena_loop2 exit=0 marker="CLAY P3 RENA LOOP2 SMOKE OK" elapsed_ms=3916`.
- 성공 문구는 실행 전 grep으로 재확인했다(`smoke_teaser_clay_p3_rena_face2.sh:281`, `smoke_teaser_clay_p3_rena_face3.sh:283`, `smoke_teaser_clay_p3_rena_face3_turn.sh:297`, `smoke_teaser_clay_p3_rena_face_base.sh:277`, `smoke_teaser_clay_p3_rena_loop1.sh:275`, `smoke_teaser_clay_p3_rena_loop2.sh:277`).
- 사전 경로 확인: 6개 스크립트의 에셋·씬 모두 존재(소스 부재 없음). 실패 0건.
- 스크립트별 stdout 전체는 `stage3/artifacts/blood_batches/logs/`(`teaser_clay_p3_rena_face2_runner.log`, `teaser_clay_p3_rena_face3_runner.log`, `teaser_clay_p3_rena_face3_turn_runner.log`, `teaser_clay_p3_rena_face_base_runner.log`, `teaser_clay_p3_rena_loop1_runner.log`, `teaser_clay_p3_rena_loop2_runner.log`, `teaser_clay_p3_rena_face3_direct.log`, `regress_batch6.log`)에 보존.
- `smoke_teaser_clay_p3_rena_face2.sh`: 16 GLB md5 불변식·prim gate 15쌍, 4뷰 1920x1080 2회 렌더 md5 동일·고정 md5 4/4(`ddf37e93…`, `96677a5f…`, `65286a3c…`, `865b51a1…`)·4뷰 고유, `texture_bytes=44362408`, `render_ms=845/824`, 33 ok 체크, `CLAY P3 RENA FACE2 SMOKE OK`.
- `smoke_teaser_clay_p3_rena_face3.sh`: 17 GLB md5 불변식·prim gate 15쌍, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`030b103b…`, `49323a82…`, `de2acc7f…`, `3173f222…`)·4뷰 고유, `texture_bytes=44362408`, `render_ms=820/783`, 34 ok 체크, `CLAY P3 RENA FACE3 SMOKE OK`.
- `smoke_teaser_clay_p3_rena_face3_turn.sh`: 18 GLB md5 불변식·prim gate 15쌍, 8뷰(4 클로즈업 + turn_t0..t3) 2회 렌더 md5 동일·고정 md5 8/8(`00d4f65f…`×2, `902d5ff0…`, `301d94de…`, `489fa4c9…`, `533fcd09…`, `a49aa0f2…`), 6 고유 이미지(turn_t0/t2 == rest, turn_t1 != rest), `texture_bytes=44362408`, `render_ms=1567/1706`, 39 ok 체크, `CLAY P3 RENA FACE3 TURN SMOKE OK`.
- `smoke_teaser_clay_p3_rena_face_base.sh`: 14 GLB md5 불변식(loop1을 baseline asset으로 확인)·prim gate 15쌍, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`e3cf5129…`, `af3f2a4d…`, `834717ac…`, `2ea61ac9…`)·4뷰 고유, `texture_bytes=44362408`, `render_ms=770/766`, 31 ok 체크, `CLAY P3 RENA FACE BASE SMOKE OK`.
- `smoke_teaser_clay_p3_rena_loop1.sh`: 13 GLB md5 불변식·prim gate 15쌍, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`18f2a228…`, `6d754c16…`, `33994d56…`, `eb3d02b0…`)·4뷰 고유, `texture_bytes=44362408`, `render_ms=445/416`, 30 ok 체크, `CLAY P3 RENA LOOP1 SMOKE OK`.
- `smoke_teaser_clay_p3_rena_loop2.sh`: 14 GLB md5 불변식·prim gate 15쌍, 4뷰 2회 렌더 md5 동일·고정 md5 4/4(`7ef065c3…`, `65282227…`, `50213609…`, `735308cd…`)·4뷰 고유, `texture_bytes=44362408`, `render_ms=422/426`, 31 ok 체크, `CLAY P3 RENA LOOP2 SMOKE OK`.

### 18.2 대조군 — `smoke_teaser_clay_p3_rena_face3.sh` 원본 직접 실행 vs 러너 경유

| 실행 | rc | 마지막 성공 문구 | 고정 뷰 md5(4/4) | render_ms · texture_bytes |
|---|---|---|---|---|
| 원본 직접: `cd stage3 && bash smoke_teaser_clay_p3_rena_face3.sh` (4.7s, 36줄) | 0 | `CLAY P3 RENA FACE3 SMOKE OK` | `030b103b…`, `49323a82…`, `de2acc7f…`, `3173f222…` | `777/753` · `44362408` |
| 러너 경유: `blood run hwaro_tools.smoke_runner.main -- smoke_teaser_clay_p3_rena_face3 <stage3 abs>` (5s, 37줄) | 0 | `CLAY P3 RENA FACE3 SMOKE OK` + `SMOKE_RUNNER OK ... elapsed_ms=4945` | 동일 4/4 | `820/783` · `44362408` |

- 두 로그(36줄 vs 37줄)를 diff하면 차이는 2줄 교체(26행 소켓 pid 8620 vs 7218·데몬 pid 8743 vs 7348, 34행 `render_ms=777/753` vs `820/783`)와 러너 마지막 줄 1줄 추가뿐이다(difflib opcodes: replace 26, replace 34, insert 37). 종료 코드·성공 문구·고정 뷰 md5 4/4·texture_bytes가 일치한다.

### 18.3 batch6 최종 확인

- 시작·종료 기준선 `cd stage3/tools/blood && blood test` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157` (169/169 유지, 시작 전후 동일).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`(`mp4=fd90895c4fba`, `2d87139aee8f`, `e876a922716d`, `e8ec9569d2da`), `DIFFSCENES` 빈 값, `BASELINE OK (4)` (exit 0, 3s).
- `git status --short`: 추적 파일 수정 0건(전부 `??`: 본 문서, research 2건, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`). `git diff --name-only` 0줄. 배치6 전후 md5 기록 22개 전부 동일(변경 0건).
- 데몬 잔존 없음: 배치6이 띄운 데몬·Blender 프로세스 0, `/tmp/clay_*_smoke_*.sock` 없음. 시작 전부터 있던 `hwarod mcp` 8개(PID 70849, 70857, 70865, 70871, 70880, 70885, 70894, 97346)는 그대로이며 배치6 네임스페이스와 무관하다.

### 18.4 전수 총괄표 — smoke 35개 최종 상태 (파일 집계)

집계 방법: `stage3/artifacts/blood_batches/smoke_batch1.json`~`smoke_batch6.json`의 `scripts[].{name,rc,status}`를 읽어 스크립트별 상태를 모으고(batch3·batch4의 실패 2건 포함), batch에 없는 2개(`smoke.sh`, `smoke_gltf.sh`)는 4차분(§10.1) 대표 대조 통과 기록을 사용했다. `stage3/smoke*.sh` 실존 35개와 집합 일치(누락 0·초과 0), 손 집계 없이 스크립트로 계산했다.

| 스크립트 | 출처 | 최종 상태 | rc |
|---|---|---|---|
| smoke.sh | 4차분(§10.1) | 통과 | 0 |
| smoke_agentloop.sh | batch3 | 통과 | 0 |
| smoke_gltf.sh | 4차분(§10.1) | 통과 | 0 |
| smoke_gltf7.sh | batch2 | 통과 | 0 |
| smoke_gltf8.sh | batch2 | 통과 | 0 |
| smoke_gltfext.sh | batch1 | 통과 | 0 |
| smoke_gltfhard.sh | batch2 | 통과 | 0 |
| smoke_mcp.sh | batch3 | 통과 | 0 |
| smoke_multitex.sh | batch1 | 통과 | 0 |
| smoke_pbr9.sh | batch2 | 통과 | 0 |
| smoke_postfx.sh | batch1 | 통과 | 0 |
| smoke_scenefinish.sh | batch1 | 통과 | 0 |
| smoke_stage10.sh | batch2 | 통과 | 0 |
| smoke_stage11.sh | batch3 | 통과 | 0 |
| smoke_teaser_asset.sh | batch3 | 통과 | 0 |
| smoke_teaser_body.sh | batch3 | 실패 — 미확인(MPFB2 소스 부재) | 1 |
| smoke_teaser_characters.sh | batch4 | 통과 | 0 |
| smoke_teaser_clay_couple.sh | batch4 | 통과 | 0 |
| smoke_teaser_clay_jeongho.sh | batch4 | 통과 | 0 |
| smoke_teaser_clay_p2.sh | batch4 | 통과 | 0 |
| smoke_teaser_clay_p2_r3.sh | batch5 | 통과 | 0 |
| smoke_teaser_clay_p3_rena.sh | batch5 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_b.sh | batch5 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_color1.sh | batch5 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_face1.sh | batch5 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_face2.sh | batch6 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_face3.sh | batch6 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_face3_turn.sh | batch6 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_face_base.sh | batch6 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_loop1.sh | batch6 | 통과 | 0 |
| smoke_teaser_clay_p3_rena_loop2.sh | batch6 | 통과 | 0 |
| smoke_teaser_clay_rena.sh | batch5 | 통과 | 0 |
| smoke_teaser_free_asset.sh | batch4 | 실패 — 미확인(Lantern 에셋 부재) | 1 |
| smoke_teaser_rig.sh | batch4 | 통과 | 0 |
| smoke_texlight.sh | batch1 | 통과 | 0 |

- 집계: **통과 33 / 실패(미확인) 2 / 합계 35** (계산값: batch1~6 JSON 항목 33개 중 ok 31·failed 2, 4차분 2개 ok).
- 실패 2건은 러너·스크립트 결함이 아니라 로컬 소스 부재로 인한 미확인이다(외부 취득 금지 원칙에 따라 취득하지 않음).

### 18.5 보류 2건 및 재실행 조건 (둘 다 미확인 — 소스 부재 확정)

| 스크립트 | 배치·결과 | 실패 사유(기록 요약) | 재실행 조건 |
|---|---|---|---|
| `smoke_teaser_body.sh` | batch3, rc=1, `SMOKE_RUNNER FAIL smoke=smoke_teaser_body status=code=1 markerFound=false elapsed_ms=8869` (status=failed) | Blender GLB 재빌드 2회 모두 `FileNotFoundError`: `stage3/run/teaser_body_src/mpfb2/src/mpfb/data/3dobjs/base.obj` 부재(MPFB2 커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`). gitignored `run/` 아래 소스가 없고 hwaro 안에 사본·네트워크 취득 로직 없음. 기존 `assets/teaser/body` GLB는 미변경. | (1) MPFB2 소스를 `stage3/run/teaser_body_src/mpfb2`에 복원(커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`, `src/mpfb/data/3dobjs/base.obj` 포함) → (2) `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- smoke_teaser_body /Users/heojeongho/Desktop/My/hwaro/stage3` 단독 재실행 → (3) rc=0 + `TEASER BODY OK` 확인. 외부 취득 금지, 사용자/리포 측 복원 후에만. |
| `smoke_teaser_free_asset.sh` | batch4, rc=1, `SMOKE_RUNNER FAIL smoke=smoke_teaser_free_asset status=code=1 markerFound=false elapsed_ms=9` (status=failed) | 입력 소스 부재: `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf`(CC0 Poly Haven Lantern_01 1k glTF + bin + 텍스처). 0단계 입력 검사에서 즉시 exit 1, 추적 에셋 `assets/teaser/free_lantern.glb` 미접촉. | (1) CC0 Poly Haven Lantern_01 1k glTF 소스 세트를 `stage3/run/teaser_free_src/Lantern_01/`에 복원(`Lantern_01_1k.gltf` + `.bin` + 텍스처) → (2) 같은 러너로 `smoke_teaser_free_asset` 단독 재실행 → (3) rc=0 + `TEASER FREE ASSET OK` 확인. 외부 취득 금지, 사용자/리포 측 복원 후에만. |

- 두 건은 배치6의 재실행 대상이 아니며(소스 없음 확정), 위 조건이 충족되기 전까지 미확인으로 유지한다.

### 18.6 마감 상태

- 전수 35개 중 러너 경유 통과 33개, 미확인 2개(소스 부재). 미확인 2건은 재실행 조건 충족 시 각 1회 단독 실행으로 닫는다.
- 5차분 smoke 전수 배치(1~6) 완료: 배치별 결과는 §13~§18, 누적 JSON은 `stage3/artifacts/blood_batches/smoke_batch1.json`~`smoke_batch6.json`, 로그는 같은 폴더 `logs/`.
- 추적 파일 수정·삭제 0건, `smoke_runner.blood` 수정 0건(결함 없음). §10.3 재판정 조건·§11.4 나머지 중단 축(빌더 전수·MCP smoke 동등성)은 변경 없이 유지하며, 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.

## 19. 5차분 잔여 2건 — Blender 빌더 전수 + MCP smoke 동등성 (2026-12-25)

§18.6에 남긴 잔여 축 2건을 마쳤다. 신규 산출물은 `stage3/artifacts/blood_batches/builders_batch.json`, `stage3/blood/control/mcp_smoke_driver.blood`, 실행 로그 2계열이며 추적 원본(`stage3/tools/blender/*.py`, `stage3/assets/teaser/**`, `stage3/blood/control/mcp_adapter.blood`, `stage3/tools/blood/run_blender.blood`)은 수정하지 않았다.

### 19.1 빌더 분류 (`stage3/tools/blender/*.py` 19파일)

| 분류 | 파일 | 비고 |
|---|---|---|
| 독립 실행 빌더 (15) | `build_clay_jeongho.py`, `build_clay_p2_jeongho.py`, `build_clay_p2_rena.py`, `build_clay_p3_rena.py`, `build_clay_p3_rena_color1.py`, `build_clay_p3_rena_face1.py`, `build_clay_p3_rena_face2.py`, `build_clay_p3_rena_face3.py`, `build_clay_p3_rena_face3_turn.py`, `build_clay_p3_rena_loop1.py`, `build_clay_p3_rena_loop2.py`, `build_clay_rena.py`, `build_teaser_body.py`, `build_teaser_character.py`, `build_teaser_prop.py` | 12개 `build_clay_*`와 `build_teaser_body.py`는 `-- <outdir>` 규약(미지정 시 기본은 추적 `assets/teaser/...`), `build_teaser_character.py`·`build_teaser_prop.py`는 `-- <출력 파일 경로>` 규약 |
| 모듈 (2) | `teaser_body_common.py`, `teaser_body_outfit.py` | import 전용 헬퍼(빌더 아님, 실행 대상 아님) |
| importer (1) | `import_teaser_free_asset.py` | `-- <in.gltf> <out.glb>` 변환기(빌더 아님). 입력 `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` 부재로 미실행 |

- 출력 인자 규약을 19파일 전부에서 먼저 확인했다. 모든 독립 빌더가 임시 출력 경로를 받으므로 추적 자산을 덮는 빌더는 없었다(실행 전 중단 대상 0). 모든 실행은 `stage3/run/builders_batch/out/<builder>/` 임시 경로로만 출력했다.
- 실행 호출: `cd stage3 && blood run tools/blood/run_blender.blood -- tools/blender/<builder>.py <temp outdir|outfile>` (래퍼 무수정 경유).

### 19.2 빌더 전수 결과표 (`builders_batch.json`, 완료 즉시 누적)

| 빌더 | 분류·인자 | rc | RUN_BLENDER elapsed_ms | GLB sha256(앞16) | 산출 파일(sha256 추적 일치) | 상태 |
|---|---|---|---|---|---|---|
| `build_clay_jeongho.py` | 빌더·outdir | 0 | 5277 | `fbf3f821e4dd88e5` | README.md✓ build_meta.json✓ jeongho_clay.glb✓ | ok |
| `build_clay_p2_jeongho.py` | 빌더·outdir | 0 | 4529 | `c183ecc4762ff3ec` | README.md✓ build_meta.json✓ jeongho_clay.glb✓ | ok |
| `build_clay_p2_rena.py` | 빌더·outdir | 0 | 4435 | `fb6ff7ea37c3052d` | README.md✓ build_meta.json✓ rena_clay.glb✓ | ok |
| `build_clay_p3_rena.py` | 빌더·outdir | 0 | 4187 | `1d863a35248ba8c1` | README.md✓ build_meta.json✓ rena_proto_b.glb✓ | ok |
| `build_clay_p3_rena_color1.py` | 빌더·outdir | 0 | 4238 | `a9b8f171605d0bd7` | README.md✓ build_meta.json✓ rena_color1.glb✓ | ok |
| `build_clay_p3_rena_face1.py` | 빌더·outdir | 0 | 4194 | `6dfc43ab6de3d4e3` | README.md✓ build_meta.json✓ rena_face1.glb✓ | ok |
| `build_clay_p3_rena_face2.py` | 빌더·outdir | 0 | 4180 | `0b9ff9e8f4c9c600` | README.md✓ build_meta.json✓ rena_face2.glb✓ | ok |
| `build_clay_p3_rena_face3.py` | 빌더·outdir | 0 | 4240 | `fd438ac7769b2cc1` | README.md✓ build_meta.json✓ rena_face3.glb✓ | ok |
| `build_clay_p3_rena_face3_turn.py` | 빌더·outdir | 0 | 4419 | `a61d02c539a30a6a` | README.md✓ build_meta.json✓ rena_face3_turn.glb✓ | ok |
| `build_clay_p3_rena_loop1.py` | 빌더·outdir | 0 | 4188 | `e418c6354e583c87` | README.md✓ build_meta.json✓ rena_loop1.glb✓ | ok |
| `build_clay_p3_rena_loop2.py` | 빌더·outdir | 0 | 4272 | `c44e948a6e599b1b` | README.md✓ build_meta.json✓ rena_loop2.glb✓ | ok |
| `build_clay_rena.py` | 빌더·outdir | 0 | 4461 | `64fd86af68bdd46e` | README.md✓ build_meta.json✓ rena_clay.glb✓ | ok |
| `build_teaser_body.py` | 빌더·outdir | 0* | 1660 | — | (0파일) | failed(미확인) |
| `build_teaser_character.py` | 빌더·outfile | 0 | 1029 | `751d821ecbfaa3f6` | clay_test_character.glb✓ | ok |
| `build_teaser_prop.py` | 빌더·outfile | 0 | 1055 | `48bb9812e64e3c26` | clay_matrioshka.glb✓ | ok |
| `teaser_body_common.py` | 모듈 | — | — | — | — | 미실행(모듈) |
| `teaser_body_outfit.py` | 모듈 | — | — | — | — | 미실행(모듈) |
| `import_teaser_free_asset.py` | importer | — | — | — | — | 미실행(입력 소스 부재) |

- 집계: 독립 빌더 15개 중 **14개 통과**(산출 GLB·build_meta.json·README.md 전부 추적 자산과 SHA256 바이트 일치), **1개 실패(미확인)**. traceback·산출은 `stage3/artifacts/blood_batches/logs/builders_batch_*.log`, 전체 64자 SHA256·바이트 수·러너 줄은 `stage3/artifacts/blood_batches/builders_batch.json`.
- **`build_teaser_body.py` 실패(미확인)**: 로그 마지막에 `FileNotFoundError: [Errno 2] No such file or directory: '.../stage3/run/teaser_body_src/mpfb2/src/mpfb/data/3dobjs/base.obj'` (gitignored MPFB2 소스 부재, §18.5와 동일 원인). 산출 0파일. 외부 취득·우회 없음.
- \* **`run_blender` 판정 한계 기록**: Blender 5.3.0은 `--python` 빌더가 처리되지 않은 예외로 죽어도 프로세스 종료코드 0을 반환한다. 그래서 `build_teaser_body.py`도 `RUN_BLENDER OK status=code=0`으로 찍혔으나 실제로는 traceback + 산출 0파일 실패다. 래퍼 계약("Exit 0 when Blender exits 0") 자체는 유지하고 수정하지 않았으며, 완료 판정은 `RUN_BLENDER OK`가 아니라 **산출물 존재 + SHA256 추적 대조**로 했다(JSON `notes`에 기록).
- 대조 전후 추적 자산 무변경: `stage3/assets/teaser` 파일 59개 pre/post `shasum -a 256` diff 0줄. 임시 출력 `stage3/run/builders_batch`, `stage3/run/blood_mcp_parity`는 정리했고 Blender 잔존 프로세스 없음.

### 19.3 MCP smoke 동등성 — `stage3/blood/control/mcp_smoke_driver.blood` (930줄)

- 신규 드라이버: `hwaro_control.mcp_smoke_driver` — `smoke_mcp.sh`의 10단계 프로토콜(`examples/mcp_client.rs`)을 Blood 어댑터 `hwaro_control.mcp_adapter.main`에 실제 stdio JSON-RPC로 재현한다. 실행마다 `blood run hwaro_control.mcp_adapter.main -- <sock> <root>`를 별도 프로세스로 띄우고(어댑터가 격리 root에 hwarod auto-spawn), stdin EOF로 종료시킨 뒤 데몬 소켓 `{"op":"shutdown"}` + stale 소켓 파일 제거까지 수행한다.
- 호출: `cd stage3/blood/control && HWARO_BIN=<stage3>/target/release/hwarod blood run hwaro_control.mcp_smoke_driver.main -- <stage3 abs>` → rc=0. 로그: `stage3/artifacts/blood_batches/logs/mcp_parity_driver.log`. 어댑터·`run_blender` 수정 0건(모든 단계 통과).
- `blood check .` → `ok: check`; `blood test .` → `picked=16 executed=5 passed=16 failed=0 cached=11` (기존 어댑터 12 + 드라이버 테스트 4).

| # | 단계 | run1 결과 | run2 결과 | 원본 `mcp_runner.log` 대조 |
|---|---|---|---|---|
| 1 | initialize | OK protocol=2025-06-18 capabilities.tools=true server=hwaro | 동일 | `MCP OK initialize protocol=2025-06-18 capabilities.tools=true server=hwaro` 일치 |
| 2 | notifications/initialized | OK sent=true (응답 없음; 다음 응답 id=2 확인) | 동일 | 일치 |
| 3 | tools/list | OK count=6 6종 inputSchema=object | 동일 | 6종·순서 동일 |
| 4 | hwaro_render(48프레임) | OK job=j1 session=s1 status=queued daemon_socket=true | 동일 | job/session/status 일치. **응답 차이**: 어댑터 structuredContent에 `daemon{pid,auto_spawned,spawn_ms}` 없음(mcp.rs만 추가) — auto-spawn은 소켓 생성으로 확인 |
| 5 | hwaro_wait (추가 단계) | OK job=j1 status=done frames_done=48/48 | 동일 | 원본 10단계엔 없음. 어댑터는 done 후 hwaro_result 페이로드를 반환(progress notification 없음) |
| 6 | hwaro_status | OK job=j1 status=done frames=48/48 polls=1 | 동일 | 동치(wait 후라 polls=1; 원본은 5) |
| 7 | hwaro_result | OK job=j1 status=done bytes=78573 frames=48/48 md5=aad847a858c42ead5cfe277df2d9ea18 | 동일 | mp4/bytes/frames 일치. **응답 차이**: 어댑터는 `{ok,job,status,frames_done,frames_total,mp4,error}` 기본 필드만 — mcp.rs의 result.json 보강(`bytes`,`mp4_bytes`,`mp4_exists`,`frames`,`wall_ms`,`attach`,`artifacts_dir`,`contact_sheet`,`frames_dir`,`frame_pattern`,`png_count`,`render_ms`,`encode_ms`,`texture_bytes`,`js_log_*`,`seed`,`width`,`height`,`fps`,`daemon` 등) 없음. MP4 경로·디스크 크기·프레임·md5는 드라이버가 직접 검증 |
| 8 | hwaro_snapshot(save) | OK session=s1 bytes=4138 field_bytes=4138 seed=20260104 fingerprint=fc6c07b5959532ff | 동일 | 원본과 bytes 4138·seed 20260104·fingerprint `fc6c07b5959532ff` 일치 |
| 9 | hwaro_cancel(queued) | OK job=j3 behind_long_job=j2 phase=queued status=canceled | 동일 | job j3/j2·phase·status 일치 |
| 10 | hwaro_cancel(running) | OK job=j2 was_running=true phase=running status=canceled frames_at_stop=0/1200 artifacts_removed=true | 동일 | j2·0/1200·artifacts_removed 일치 |
| 11 | hwaro_snapshot(load) | OK source_session=s1 mode=load loaded_session=s4 script_bytes=3834 loaded_render_job=j4 loaded_render_status=done | 동일 | s4·3834·j4·done 모두 일치 |

- 각 실행 `steps_ok=11 steps_fail=0`(원본 10단계 + 추가 `hwaro_wait` 1단계), `adapter_exit=code=0`, `socket_gone=true`, 데몬 프로세스 잔존 0.
- **MD5 대조 결론**: run1 mp4 md5 = `aad847a858c42ead5cfe277df2d9ea18` (78573 B, 48 frames), run2 mp4 md5 = `aad847a858c42ead5cfe277df2d9ea18` (78573 B), 원본 `smoke_batch3.json`/`mcp_runner.log` 기준 `mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 frames=48`와 **모두 일치**. 드라이버 최종 줄: `MCPDRV OK pass=22 fail=0 run1_md5=aad847a858c42ead5cfe277df2d9ea18 run2_md5=aad847a858c42ead5cfe277df2d9ea18 ref_md5=aad847a858c42ead5cfe277df2d9ea18 md5_pair_equal=true ref_match=true run1_bytes=78573 run2_bytes=78573 ref_bytes=78573`.
- 단계 실패는 없었다. 위 표의 "응답 차이" 3건은 단계 실패가 아닌 어댑터의 알려진 축약(헤더에 "result.json enrichment/attach/progress notifications 미구현"으로 명시된 범위)이며 드라이버가 비치명 DIFF 줄로 기록한다.
- 드라이버 최초 실행에서 11/11 단계·md5 일치에도 종료 판정이 실패했다: hwarod가 shutdown 응답 후 종료하면서 소켓 파일을 남겨 드라이버의 `socket_gone=false` 검사가 걸렸다(원본 `smoke_mcp.sh`의 `shutdown_root`도 같은 대기 뒤 `rm -f "$sock"` 수행). 드라이버에 동일한 stale 소켓 제거를 추가한 뒤 재실행해 통과했다(어댑터 수정 없음).

### 19.4 보류 2건 소스 조건 재기재 (미확인, 외부 취득 금지 유지)

| 항목 | 부재 소스(로컬, gitignored) | 현재 상태 | 재실행 조건 |
|---|---|---|---|
| `smoke_teaser_body.sh` / `build_teaser_body.py` | `stage3/run/teaser_body_src/mpfb2/src/mpfb/data/3dobjs/base.obj` (MPFB2 커밋 `232321450cb8f1090efb30dd70465c6749dc94d6`) | batch3 스모크 rc=1·`TEASER BODY FAILED (4 check(s))`; 빌더 전수에서도 traceback·산출 0파일로 failed(미확인). 기존 `assets/teaser/body/*` GLB는 미변경 | (1) 커밋 일치 MPFB2 소스를 `stage3/run/teaser_body_src/mpfb2`에 복원(2) `smoke_teaser_body` 단독 스모크 + `run_blender`로 빌더 재실행 (3) rc=0·`TEASER BODY OK`·GLB SHA256 추적 일치 확인 |
| `smoke_teaser_free_asset.sh` / `import_teaser_free_asset.py` | `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf` (+ `.bin`·텍스처; Poly Haven Lantern_01 1k CC0) | batch4 스모크 rc=1(입력 검사 즉시 실패); importer는 입력 부재로 미실행. 추적 `assets/teaser/free_lantern.glb` 미변경 | (1) Lantern_01 1k glTF 세트를 `stage3/run/teaser_free_src/Lantern_01/`에 복원 (2) `smoke_teaser_free_asset` 단독 재실행 (3) rc=0·`TEASER FREE ASSET OK` 확인 |

- 두 소스 모두 우회 취득하지 않았고, 충족 전까지 미확인으로 유지한다.

### 19.5 검증 출력 (실제 실행)

- `blood --version` → `blood 0.0.22 (#609f4152, store vintage #97d9c993)`
- 시작 기준선 `cd stage3/tools/blood && blood test .` → `ok listed=0 picked=169 executed=12 passed=169 failed=0 skipped=0 refused=0 cached=157`; 종료 후 재실행 동일.
- `cd stage3/blood/control && blood check .` → `ok: check`; `blood test .` → `ok listed=0 picked=16 executed=5 passed=16 failed=0 skipped=0 refused=0 cached=11`.
- 빌더 15회 실행(`run_blender.blood` 경유) + 산출물 `shasum -a 256` 추적 대조: 14 ok(모든 파일 match), 1 failed(`build_teaser_body.py`, MPFB2 소스 부재). 상세는 §19.2·`builders_batch.json`.
- MCP 드라이버 실행 → `MCPDRV OK pass=22 fail=0 run1_md5=aad847a858c42ead5cfe277df2d9ea18 run2_md5=aad847a858c42ead5cfe277df2d9ea18 ref_md5=aad847a858c42ead5cfe277df2d9ea18 md5_pair_equal=true ref_match=true` (rc=0).
- `cd stage3 && bash regress.sh` → `same kit/gltf/postfx/texlight`, `DIFFSCENES` 빈 값, `BASELINE OK (4)`.
- `git status --short`: 추적 파일 수정 0건(전부 `??`: 본 문서, research 2건, `stage3/blood/`, `stage3/styles/`, `stage3/tools/blood/`); `git diff --name-only` 0줄. `stage3/artifacts/`·`stage3/run/`은 gitignore 대상.

### 19.6 마감 상태

- 잔여 2건 결과: **빌더 전수 = 15개 중 14 통과·1 실패(미확인, MPFB2 소스 부재)**, **MCP smoke 동등성 = 통과**(2회 md5 동일 + 원본 기준 md5 일치, 11단계×2회 모두 OK, 응답 축약 3건은 비치명 DIFF로 기록).
- smoke 전수 35개(통과 33·미확인 2, §18)는 유지. §10.3 재판정 조건(wgpu/PsychoScript/CDP)은 변경 없고, 전환 게이트(원본 교체·삭제)는 별도 사용자 승인 단계다.
