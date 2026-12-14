# psychoscript 크레이트 API 사실 조사 (안D 치명 경로)

- 기준일: **2026-12-13**
- 조사 대상 (읽기 전용 클론, `/tmp` 원본 수정 없음)
  - psychoscript: `https://github.com/anomalyco/psychoscript` @ `0dec2e3196072e559439b90e69416b3b641874e3` (`--depth 1`, 단일 스쿼시 커밋)
  - baku(대조군): `https://github.com/anomalyco/baku` @ `71d6d64a724e1c0be3f35e0e8adb74b3c043f412` (`--depth 1`)
- 경로 표기: `pis` = psychoscript 저장소 루트, `psi/src` = `rust/crates/psychoscript/src`, `gpu` = `rust/crates/psychoscript-gpu`, `baku` = baku 저장소 루트.
- **경로 정정**: 이전 역조사가 지목한 `crates/ba-daemon/src/script.rs` 는 **존재하지 않는다**(`baku/crates/ba-daemon/src/` = `actor.rs jobs.rs lib.rs main.rs server.rs`). psychoscript를 쓰는 실제 파일은 `baku/crates/ba-commands/src/handlers/script.rs` 다.
- 미확인 표기는 "직접 조회 실패"를 뜻하며 추측으로 채우지 않았다.

---

## ① 크레이트 API 표면 — 호스트가 VM에 op/API를 주입하는 공개 메커니즘

주입은 3개 구멍 + 2개 세션 구멍으로 열린다.

**(1) `Runtime::globals` — 전역 이름 → 값(함수 포함) 매핑**
`psi/src/runtime.rs:529-540`
```rust
pub fn globals<F, I, K, V>(mut self, globals: F) -> Self
where
    F: Fn(&Run) -> I + Send + Sync + 'static,
    I: IntoIterator<Item = (K, V)>,
    K: Into<String>,
    V: Into<HostValue>,
```
`Runtime::make()` 는 `psi/src/runtime.rs:521`.

**(2) `Runtime::extension` — 여러 전역·모듈 별칭·부트 모듈을 한 덩어리로**
`psi/src/runtime.rs:574` `pub fn extension(mut self, ext: impl crate::Extension + 'static) -> Self`
`psi/src/extension.rs:21-46`
```rust
pub trait Extension: Send + Sync {
    fn globals(&self, _run: &Run) -> Vec<(String, HostValue)> { ... }        // :23
    fn modules(&self) -> Vec<(String, String)> { ... }                       // :28
    fn boot_modules(&self) -> Vec<CompiledModule> { ... }                    // :39
    fn scope_id(&self) -> Option<String> { None }                            // :44  (스냅샷 hosts_id에 섞임)
}
```

**(3) `HostFunction` 3종 — op 하나의 구현체**
- 복사 경계(JSON류): `psi/src/host_function.rs:1323-1327`
  `pub fn new<R: Into<Returned>>(f: impl Fn(Vec<HostValue>, &Call) -> R + Send + Sync + 'static) -> Self`
- **무복사 경계(권장)**: `psi/src/host_function.rs:1333-1344`
  ```rust
  pub fn direct<F>(f: F) -> Self
  where F: for<'a> Fn(&mut crate::HostCtx<'a>, crate::Args<'a>)
                    -> Result<crate::Val<'a>, crate::Val<'a>>
              + Send + Sync + 'static
  ```
  doc: "works on the program's own values, with no copy" (`:1329-1332`).
- 비동기(Promise 반환): `psi/src/host_function.rs:1347` `pub fn new_async<F>(...)`.

**(4) 세션/실행 표면**: `Runtime::execute` `psi/src/runtime.rs:761`, `Runtime::session` `:790`, `Runtime::compile` `:818`, `Runtime::compile_module` `:845`.

**baku의 bpy 주입 실증** — `baku/crates/ba-commands/src/handlers/script.rs:1780-1791`
```rust
let program = Runtime::make()
    .globals(move |_| {
        [("ba", ba.clone()), ("bulk", bulk.clone()), ("params", data.clone()),
         ("__rna", rna.clone()), ("fs", fs.clone())]
    })
    .extension(modules.clone())
    .limits(limits)
```
RNA(무복사) 표면은 `type Direct = for<'a> fn(&mut HostCtx<'a>, Args<'a>) -> Result<Val<'a>, Val<'a>>` (`baku` 같은 파일 `:2711`).

**한계(중요)**: `Runtime::global_object` 는 Rust 엔진에서 **항상 panic** — `psi/src/runtime.rs:647-651`
`panic!("globalObject isn't supported by the Rust engine yet.")`. 즉 JS 쪽 전역 객체 커스터마이즈 경로는 없다.

---

## ② JS 지원 범위

- 언어 레벨: "Modern strict-mode JavaScript" — `let/const`, 구조분해, spread, arrow, async·generator(=`for await` 포함), class(fields/static/getter/setter/extends/super) — `pis/README.md:399-402`. 테스트 기준 ES 버전 명시는 **미확인**(저장소에 "ES20xx" 표기 없음, `pis/README.md` grep 0건). 대신 test262 고정 리비전 `250f204f`.
- test262: TypeScript(참조) 엔진 기준 **22,469 파일 중 19,802 pass / 2,667 skip / 실패 0** — `pis/README.md:461-465`. Rust 엔진은 별도 하네스이며, "Rust에서 실패하지만 참조에서는 통과"하는 케이스만 `rust/test262/rust-skipped.txt` 에 등재 — `pis/.github/workflows/test262-rust.yml:3`, 해당 파일 **6줄**(직접 `wc -l` 측정). Rust 엔진 통과 수치 자체는 **미확인**.
- **타입드 배열 / ArrayBuffer**: `pis/interpreter-support.md:676-696` — `new ArrayBuffer(len)`, `byteLength`, `slice`, `ArrayBuffer.isView`, `new Int16Array(length|array|iterable|array-like|typed array|ArrayBuffer)`, `from/of`, `buffer`/`byteOffset`/`byteLength`, 모든 뷰가 하나의 ArrayBuffer 위에 존재(`:696`). **`SharedArrayBuffer`·`Atomics`·detach 계열 미지원** (`:682`). **바이트 상한 10,000,000 bytes per typed array/buffer** (`:689`; `max_array_length` 10,000,000 elements, 버퍼는 그 8배 바이트 — `pis/rust/README.md:71`).
- async/Promise: async 함수·await·`for await` 지원(`pis/interpreter-support.md:27`, `:171-176`), `await` 재개 시 depth 0. 단 **`Promise` 객체가 호스트 값으로 넘어가는 것은 기본 차단**(`Error`/Promise 인자 → TypeError + await 안내, `:36-39`), 허용하려면 `TranslatePromises::Await|Error|Drop` (`psi/src/runtime.rs:169-177`).
- 모듈 시스템: Node 스타일 `import`/`require` 파싱은 있으나 **`export` 는 parse error**(`pis/interpreter-support.md:52-57`). `Runtime::modules`(`psi/src/runtime.rs:554-566`)는 "모듈 이름 → 전역 이름" 별칭일 뿐 실제 로더가 아니다. `compile_module`(`:845`)으로 호스트가 미리 컴파일한 모듈을 주입 가능.
- 그 외: strict mode 전용, `eval`/`Function` 생성자/`with` 없음, `Proxy`/`Reflect`/`Object.setPrototypeOf` 없음 — `pis/README.md:387-396`.

---

## ③ 감금 실체 — "ambient access 0"의 코드상 의미 + watcher 예산의 정확한 역할

**선언**: `pis/README.md:387-396`
```
- **No ambient I/O.** No `fetch`, `fs`, `process`, timers or host-engine globals; everything outside the program is a
  host function you passed.
- **No dynamic code.** No `eval`, `Function` constructor or `with`; programs are strict mode only.
- **No prototype mutation.** ...
```
보강: "Host access only through the globals a host provides with `Runtime.make`" — `pis/interpreter-support.md:43-44`.

**코드상 실체 3층**
1. 전역 표면 = 호스트가 `globals`/`extension` 으로 준 것만 (`psi/src/runtime.rs:529`, `psi/src/extension.rs:23`). 전역 객체 기본 미생성(`pis/interpreter-support.md:45-46`).
2. **시간·난수도 호스트 주입 객체** — `psi/src/runtime.rs:329-330`
   ```rust
   pub clock: Option<Arc<dyn crate::providers::ClockProvider>>,
   pub random: Option<Arc<dyn crate::providers::RandomProvider>>,
   ```
   주입: `.clock(...)` `psi/src/runtime.rs:704`, `.random(...)` 인접. 끄는 구현체 `DisabledRandom` (`psi/src/providers.rs:166-184`), `RandomProvider::fill_bytes/next_f64` (`:111-118`).
   **주의**: 기본값이면 `Date`/`toLocale*String` 은 **호스트 OS 시계**를 읽는다("With the default ... uses the host OS clock", `psi/src/runtime.rs:700-703`). 따라서 "ambient access 0"은 *시간 0*이 아니라 *호스트가 안 준 전역 0*이 정확한 의미다.
3. **동적 코드 실행 불가** = 컴파일 단계에서 `eval`/`Function`/`with` 거부(`pis/README.md:390`).

**파일·네트워크**: 코어 크레이트에 없다. 있으면 `psychoscript-std`(별도 크레이트)가 제공할 뿐이고, 이번 조사에서 그 크레이트 소스는 열지 않아 fs/fetch 활성 여부는 **미확인**(`rust/crates/psychoscript-std/Cargo.toml`).

**watcher 예산**: psychoscript에는 "watcher"라는 이름의 API가 **없다**. 이는 **baku 자체 구현**이다.
- `RunWatch::start(cancelled, budget, suspender)` — `baku/crates/ba-commands/src/handlers/script.rs:1753-1774`. 전용 스레드 이름 `"ba-script-watch"`(`:1761`), `CANCEL_POLL` 주기로 폴링하며 `(cancelled() || budget.spent()) && suspender.suspend(None).is_ok()` 이면 종료(`:2011`).
- `Budget` — 같은 파일 `:1913-1931`. 필드 `ms / from / started / waits: Arc<AdmissionWait> / spent: AtomicBool`. `spent()` 는 `started.elapsed() - waits.total() >= ms` (`:1925`) → **GPU admission 대기 시간은 예산에서 제외**한 순수 실행 시간 기준.
- 예산 초과 판정/중단: `:1358` `Ok(None) if budget.spent() => Err(budget.timed_out(...))`, `run_stopped()` `:1986-1988` (취소 플래그 or spent).
- 대응되는 psychoscript 측 협조적 중단 장치: `Suspender::suspend(&self, max_bytes: Option<usize>) -> Result<RunOutcome, SuspendError>` (`psi/src/program.rs:200-217`; doc: "Saves the run's state and stops it at its next step boundary"), `Program::suspender()` (`psi/src/program.rs:470-473`), 그리고 `Limits.timeout_ms`(`psi/src/runtime.rs:624`).

---

## ④ VM 상태 저장/복원 (세션 스냅샷, 힙 포함)

가능하다. 공개 API:
- `Session::save(&self) -> Result<Snapshot, SuspendError>` — `psi/src/session.rs:97`
- `Runtime::session(...)` — `psi/src/runtime.rs:790`; `Runtime::resume(&Snapshot)` — `:890`; `Runtime::resume_bytes(&[u8])` — `:895`
- 직렬화: `pub use snapshot::{Snapshot, SnapshotError, from_bytes, to_bytes};` — `psi/src/lib.rs:131`
- 세션 doc: "Between calls it saves as a suspended run does (`Session::save`), to continue in another process built from the same version." — `psi/src/session.rs:25-29`
- 호스트 사이드 상태: `Session::set_data/with_data/with_data_mut` — `psi/src/session.rs:1351-1364`; 값 루트 유지 `root/get_root/unroot` `:1264-1290`.
- 스냅샷은 빌드 대조로 검증된다("A snapshot is validated on resume against the build that wrote it") — `pis/README.md` Security model 절.

**치명 제약(핸들 스냅샷)**: 호스트 토큰을 값으로 물고 있는 run은 스냅샷이 **거부**된다 — `psi/src/host_function.rs:341-352`
```rust
/// Tokens serialize as `{}` under `JSON.stringify`, and snapshots reject runs holding reachable tokens.
pub fn token(payload: u64) -> Self { ... }
```
`Val::token` 은 48-bit(`TOKEN_MASK`) 인라인 슬롯. 즉 wgpu 핸들을 `Val::token` 으로 JS에 넘기면 그 세션은 스냅샷 불가 → baku/psychoscript-gpu는 대신 u64 핸들을 별도로 저장·복원한다(`gpu/lib.rs:503-534`, 아래 ⑥).

---

## ⑤ 라이선스 · 버전 · 배포

- 라이선스: `pis/LICENSE:1-3` — `MIT License` / `Copyright (c) 2026 Anomaly`. `pis/README.md:482` 도 "MIT", `test/test262` 는 test262 자체 라이선스.
- 크레이트 버전 (`rust/crates/*/Cargo.toml:3`)
  - `psychoscript` **0.9.0** (`psychoscript/Cargo.toml:3`, `license.workspace = true` `:6`)
  - `psychoscript-std` **0.7.0**
  - `psychoscript-gpu` **0.1.2** ("GPU canvases for PsychoScript programs: checks and replays the WebGPU batches a program records on a wgpu device the host gives" `gpu/Cargo.toml:8`)
  - `psychoscript-mobile` **0.4.7**
- crates.io 게시 여부
  - `psychoscript` 0.9.0 / `psychoscript-std` 0.7.0: **게시됨(간접 근거)** — baku가 `version = "=0.9.0"` / `"=0.7.0"` 로 의존(`baku/crates/ba-commands/Cargo.toml:18,20`)하고 `Cargo.lock` 에 registry 항목이 있다: `name = "psychoscript"` `baku/Cargo.lock:872` 이하 + `checksum = "417f79ab..."` `:907`, `psychoscript-std` `:904-907`.
  - `psychoscript-gpu` 0.1.2 게시 여부: **미확인** (crates.io 직접 조회 실패 — 이 세션에서 `curl` 권한 거부, websearch HTTP 403).
- npm: `pis/package.json:3-4` `"name": "psychoscript"`, `"version": "0.0.0"` → 저장소 내 표기는 0.0.0. **npm registry 게시본 존재/버전은 미확인**(직접 조회 실패).

---

## ⑥ wgpu 주입 관점 — Rust 호스트 데이터(버퍼 핸들) 왕복 방식

**(a) 기본 경계는 복사**: "values cross the boundary as copies (`HostValue`, ...), **except typed arrays**" — `pis/rust/README.md:22`; "Every value crossing in either direction is converted, never shared: plain objects and arrays are copied" — `pis/interpreter-support.md:807-808`.
**(b) 실행 결과로는 바이너리를 못 내보낸다**: "An ArrayBuffer, typed array or DataView in the result is rejected with a hint to encode it as text" — `pis/interpreter-support.md:36`. → GPU 리드백을 결과값으로 반환하는 경로는 **없음**(base64 텍스트로만).

**(c) 실제 대용량·무복사 경로는 동기 `direct` 호출 + 바이트 빌림**
- `HostFunction::direct` — `psi/src/host_function.rs:1333-1344` (인라인 실행, 호출 동안 값이 살아있음).
- `HostCtx::bytes(&self, v: Val) -> Option<&[u8]>` — `psi/src/session.rs:676`
- `HostCtx::bytes_mut(&mut self, v: Val) -> Option<&mut [u8]>` — `psi/src/session.rs:687` ← **GPU readback을 JS TypedArray에 제자리로 쓰는 경로**
- `TypedArray::with_bytes/with_bytes_mut` ("borrowed in place", 무복사) — `psi/src/host_function.rs:258-269`, 복사본은 `to_vec` `:276`.
- 상한: 뷰 하나 10MB(`pis/interpreter-support.md:689`), 버퍼 80MB(`pis/rust/README.md:71`).
- 비동기 op(`new_async`)는 `HostValue` 만 받으므로 대용량은 복사된다 → 큰 버퍼는 동기 direct + `bytes_mut` 조합이 유일한 무복사 통로.

**(d) psychoscript-gpu — wgpu 배치 리플레이 계약 (캔버스 전용)**
`gpu/lib.rs`
- `Gpu::new(...)` `:395` (호스트가 준 `wgpu::Device`/`Queue`), `device()` `:425`, `queue()` `:430`
- **`pub fn apply(&mut self, ops: &[Arg], bytes: &[u8]) -> Result<(), GpuError>` `:564`** ← ops(구조체 배열) + bytes(빌린 슬라이스, 무복사)로 배치 1개를 리플레이
- `poll()` `:627` (파일 상단 free fn `poll(device)` `:336`), 오류 `Gpu::error(key)` `:444`, 메모리 `memory()` `:449`
- 캔버스: `canvas(key)` `:472`, `resize` `:455`, `remove` `:463`, `end_frame` `:553`; `Canvas.texture` 는 `RENDER_ATTACHMENT | TEXTURE_BINDING | COPY_SRC` (`:141-147`)
- 핸들 수명/스냅샷: `last_handle()` `:503`, `restored(last)` `:510`, `saved_stops()` `:516`, `restore_stops()` `:534` (Val 토큰을 못 쓰는 제약의 우회)
- op 집합: `["buffer", handle, size, usage]`, `["writeBuffer", buffer, offset, byteOffset, byteLength]`, `copyBufferToTexture`, `setVertexBuffer`, `submit` 등 — `gpu/README.md:27,38,42,49,50,56`
- 기기 한도: WebGPU 기본값, 단 `maxTextureDimension2D` 4096 — `gpu/README.md:117`; run당 버퍼+텍스처 256MB — `:120`
- **리드백/컴퓨트 부재**: `gpu/src` 전체에서 `MAP_READ` / `mapAsync` / `copy_texture_to_buffer` / `compute` **grep 0건**(직접 실행). 문서도 "Compute is left out for now." — `gpu/README.md:6`. `Canvas` 는 렌더 결과를 합성하는 쓰기 방향 경로다.

**정리(사실만)**: psychoscript는 op 주입(①)과 무복사 바이트 왕복(⑥c)을 제공하므로 wgpu를 JS op로 노출하는 것 자체는 가능하다. 그러나 저장소가 제공하는 wgpu 어댑터 `psychoscript-gpu` 는 **캔버스 렌더 리플레이 전용**이며 GPU→JS 버퍼 읽기(readback)와 compute를 갖고 있지 않다. readback 경로는 우리가 `HostFunction::direct` + `HostCtx::bytes_mut` 로 직접 구현해야 한다. 이 선택(자체 readback op 계층 신설 vs psychoscript-gpu 상류 기여)은 설계 판단이므로 여기서 확정하지 않는다.

---

## 미확인 목록 (찾아본 위치)
1. Rust 엔진의 test262 통과 수 — `pis/rust/test262/`(`rust-skipped.txt` 6줄만 확인), `pis/.github/workflows/test262-rust.yml`.
2. `psychoscript-gpu` 0.1.2 의 crates.io 게시 여부 — crates.io 직접 조회 실패(셸 `curl` 권한 거부 / websearch 403). 저장소 내 힌트 없음.
3. npm `psychoscript` 게시본 — `pis/package.json:3-4` 는 `0.0.0` 표기뿐.
4. `psychoscript-std` 의 fs/fetch 노출 여부 — `rust/crates/psychoscript-std/` 소스 미열람.
5. psychoscript가 명시하는 ES 에디션 — `pis/README.md` 전체 grep 0건(테스트 리비전만 고정).