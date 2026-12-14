# baku 저장소 코드 수준 분석

- 대상: `https://github.com/anomalyco/baku` (기본 브랜치 `dev`, HEAD `71d6d64`, 워크스페이스 버전 `0.4.30`)
- 클론: `git clone --depth 1 https://github.com/anomalyco/baku /tmp/baku-src` (읽기 전용, 수정 없음)
- 규모: `crates/` 아래 Rust 115,449줄 + Blender 소스 패치 1개(700 KB) + 릴리스/사이트 스크립트
- 라이선스: `Cargo.toml` `license = "GPL-3.0-or-later"` (Blender를 링크하므로 GPL 전염이 구조적으로 불가피)

## 0. 결론 요약 (핵심 질문에 대한 답)

**구형·인텔 맥북에서는 사실상 쓸 수 없다.** 막는 것은 GPU가 아니라 **배포물과 사전 빌드 라이브러리의 아키텍처**다. baku는 Blender를 "별도 실행 파일로 호출"하는 도구가 아니라 **Blender 자체를 공유 라이브러리(`libbaku.dylib`)로 개조해 데몬 프로세스 안에 링크**하는 도구이므로, Blender가 그 기계용으로 존재하지 않으면 대체 경로가 없다.

- 설치 스크립트가 `Darwin-x86_64`를 명시적으로 거부한다 — `.github/release/install.sh:48-51`
- 릴리스 파이프라인이 플랫폼 집합을 `linux-x64 darwin-arm64`로 하드코딩한다 — `.github/workflows/release.yml:456`
- 소스 빌드도 인텔 맥에서는 막힌다: Blender 빌드 스크립트가 macOS 프리컴파일 의존성 디렉터리를 `macos_arm64`로 고정한다 — `tools/build-blender.sh:43`
- 원격 daemon 연결은 **공식 기능이 아니다**(전송 계층 문서가 "Local client <-> daemon transport"). 다만 `--socket`/`--token` 전역 플래그가 있어 SSH 유닉스 소켓 포워딩으로 우회할 여지가 이론상 있다(8절, 미검증·비권장).

---

## ① 이 도구가 무엇을 하고, 에이전트에게 어떤 가치를 주는가

### 정체
"에이전트 우선(agent-first) 헤드리스 Blender"다. Rust로 작성된 **데몬 + CLI + MCP 서버** 3종 세트이고, 사용자가 쓰는 언어는 Python이 아니라 **Psychoscript**(bpy 스타일 JavaScript)다.

- `README.md:12` — "Runs on Linux x86_64 and macOS on Apple silicon."
- `README.md:14-16` — "Agents write Psychoscript. Blender does the rest. / No add-on, no arbitrary Python: agents get a confined language, exact rollback and snapshots in a headless Blender that stays warm."
- `crates/ba-daemon/src/lib.rs:3` — "One `ba-daemon` process owns one in-process Blender 5.3 context (initialised on the main thread), serves many Unix-socket clients, and executes commands through a single main-thread actor."

### 에이전트에게 주는 가치 (코드로 확인되는 것)
1. **웜(warm) 세션**: 한 번 뜬 Blender를 named session으로 계속 재사용한다. `session.open`은 첫 라운드에만, 이후에는 살아있는 씬을 편집한다 — `.opencode/skills/baku/SKILL.md:13` ("Never open the same source file again: later rounds edit the live session.").
2. **Python 실행 금지 = 샌드박스**: 에이전트가 임의 Python을 못 쓰고, VM 안에서 `ba` 네임스페이스로만 Blender를 만진다 — `crates/ba-spec/src/specs/script.rs:3-4` "the program runs in a bytecode VM inside the daemon with no file, network, process or timer access. Its only reach is the `ba` namespace". `bpy.ops` 중 코드를 실행할 수 있는 연산자는 거부된다(`BA_ERR_OP_REFUSED`, `crates/blender-sys/src/lib.rs:26`).
3. **정확한 롤백·스냅샷**: 스냅샷은 스크래치의 `.blend`로 뜨고, 모든 데이터블록 해시로 diff한다 — `crates/ba-spec/src/specs/snapshot.rs:41-42` ("Becomes the current snapshot; the previous current snapshot becomes its parent, which snapshot.restore steps back through."). 스크립트 실패 시 기본 롤백 — `SKILL.md:30` ("A failed `ba` call exits non-zero (scripts roll back by default)").
4. **에이전트가 볼 수 있는 렌더**: 렌더 결과를 모델 입력 크기 JPEG/PNG로 줄이고, 휘도 통계까지 돌려준다 — `crates/ba-imaging/src/lib.rs:3-11` (`model_image_rgba8`, `compute_image_stats`).
5. **도구 자기설명**: `ba guide`, `ba describe <command>`, `ba --help`로 스키마를 에이전트가 직접 읽게 한다 — `README.md:28-30`.

### 구조 (크레이트 지도)
`Cargo.toml:3-16` 기준 12개 크레이트:

| 크레이트 | 역할 (근거) |
|---|---|
| `blender-sys` | `libbaku`(Blender 5.3) C ABI FFI 바인딩 — `crates/blender-sys/src/lib.rs:1` |
| `ba-protocol` | 와이어 프레임·전송·shm·플랫폼 경로 |
| `ba-spec` | 명령 레지스트리/스키마 (14개 spec 모듈: asset, bake, bulk, camera, config, job, mesh, render, scene, schema, script, session, snapshot, spatial) |
| `ba-imaging` | 렌더 후처리(통계·모델용 축소·컨택트시트) — Blender 의존 없음 |
| `ba-supervisor` | 세션 수명주기, 소켓 경로, GPU 슬롯 큐, VRAM |
| `ba-commands` | 실제 핸들러 (scene/render/snapshot/script/…) |
| `ba-daemon` | Blender를 인프로세스로 소유하는 서버 |
| `ba-mcp` | MCP stdio 서버 (`ba mcp --session main`) |
| `ba-cli` | `ba` — "links only libc: no libbaku.so DT_NEEDED" (`crates/ba-cli/src/main.rs:1`) |
| `ba-bench`, `ba-proof`, `ba-test-support` | 벤치/증명/테스트 지원 |

`tear/`는 별도 워크스페이스로 남아 있는 초기 프로토타입(구 이름 흔적: `tools/check-old-name.sh`가 `blender-agent`/`BLENDER_AGENT`를 금지어로 검사)이며 제품 경로가 아니다.

---

## ② Blender 의존이 어느 계층·어느 파일에서 어떤 방식으로 쓰이는가

의존은 **프로세스 경계가 아니라 링크 경계**에 있다. Blender는 자식 프로세스로 스폰되지 않는다(저장소 전체에 blender 실행 파일을 spawn하는 호출 없음). 대신:

1. **Blender를 공유 라이브러리로 다시 빌드한다.** `tools/build-blender.sh:5` — "Builds stock Blender v5.3.0 (commit 02f0899d78e3) as a shared library with: `WITH_BAKU_LIB=ON` (exports `ba_*` C ABI symbols)". 결과물은 `libbaku.so`(Linux) / `libbaku.dylib`(macOS).
2. **패치가 C ABI 셰임을 심는다.** `patches/blender-5.3-ba-lib.patch` — 69개 파일 diff(700,172 bytes), 첫 hunk가 `option(WITH_BAKU_LIB "Build Blender as a shared library (libbaku.so) with C ABI shim" OFF)`. GHOST headless(`GHOST_SystemHeadless.hh`), Cycles 세션, Metal BVH까지 건드린다. 이 패치의 sha256이 라이브러리에 내장되어 `ba_lib_patch()`로 보고된다(`tools/build-blender.sh:21-22`).
3. **Rust 쪽 링크 지점은 단 한 곳.** `crates/blender-sys/build.rs:7-19` — `BAKU_LIB_DIR`(기본 `~/opt/baku/lib`)에서 `libbaku.dylib`/`libbaku.so`/`baku.dll`을 찾고, 없으면 `panic!("{lib_file} not found at {}. Run tools/build-blender.sh or set BAKU_LIB_DIR.")`.
4. **링크하는 바이너리는 데몬이다.** `blender-sys` 의존: `crates/ba-daemon`, `ba-commands`, `ba-bench`, `ba-proof`. `ba-cli`는 의존하지 않는다(`crates/ba-cli/Cargo.toml`). 즉 **무거운 것은 `ba-daemon` 하나**.
5. **호출 규약.** "All calls must occur on Blender's main thread (the thread that called `ba_init`)" — `crates/blender-sys/src/lib.rs:3`. 데몬은 이 제약을 단일 메인스레드 액터로 지킨다(`crates/ba-daemon/src/lib.rs:3-6`).
6. **bpy 노출.** Psychoscript VM에 `bpy`, `D`(=`bpy.data`), `C`(=`bpy.context`), `bulk`(타입 배열 메시 업로드)를 전역으로 준다 — `crates/ba-spec/src/specs/script.rs:14-16`. "D and C are bpy.data and bpy.context, with RNA properties, collections, ops and ID properties as in bpy."
7. **Blender 버전 고정.** 5.3.0 / commit `02f0899d78e3`. 다른 Blender를 쓰는 옵션은 없다(패치·ABI·심볼 이름이 전부 이 버전 기준).

**의존 계층 요약**: `ba` CLI(가벼움) → 유닉스 소켓 → `ba-daemon` → `blender-sys`(FFI) → `libbaku.dylib` = **Blender 5.3 본체**. 저사양 판단에서 결정적인 것은 이 마지막 고리다.

---

## ③ 입력 → 출력 파이프라인

### 입력
1. **.blend 파일** — `session.open({path})` 또는 빈 씬 `session.reset({width,height,fps})` (`SKILL.md:13`).
2. **Psychoscript 프로그램** — `script.run`의 `code`(소스) 또는 `path`(파일). VM은 데몬 안에서 돌고 `ba.<group>.<command>({...})`를 `await`로 호출한다(`crates/ba-spec/src/specs/script.rs:1-4`). CLI 형태는 `ba --session <name> script --root <dir> --timeout_ms N -`(stdin), MCP 형태는 `script_run` 도구의 `code`.
3. **JSON 파라미터** — 명령별 스키마는 `ba-spec` 레지스트리에서 오고, CLI가 타입 강제 변환을 한다(`crates/ba-cli/src/main.rs:3-5`).
4. **에셋/오디오** — `asset.*`, `render.sequence`의 `audio`(WAV/FLAC/MP3/AAC → AAC mux).

### 실행 경로
CLI/에이전트 → `~/.baku/sockets/<session>.sock`(유닉스 스트림) → 데몬 메인스레드 액터 → 핸들러 → `libbaku` → Blender/bpy. 프레임은 "4-byte big-endian length + JSON `Request`/`Response`/`ProgressEvent`"(`crates/ba-daemon/src/lib.rs:16-18`). 긴 작업은 FIFO 잡 큐로 가고 `job.wait --stream_progress`로 프레임별 진행률·취소가 흐른다(`crates/ba-daemon/src/lib.rs:20-30`).

### 출력 (형식 포함)
| 산출물 | 형식/세부 | 근거 |
|---|---|---|
| 스틸 렌더 | PNG (`render.frame` → `path`) | `crates/ba-spec/src/specs/render.rs`, `SKILL.md:24` |
| 프레임 시퀀스 | `out_dir`에 `frame_####.png` 1장/프레임 (기존 파일 덮어씀) | `render.rs:493-495` |
| 동영상 | MP4 **H.264 CRF 20, yuv420p**, 라이브러리 내장 FFmpeg로 기록 | `render.rs:516-520` |
| 컨택트시트 | 타일 합성 이미지 + 라벨/타이틀 (ba-imaging의 순수 Rust 합성기) | `crates/ba-imaging/src/lib.rs:8`, `render.rs:493` |
| 에이전트용 프리뷰 | 모델 입력 크기 JPEG/PNG, base64 또는 파일(`previews`) | `crates/ba-imaging/src/lib.rs:9` |
| 이미지 판정 | 휘도 통계(`mean_luma`), 타일 휘도, 픽셀 diff | `crates/ba-imaging/src/lib.rs:12-15` |
| 씬 파일 | `.blend` 저장(`session.save`) — "The saved `.blend` is the source of truth" | `SKILL.md:9` |
| 스냅샷 | 런타임 폴더 스크래치의 `.blend` + 데이터블록 해시 | `snapshot.rs:41-42` |
| 명령 응답 | JSON. 32 KiB 초과 시 `result`는 null이고 `result_file` 경로를 준다(`max_result_mb` 기본 64 MiB) | `SKILL.md:40` |

스크래치 위치: `<runtime>/scratch/<session>-<pid>/` (스냅샷·자동 명명 렌더·메시 버퍼). "a 950 MB scene saves and restores there no slower than in /dev/shm" — `crates/ba-protocol/src/platform.rs:39-41`. 즉 **씬 1GB급 .blend 쓰기가 일상적으로 일어난다**(디스크·메모리 요구의 실마리).

---

## ④ 실행 요구사양 (OS·아키텍처·Blender·메모리/GPU)

### 공식 지원 (문서·설치 코드)
- **Linux x86_64**: glibc ≥ 2.28, `zstd`, X11/OpenGL 클라이언트 라이브러리(`libX11`, `libXext`, `libSM`, `libICE`, `libGL`) — `.github/release/install.sh:29-31`, `:104`.
- **macOS Apple silicon만**: `Darwin-arm64` → `darwin-arm64`(`install.sh:50`). 그 외는 `fail "no ... build for $(uname -s) $(uname -m); there are builds for Linux x64 and macOS on Apple silicon"`(`install.sh:51`).
- 릴리스 고정 집합: `[ "$PLATFORMS" = "linux-x64 darwin-arm64" ]` — `.github/workflows/release.yml:456`.
- Windows: 코드에 경로가 있으나(전송 계층 loopback TCP, `baku.dll`) 릴리스 대상이 아니다.

### Blender
- **5.3.0 (commit `02f0899d78e3`) 필수**, `WITH_PYTHON=ON`(내장 Python은 `python.*`/`addon.*` 능력으로만), USD/Alembic/OpenVDB/OpenSubdiv/OIDN/MaterialX/Fluid/Bullet/Jolt 전부 ON, `WITH_HEADLESS=ON` — `tools/build-blender.sh:5-11`.
- 이 라이브러리는 **설치 스크립트로 받는 배포물에 포함**된다("Installs @NAME@ (@CLI@ and the Blender library it drives)" — `install.sh:2`). 즉 별도 Blender 설치가 아니라 **Blender 전체가 딸려 온다**(레퍼런스 빌드 시간만 32코어 Linux에서 ~6분 27초 — `build-blender.sh:16`).

### GPU / 메모리
- **GPU는 필수가 아니다.** `gpu` 미사용 시 `init_gpu = 0`으로 Blender를 초기화한다("Without it Blender is initialised with `init_gpu = 0`: no Vulkan device, no OptiX context") — `crates/ba-daemon/src/lib.rs:33-36`. Cycles는 CPU로 돈다. 단 **EEVEE/Workbench는 GPU 백엔드가 있어야 한다** — `SKILL.md:51` "If Vulkan fails to start, the session falls back to CPU (Cycles only; EEVEE and Workbench need a working GPU backend)."
- 디바이스 선택 순서: `OPTIX, CUDA, HIP, ONEAPI, METAL, then CPU` — `crates/ba-spec/src/specs/config.rs:38`.
- GPU 어드미션 상수: `VRAM_HEADROOM_MIB = 1024`, `MIN_WORKER_VRAM_MIB = 512` — `crates/ba-supervisor/src/vram.rs:151,154`. VRAM 읽기는 NVML(Linux/NVIDIA) 중심이고 그 외에는 unknown으로 떨어진다(`vram.rs` 테스트 `readings_follow_the_backend`).
- **RAM/CPU 최소 사양은 저장소 어디에도 수치로 명시되어 있지 않다.** 관측 가능한 대리 지표만 있다: 950 MB급 씬 저장/복원(`platform.rs:39`), 스냅샷이 RAM을 소모한다는 명시("consumes RAM" — `snapshot.rs:43`), 그리고 인프로세스 Blender + 내장 Python + Cycles 커널을 한 프로세스에 얹는다는 사실.
- **미확인**: 실제 RSS/최소 코어 수. `ba-bench` 크레이트는 있으나 하드웨어 하한 표는 없다.

---

## ⑤ Blender를 못 돌리는 (인텔 가능성) 맥북에서 쓸 방법이 있는가

### 판정: **공식 경로 없음.** 세 겹으로 막힌다.

**막힘 1 — 설치 단계 (아키텍처 거부)** — `.github/release/install.sh:48-51`
```
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64 | Linux-amd64) platform="linux-x64" ext="tar.zst" ;;
  Darwin-arm64) platform="darwin-arm64" ext="tar.xz" ;;
  *) fail "no $name build for $(uname -s) $(uname -m); there are builds for Linux x64 and macOS on Apple silicon" ;;
esac
```
`uname -m`이 `x86_64`인 맥은 즉시 실패한다. 다운로드조차 시작하지 않는다.

**막힘 2 — 배포물 자체가 없음**
`.github/workflows/release.yml:456` — `[ "$PLATFORMS" = "linux-x64 darwin-arm64" ] || { echo "::error: Stable releases need every platform..."; exit 1; }`. `darwin-x64` 아티팩트는 만들어지지 않는다.

**막힘 3 — 소스 빌드도 인텔 맥에서 성립하지 않음**
`tools/build-blender.sh:39-58`에서 Darwin 분기가 **플랫폼 의존성 디렉터리를 arm64로 고정**한다:
```
Darwin)
  export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
  PLATFORM_LIBS="macos_arm64"
  LIB_FILE="libbaku.dylib"
  PLATFORM_ARGS=(
    -DWITH_METAL_BACKEND=ON
    -DWITH_VULKAN_BACKEND=OFF
    -DWITH_CYCLES_DEVICE_METAL=ON
    -DWITH_CYCLES_DEVICE_CUDA=OFF
    -DWITH_CYCLES_DEVICE_OPTIX=OFF
  )
```
이어서 `LIBDIR="${BLENDER_LIBDIR:-${BLENDER_DIR}/lib/${PLATFORM_LIBS}}"`(`:72`), 없으면 `git clone ... blender/lib-macos_arm64.git`(`:86`). 인텔 맥에서 이 스크립트를 그대로 돌리면 **arm64 프리컴파일 의존성으로 x86_64를 링크하려다 실패**한다. 스크립트에 `uname -m` 분기나 `macos_x64` 경로는 없다(파일 전체에서 `macos_arm64` 1곳, `linux_x64` 1곳뿐). 게다가 Blender 5.3 본체를 cmake+ninja로 통째 빌드해야 하는데, 레퍼런스가 "32-core Linux, 28 Ninja jobs + ld.lld"로 6분 27초(`:16`)다 — 저사양 구형 맥북에서는 현실적이지 않고, macOS 프리컴파일 libs의 x86_64 배포 여부는 저장소 밖 사실이라 **미확인**.

**막힘 4(성격 다름) — GPU가 아니라 링크다.** 위 세 겹은 전부 "Blender-as-library" 구조에서 나온다(`blender-sys/src/lib.rs:1`, `ba-daemon/src/lib.rs:3`). Blender를 못 돌리는 기계에서 baku가 못 도는 이유는 "렌더가 느려서"가 아니라 **`libbaku.dylib`을 로드할 수 없어서**다. `blender-sys/build.rs:45`가 그 지점에서 `panic!`으로 죽는다.

### 회피 옵션 검토 (요청된 원격 daemon 포함)

| 옵션 | 성립 여부 | 근거 |
|---|---|---|
| A. 그 맥북에 직접 설치 | **불가** | `install.sh:51` 아키텍처 거부 |
| B. 그 맥북에서 소스 빌드 | **사실상 불가** | `build-blender.sh:43` `macos_arm64` 고정 + Blender 5.3 전체 빌드 |
| C. 공식 원격/클라이언트-서버 모드 | **없음** | 전송 계층이 "Local client <-> daemon transport"(`transport.rs:3`)이고 엔드포인트는 세션 소켓 파일 `<root>/sockets/<id>.sock`(`ba-supervisor/src/paths.rs:123`). 원격 옵션·SSH 옵션·호스트 인자 없음. Windows용 loopback TCP 경로조차 **비루프백 주소를 거부**한다("endpoint file names a non-loopback address" — `transport.rs`의 `read_endpoint`) |
| D. 컨테이너/가상화로 우회 | **불가** | 저장소에 Dockerfile/Nix/flake 없음(전체 트리 검색 0건). 게다가 호스트가 x86_64 macOS면 결국 B와 같은 벽 |
| E. SSH 유닉스 소켓 포워딩 + 원격 리눅스/애플실리콘 머신 | **이론상 가능, 미지원·미검증** | `ba` CLI에 `--socket`, `--token`, `--runtime-dir` 전역 플래그가 있다(`crates/ba-cli/src/args.rs:3,31,112`). 따라서 `ssh -L /tmp/b.sock:<remote>:~/.baku/sockets/main.sock` 같은 StreamLocalForward로 이미 도는 데몬에 붙는 것은 **구조상 배제되지 않는다**. 단 ①공식 문서·테스트 없음, ②`ba` 바이너리를 x86_64 macOS용으로 직접 빌드해야 함(`ba-cli`는 `blender-sys` 미의존이라 이 부분만은 가능성 있음 — `crates/ba-cli/Cargo.toml`), ③**경로 의미가 전부 데몬 호스트 기준**이라 렌더 결과·`fs` 루트·`previews`가 원격에 남는다(`script.rs`의 `fs`는 "under root"), ④프로토콜 버전 불일치 시 `daemon_stale` 거부 |
| F. 다른 머신에서 baku 운영 + 그 맥북은 결과만 소비 | **가장 현실적** | 산출물이 파일(PNG/MP4/.blend/JSON)이므로 파일만 가져오면 된다. 다만 이건 "그 맥북에서 baku를 쓴다"가 아니라 "다른 기계에서 baku를 쓴다"에 해당 |

### 그래서 무엇이 막는가 (한 줄)
**"Blender 5.3을 공유 라이브러리로 개조해 링크한다"는 설계 + "linux-x64 / darwin-arm64 두 아키텍처만 배포한다"는 정책.** GPU 부재는 막는 요인이 아니다(Cycles CPU 폴백 존재). 따라서 (a) 애플 실리콘 맥(또는 리눅스 x64)을 daemon 호스트로 두거나, (b) baku를 포기하고 Blender를 직접 쓰는 쪽이 코드 근거에 부합한다.

---

## 6. 이 환경(사용자 맥북)에 대한 적용 — 관측과 한계

- 사용자 맥북이 `uname -m` = `x86_64`라면 ⑤의 A·B·C·D가 모두 닫힌다. 설치 스크립트 한 줄로 판정 가능: `uname -s -m` 결과가 `Darwin-x86_64`면 즉시 탈락, `Darwin-arm64`면 GPU 없이도 Cycles CPU로 동작 가능.
- 이번 분석에서 **실행하지 않은 것**: baku 설치·실행, `libbaku` 로드, 실제 렌더. 따라서 성능 수치(프레임 시간, RSS)는 전부 미확인이다. 이 문서의 요구사양은 저장소 코드/문서 진술에 한정된다.

## 7. 미확인 / 추가 확인이 필요한 항목
1. 사용자 맥북의 실제 아키텍처·모델·RAM (미확정 — 위임 봉투에 "인텔 가능성"으로만 표기됨).
2. Blender 5.3의 macOS x86_64 프리컴파일 라이브러리 배포 여부(저장소 밖).
3. baku 실행 시 실제 메모리 사용량(RSS). 저장소에 하한 표 없음.
4. 원격 소켓 포워딩(E안)의 실제 동작 여부 — 비공식 추론이며 테스트 없음.

## 8. 근거 파일 색인 (모두 `/tmp/baku-src` 기준, 읽기 전용)

- `README.md:12-30` — 지원 플랫폼, 설치, 에이전트 설정 절차
- `Cargo.toml` — 워크스페이스 12 크레이트, 버전 0.4.30, GPL-3.0-or-later
- `tools/build-blender.sh:5-22,39-58,72,86` — Blender 5.3.0 라이브러리 빌드 레시피, `macos_arm64`/`linux_x64` 고정, Metal, 빌드 시간
- `patches/blender-5.3-ba-lib.patch` — 69파일 diff, `WITH_BAKU_LIB` C ABI 셰임
- `crates/blender-sys/src/lib.rs:1-32` — FFI 표면, `BA_ERR_OP_REFUSED`, 메인스레드 제약
- `crates/blender-sys/build.rs:7-19,45` — `BAKU_LIB_DIR`, 라이브러리 부재 시 panic
- `crates/ba-daemon/src/lib.rs:1-40` — 인프로세스 Blender, 소켓/토큰/프레임/잡 큐/GPU 초기화
- `crates/ba-daemon/Cargo.toml` — `script` 피처(VM), `blender-sys` 의존
- `crates/ba-cli/src/main.rs:1-5`, `crates/ba-cli/Cargo.toml`, `crates/ba-cli/src/args.rs:3,112` — CLI는 경량, `--socket`/`--token`
- `crates/ba-protocol/src/transport.rs:1-13` — "Local client <-> daemon transport", 비루프백 거부
- `crates/ba-protocol/src/platform.rs:39-41` — scratch 경로, 950 MB 씬
- `crates/ba-supervisor/src/paths.rs:123-135` — 세션 소켓 경로 규칙
- `crates/ba-supervisor/src/vram.rs:151,154` — VRAM 헤드룸/최소치
- `crates/ba-spec/src/specs/script.rs:1-16` — Psychoscript VM 계약, bpy/D/C/bulk
- `crates/ba-spec/src/specs/render.rs:493-520` — 시퀀스 PNG, MP4 H.264 CRF20/yuv420p, 오디오 mux
- `crates/ba-spec/src/specs/snapshot.rs:41-43,79-80` — 스냅샷/롤백/RAM 소모
- `crates/ba-spec/src/specs/config.rs:38` — 디바이스 AUTO 순서와 백엔드 요구
- `crates/ba-imaging/src/lib.rs:1-15` — Blender 무관 이미징 경로
- `.github/release/install.sh:2,29-31,48-51,104` — 지원 플랫폼 분기, glibc, 배포물 구성
- `.github/workflows/release.yml:456` — `PLATFORMS = "linux-x64 darwin-arm64"`
- `.opencode/skills/baku/SKILL.md:9-51` — 에이전트 운용 루프, CPU 폴백, 예산/결과 크기 규칙