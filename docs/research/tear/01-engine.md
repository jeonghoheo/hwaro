# tear 엔진 — 무엇을 결정적으로 만드는가

tear는 **테스트 프레임워크가 아니라 "앱을 실제로 돌리는 시뮬레이터"**다. 코드를 고치지 않고 자식 프로세스에 주입해서 시간·난수·네트워크를 가로챈다.

## 3층 구조

| 층 | 하는 일 | 크레이트 |
|---|---|---|
| 결정성 shim (네이티브) | `LD_PRELOAD`(Linux) / `DYLD_INSERT_LIBRARIES`(macOS) / Detours(Windows)로 프로세스에 주입. 4KiB 공유메모리(`TEAR_SHM`)에 가상 시계·시드·RNG·타이머를 두고 vDSO까지 패치 | `tear-det` |
| 구동 (프로세스) | `Command::spawn`으로 별도 자식 프로세스, **fd 3=요청 / 4=응답** 파이프. 소켓 다이얼인 경로도 있음 | `tear-run`, `tear-protocol` |
| 엔진 (순수) | I/O 없는 상태 탐색기. 액션 순서를 고르고 불변식을 매 스텝 검사 | `tear-mbt-core` |

핵심 근거:
- 시계 가로채기 `crates/tear-det/c/linux/libtear_det.c:5167`, 난수 `:552`, 타이머·seccomp `:4310`, 네트워크 차단/리다이렉트 `:6307`
- 주입 설정 `crates/tear-det/src/config.rs:292,305`, 공유메모리 레이아웃 `crates/tear-det/src/shm.rs:9-24`
- 호스트 기동 `crates/tear-run/src/host_link/process.rs:693`, 채널 `crates/tear-protocol/src/channel.rs:3-12`
- 비동기 순서 선택 `crates/tear-mbt-core/src/schedule/stream.rs:275-343` — runnable 태스크 중 하나를 골라 결정을 기록. 전략 `random/pct/default/none`(`:25-46`)

## 재현 토큰이 "진짜"인 이유

`tpbt1_` 토큰 = 버전 + CRC32C + 시드 + **선택 테이프**(atom별 `value/width/shrink_toward`).

리플레이는 **시드를 다시 재생하는 게 아니라 저장된 atom을 그대로 재공급**한다(`crates/tear-pbt-core/src/runner/drive.rs:318-376,712,726`). 그래서 엔진 알고리즘이 바뀌어도 같은 실패가 나온다. 축소는 재실행 기반 6패스 shortlex(`crates/tear-pbt-core/src/shrink/mod.rs:101,141`).

## PBT와 MBT의 차이

- **PBT**: 입력을 생성해 규칙 하나를 검사. 기존 러너(Bun·Vitest·Jest·node:test·cargo test·Swift Testing·XCTest) 안에서 돈다. Rust/TS/Swift가 **같은 엔진**을 공유하고 언어 간 스펙(`pbt/spec/`)에 정합성 벡터가 있다.
- **MBT**: 액션 시퀀스를 탐색하며 매 스텝 불변식을 검사. 여기서 결정성 주입과 `tear view` 리플레이 뷰어가 붙는다.

## 실무상 의미

1. **모킹을 안 한다.** 가짜 서비스는 LLM·결제처럼 바깥 세계에만 둔다. 나머지는 진짜 코드가 진짜 프로세스에서 돈다.
2. **경합이 테스트에서 재현된다.** check-then-act, lost update, double claim이 "가끔 프로덕션에서" 대신 "항상 2스텝으로" 나온다.
3. **대가는 주입이다.** 서명·하드닝 런타임·SIP 앱에는 `DYLD_INSERT_LIBRARIES`가 막힌다. 앱 자체를 구동하는 용도로는 못 쓰고, 앱의 **순수 로직**에만 쓸 수 있다.

미검증: 브라우저 호스트(`hosts/browser`)와 Cloudflare 호스트(`hosts/cloudflare`)는 이번에 돌려보지 않았다. Windows 경로도 미검증.
