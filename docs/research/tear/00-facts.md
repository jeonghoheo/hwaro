# tear — 저장소·실행 실측 (2026-12-10)

조사 기준: `anomalyco/tear` dev 브랜치 shallow clone(`/tmp/tear-src`), npm `@anomaly/tear` 0.3.0(darwin-arm64), macOS arm64 / Node 22.23.5 / Bun 1.3.14.

## 저장소

| 항목 | 값 | 출처 |
|---|---|---|
| 만든 곳 | anomalyco (hex와 같은 조직) | GitHub |
| 스타 | 361 | GitHub |
| 라이선스 | MIT OR Apache-2.0 | `npm/tear/package.json` |
| 버전 | 저장소 0.3.1 / npm 배포 0.3.0 | `package.json`, `npm ls` |
| Rust LOC | 100,981 | `find . -name '*.rs' \| wc -l` |
| TS LOC | 122,686 | `find . -name '*.ts' \| wc -l` |
| 크레이트 | 11개 (`det`·`run`·`mbt-core`·`protocol`·`host`·`pbt`·`pbt-core`·`pbt-ffi`·`pbt-macros`·`pbt-conformance`·`cli`) | `ls crates` |
| 언어 표면 | TypeScript / Rust / Swift (+ browser·cloudflare 호스트) | `hosts/`, `pbt/` |
| 예제 | **21개** (README·목록은 22로 세는데 `retry-backoff`·`rare-path`가 2파일 이중집계) | `ls examples` |
| 미완성 표식 | `unimplemented!`/`todo!()` 0건 (벤더 C TODO 1곳: `crates/tear-det/c/tmath/__rem_pio2_large.c:414`) | `grep -rn crates/` |

## 실제로 돌려본 것 (macOS arm64)

1. `npm install -D @anomaly/tear` — 35초, 취약점 0, 네이티브 바이너리 `@anomaly/tear-cli-darwin-arm64` 자동 선택.
2. `npx tear init shop` — `PASS initialized test (typescript) in /tmp/tear-smoke/shop`
3. `npx tear test shop/shop.tear.ts --plant-bug` — **FAIL (의도대로)**:
   - `assert:total (assert)` at step 2: `expected 3, observed 4`
   - 2스텝으로 축소된 최소 반례: `Add({n:1})` → `Add({n:2})`
   - 재현 토큰 발급: `tpbt1_VFBCVAEBsxiADk5zZUMCAAACAAAAAAABAgAAAACRIAv8`
4. `npx tear test shop/shop.tear.ts --test shop --plant-bug --replay tpbt1_VFBCVAEB…` — **FAIL 재현 성공**, exit **1**, 같은 2스텝·같은 값(`expected 3, observed 4`).
   - 함정: `--plant-bug`를 빼고 리플레이하면 `PASS`가 나온다. 재현에는 버그 조건까지 같이 넘겨야 한다(실측).
5. `npx tear test shop/shop.tear.ts --fixed --runs 50` — **PASS 50/50, 600 steps**, exit 0.
6. 모델 크기: 스캐폴드 모델 `shop.tear.ts`가 **36줄**(host 정의 + 액션 2개 + 불변식 1개). 최소 예제는 10줄(`examples/shell-runner/test/unlinked.system.ts`).

종료코드 실측: `0`=pass, `1`=fail/반례 확인. `2`(bounded)·`3`(usage)는 미검증.

## 엔진 구조 (요약)

- **결정성 주입**: `LD_PRELOAD`(Linux) / `DYLD_INSERT_LIBRARIES`(macOS) / Detours(Windows)로 자식 프로세스에 shim 주입. 4KiB 공유메모리(`TEAR_SHM`)에 가상 시계·시드·RNG·타이머를 두고 vDSO까지 패치(`crates/tear-det/c/linux/libtear_det.c:5167`).
- **호스트 기동**: `Command::spawn`으로 별도 자식 프로세스, fd 3(요청)/4(응답) 파이프(`crates/tear-run/src/host_link/process.rs:693`, `crates/tear-protocol/src/channel.rs:3-12`). 소켓 다이얼인 경로도 있음.
- **비동기 순서 선택**: `StepScheduler::pick`이 runnable 중 하나를 골라 결정을 기록(`crates/tear-mbt-core/src/schedule/stream.rs:275-343`). 전략 random/pct/default/none.
- **재현**: `tpbt1_` 토큰 = 버전+CRC32C+시드+**선택 테이프**(atom별 value/width/shrink_toward). 리플레이는 시드 재생이 아니라 저장된 atom을 그대로 재공급(`crates/tear-pbt-core/src/runner/drive.rs:318-376`).
- **축소**: 재실행 기반 6패스 shortlex(`crates/tear-pbt-core/src/shrink/mod.rs`).

## 신뢰 경계

- 저장소 커밋 수가 적다(성숙도는 `04-risk.md`).
- macOS 하드닝 런타임/SIP 앱에는 주입이 막힌다 — 서명된 앱을 직접 구동하는 용도로는 못 쓴다(`04-risk.md`).
- 이 문서의 숫자는 위 명령을 실제로 돌린 값이다. 돌리지 않은 항목은 각 파일에서 "미검증"으로 적었다.
