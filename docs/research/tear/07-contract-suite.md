# 07 — hwarod 결정론 계약 스위트 (단위 B, 설계 §9)

스위트: `stage3/tear/`. 자식 프로세스 `hwarod daemon --root <mktemp> --sock <mktemp>/hwaro.sock`를 격리 구동하고
유닉스 소켓 JSON-lines(mcp.rs와 같은 op 집합: ping/create_session/submit/status/result/cancel/load_session/list/shutdown)로 검증한다.
가상 클록·StepScheduler는 쓰지 않는다(설계 §9 선택 사항, baku도 미사용).

seam: 기존 `--root`/`--sock`(main.rs)이 그대로 seam이다. 미지정 시 기본값 불변(root=CARGO_MANIFEST_DIR,
sock=root/run/hwaro.sock) — 코드 수정 0줄. 개발 데몬(stage3/run/hwaro.sock)과 충돌 없음.

| # | 계약 | 결과 | 실측 |
| --- | --- | --- | --- |
| a | 잡 순서·동시성 1 | 통과 | 2잡 순차, maxRunning=1, j2.started(…051) == j1.finished(…051), 8프레임×2 |
| b | 결정론(같은 script+seed 2회) | 통과 | 96x72/3f md5 2c6d66…, aad33e…, 8b8b09… (2회 일치) |
| c | 웜/콜드 동등 | 통과 | 웜 deec95…, cold 별 프로세스 deec95… (3/3 일치) |
| d | 파라미터 계약 | 통과(거부) | frames=3601 → bad_params, fps=121 → bad_params, frames=3600/fps=120 허용 |
| e | cancel | 통과 | 대기 잡 즉시 canceled, 렌더 중 canceled(frames_done=3/160), 잔여 부분 프레임 0 |
| f | snapshot save→load→재렌더 | 통과 | 스냅샷 1173B, 다른 프로세스 s1 로드 후 md5 3f8cd1…/f6ce76…/936a23… 동일 |
| g | concurrency (2데몬: 살아있는 소켓·사용 중 root 거부, 다른 root+sock 병행) | 통과 | 살아있는 소켓 재기동 exit=2 `SOCKET IN USE … (pid=…) — refusing to start`, 첫 데몬 ping·렌더 정상; 같은 root 다른 sock exit=2 `ROOT IN USE`; `kill -9` 뒤 같은 root 재기동 = `stale root lock removed` + READY; 2데몬 동시 렌더 md5 22bd1e…/ec2e9e…/baabee…/ee18b8… = 직렬 참조와 동일 |
| h | script (2026-12-16, PsychoScript 0.10) | 통과 | `script_timeout_ms=150` 무한 루프 → failed `TimeoutExceeded`(`Execution timed out after 150ms.`), 이어 정상 3프레임 done(데몬 생존); 런타임 오류 `psychoscript failed at 2:7 (ExecutionFailure): Error: tear runtime boom`, 파싱 오류 `psychoscript failed at 1:7 (ParseError)`; `typescript:true` 타입 주석 장면 done 2프레임; 세션 파일·`load_session` 후 모두 `typescript=true`·`script_timeout_ms=5000` 보존, 재제출 done 2프레임; `script_timeout_ms=0` → `bad_params` |

## 실행

```sh
bash stage3/tear/run.sh          # tear 기본(RUNS=1), 8계약 전량 (6파일, 동시성 계약 포함 ≈3s)
bash stage3/tear/run.sh --node    # node 드라이버 폴백 (실측: TEAR CONTRACT OK (8))
```

## 미검증 / 한계

- tear 래퍼는 처음 1파일(`contract/determinism.tear.ts`, b+c+f 결합)만 작성·통과했음: `PASS … 2/2 passed, 0 failed (10 steps)`.
  a/d/e 계약 래퍼 — **해소(2026-12-13)**: `ordering·params·cancel.tear.ts` 승격, run.sh 기본 경로가 tear 6/6(node는 `--node` 폴백 보존). runs≥2 **해소(2026-12-13)**: `RUNS=n bash stage3/tear/run.sh` 경로 추가(기본 1 유지, 회귀 비용 불변) — `RUNS=2` 6배치 연속 4/4파일·6계약 PASS(tear ≈1.98–2.04s, 스텝 cancel 2/determinism 10/ordering 2/params 2), `RUNS=3` 스텝 15/3/3/3, 2회 중 1회 PASS·1회 FAIL(아래 E단위 플래키 참조).
- `lib/daemon.mjs` 기본 바이너리 경로는 모듈 상대(`../../target/release/hwarod`). tear 호스트는 cwd가 달라
  상대경로(`process.cwd()`)로 풀면 ENOENT였다 — 모듈 기준으로 고친 뒤 env 없이 통과.
- mp4 바이트 결정론 — **해소(2026-12-13)**: glTF 2패스 md5 2d87139aee8f0bfbba1a4b878e2eb9e7 일치(smoke_gltf.sh에 검사 상존).
- `@anomaly/tear` 0.3.0은 이 머신에 이미 설치된 사본(/tmp/tear-smoke/node_modules)을 `stage3/tear/node_modules`로
  복사해 씀(네트워크 설치 미실행). 버전 0.3.0 확인.


- 2026-12-13 C단위: 잔여 미검증 = tear `--runs 1 --fixed`만 실행(runs≥2 반복 스케줄 미확인) + 2데몬 동시성(기존). → runs≥2 부분은 아래 2026-12-13 E단위로 측정됨(2데몬 동시성은 그대로 미검증).

- 2026-12-13 E단위: 반복 실행 플래키 1건 보고 — `RUNS=3` 2회 중 1회 FAIL(`hwarod-cancel` 1/2, 1 failed), `tear test contract/cancel.tear.ts --fixed --runs 10 --keep-going` = 8/10 passed, 2 failed, identity `error:act`: `ENOENT … /artifacts/j1/frame_0001.png`. 원인은 계약 위반이 아니라 래퍼측 TOCTOU(`lib/daemon.mjs` `frameMd5s`: readdirSync → md5File/statSync 사이에 cancel이 부분 프레임 삭제)에 데몬 상태 공개 순서가 겹침(`main.rs:402` status=canceled 설정 → `:412` remove_dir_all — `cancel.tear.ts:62-65`가 terminal 즉시 스캔). 데몬 수정은 이 단위 범위 밖(미수정, 아래 해소 참조). replay 토큰(`tpbt1_VFBCVAED1vbgYTnIFL8BAAABAAAAAFuh-CM`)은 PASS — 타이밍 의존, 재현 토큰으로 재현 불가. `RUNS=2`는 6/6 배치 PASS, 기본 runs=1 회귀 PASS(1032ms).
- 2026-12-13 F단위(플래키 해소): **데몬 순서 조정** — `finish_canceled`가 이제 `remove_dir_all`을 canceled 공개 **앞**에서 수행(불변식 "terminal 관측 ⇒ 정리 완료"), `frameMd5s`는 ENOENT 관용 belt(프레임 1회 읽기로 md5+bytes 동시 산출). 재측정: `--runs 10` = **10/10 passed, 0 failed**, `RUNS=3` 2회 연속 4/4파일·6계약 PASS(2918ms·2905ms, `partial_frames_left` 0), 기본 경로·smoke 3종 OK.

- 2026-12-14 G단위(2데몬 동시성, S4-C): `main.rs` 기동 경로 수정 — ① 소켓 파일이 있으면 `UnixStream::connect` 프로브: 성공(살아있는 데몬)이면 `SOCKET IN USE … — refusing to start` + exit 2로 **unlink 안 함**, 실패면 기존처럼 `stale socket removed`; ② `root/run/hwaro.lock`에 pid를 쓰고 기존 pid 생존을 `kill -0`으로 확인, 살아있으면 `ROOT IN USE …` + exit 2, 죽었으면 회수. 락은 `daemon`만 잡고(`mcp`는 안 잡음 — 자동 스폰 경로 보존) 정상 shutdown에서 제거. 실측: `bash tear/run.sh` → `TEAR CONTRACT OK (7)`(5파일 7계약), `node run.mjs concurrency` ok, `bash regress.sh` `BASELINE OK (4)`, 기존 스모크 5종 회귀 통과. 잔여 한계: 락은 pid 파일 기반이라 같은 root를 **다른 사용자**가 쓰면 `kill -0` 판정이 권한에 걸릴 수 있다(미검증), 그리고 소켓 프로브와 bind 사이의 TOCTOU는 남는다(두 번째 데몬이 그 창에 들어오면 bind가 실패하는 것으로 끝나 첫 데몬 소켓은 여전히 살아있음).

- 2026-12-16 H단위(script 계약): `lib/contracts.mjs`에 `script()` 추가, `contract/script.tear.ts` 래퍼(공유 함수 호출), `run.mjs` CONTRACTS 자동 포함, `run.sh` 주석·정리 목록 갱신(6파일 8계약). 실측: `bash tear/run.sh --node` → `TEAR CONTRACT OK (8)`(script ok, timeout failed/TimeoutExceeded, runtime 2:7 ExecutionFailure, parse 1:7 ParseError, typescript done 2프레임, snapshot/load 필드 보존·재제출 done, bad_params). tear CLI 경로도 @anomaly/tear 0.3.0 npm 설치(ignored `node_modules`) 후 `bash tear/run.sh` 실측: `PASS test: 6 tests, 6 passed, 0 not (3616ms)`, `TEAR CONTRACT OK (8)` — `hwarod-script` PASS 1/1. 2026-12-16 메인 재실행에서도 node·tear CLI 양 경로 통과.

- 2026-12-13 D단위: postFX 도입 후 기존 씬 바이트 불변은 사전 baseline 부재로 절대비교 불가 — use_fx=false 원본 단일패스 경로 보존(구조) + 회귀 4종 통과로 근거. README 문구는 완화 처리.
