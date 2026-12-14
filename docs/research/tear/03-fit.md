# 우리 프로젝트 3개에 붙일 수 있는 곳

세 프로젝트가 **정확히 tear가 지원하는 3개 언어**와 겹친다(TS/Bun · Rust · Swift). 그런데 붙여본 결과 **셋 다 지금은 아니다.** 이유가 각각 다르고, 그 이유가 tear의 경계를 정확히 보여준다.

---

## cairn (TypeScript/Bun) — 부적합. 처음엔 1순위로 판단했으나 철회

**처음 판단**: `appendEntry`가 `readEntries` → `nextId(max+1)` → `appendFileSync` 순서라 check-then-act이고, `nextId`가 중복 id를 낼 수 있다. `tools.ts:47-49`에 `await context.progress?.()` 다음에 읽고 쓰니 그 사이에 다른 세션이 끼면 유령 append가 난다. → tear로 잡자.

**검수에서 반증됨**: `store.ts:33-49`의 `appendEntry`는 **전부 동기**다(`readFileSync`·`appendFileSync`, 내부 await 0건). `tools.ts`의 await는 `readEntries`(:48)보다 **앞**에 있어 그 뒤 구간이 비동기로 쪼개지지 않는다.

**왜 치명적인가**: tear의 MBT는 실행 중인 태스크가 **await에서 양보할 때** 그 지점을 골라 순서를 바꾼다(`StepScheduler::pick`). 동기 구간은 양보 지점이 없어 스케줄러가 끼어들 수 없다. 즉 **cairn의 그 경합은 tear가 재현할 수 있는 종류가 아니다.**

**남는 경합의 정체**: 이건 **다중 프로세스** 문제다(같은 프로젝트 디렉터리에 OpenCode 세션 2개가 동시에 쓸 때). tear의 in-process 호스트는 프로세스 간 경합을 재현하지 못한다. 필요한 건 원자적 쓰기(tmp 파일 + `rename`)나 파일 잠금이지, 결정적 스케줄러가 아니다.

**해야 할 일**: tear 도입이 아니라 `store.ts`의 쓰기를 원자적으로 바꾸는 것. 30분짜리 수정이다.

---

## meari (Rust) — 경합 표면 자체가 없다

- 크레이트 2개(`meari`, `meari-core`), 단일 바이너리, **비동기·채널 0건**(`grep -rn "Arc<Mutex\|tokio::spawn\|mpsc"` → 0건).
- 상태는 `Save`/`Session` + `card.json`(`crates/meari-core/src/session.rs:28,54,78,88`), 유일한 맵은 결정성용 `HashMap`(`generate.rs:31,33`).
- 테스트 22개가 결정성·왕복·감쇠·SVG 스냅샷·재개를 이미 덮는다.

`tear-host`는 `cargo test` 밖의 **별도 바이너리**를 `TEAR_CHANNEL_FDS`로 띄우는 구조라, 비동기·채널이 없는 단일 바이너리에 붙이면 얻는 것 없이 배포 형태만 늘어난다. **부적합.**

붙일 수 있는 건 `#[tear_pbt::test]`(PBT)뿐인데, 그건 `proptest`로도 되고 meari에 지금 없는 건 "동시성 버그"가 아니라 "Rune UI·손상된 저장 파일" 커버리지다. tear가 답이 아니다.

---

## fermat (Swift) — 권한 장벽 + Apple 미검증

- `TearHost`는 호스트를 자식 프로세스로 띄우고 fd 3/4 파이프로 통신한다. fermat은 화면 기록·접근성 권한(`Permission.swift:17,24,37`)이 필요해 **권한 없이는 캡처·삽입 경로가 아예 안 돈다**.
- 서명된 앱 + 하드닝 런타임 + SIP에서는 `DYLD_INSERT_LIBRARIES` 주입이 막힌다(문서에 명시적 배제 문구는 없음 = **미문서화 리스크**).
- 권한 없는 순수 로직은 있다: `Consensus.merge`, `LineAssembler.assemble`, `ActivationGate.decide`. 여기에 `TearPBT`를 붙이는 건 가능해 보인다.

**버전 마찰 (실측 정정)**:
- fermat: `swift-tools-version:6.0`, `swiftLanguageModes: [.v5]`, `platforms: [.macOS("26.0")]`
- `TearPBT`: `swift-tools-version:6.0`(동일), macOS 15 / iOS 18 + Linux 파생
- **정정**: "Swift 6.2 필요"는 **Linux 한정**이다(artifactbundle, `pbt/swift/README.md:13`). Apple 플랫폼은 XCFramework를 쓰므로 tools 6.0과 충돌하지 않는다. 언어 모드 v5도 그대로 둘 수 있다.
- **진짜 걸림돌**: 그 XCFramework 조각이 **"Linux에서 빌드되었고 Apple 하드웨어에서 아직 테스트되지 않았다"**(같은 줄). macOS에서 실제 링크·실행되는지 확증 불가 → **미검증**.

**판정**: 보류. fermat의 W1 결과는 "크롭·2패스 합의 실패"였고 지금 필요한 건 새 테스트 도구가 아니라 **측정**이다. 굳이 확인한다면 fermat와 무관한 임시 패키지에서 30분 스파이크로 링크만 확인.

---

## 정리

| 프로젝트 | tear가 맞나 | 막는 것 | 대신 할 일 |
|---|---|---|---|
| cairn | **아니오** | 동기 fs → 스케줄러 개입 지점 0 | 원자적 쓰기(rename) 또는 파일 잠금 |
| meari | 아니오 | 비동기·채널 0, tear-host는 별도 바이너리 | 커버리지 보강(손상 파일·Rune) |
| fermat | 보류 | 권한 + Apple XCFramework 미검증 | 실측 먼저 |

**공통 교훈**: tear는 "이미 비동기·동시성이 있는 앱"에만 값을 낸다. 우리 셋은 아직 그 지점이 아니거나, 그 지점이 **프로세스 밖**에 있다.
