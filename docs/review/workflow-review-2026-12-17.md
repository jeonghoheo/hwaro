# 작업 방식 재점검 (2026-12-17)

- 기준일: 2026-12-17
- 대상: 전역 규칙(AGREEMENT·AGENTS·orchestrate·delegation), 기억(NOW·DECISIONS·friction·files/memory), 검증·리뷰 계약, hwaro 워크트리·게이트, 에이전트 모델
- 방법: Code Mode `explore` 서브에이전트 1회(읽기 전용, 사실 48건 모두 출처 첨부) + 메인 대조. 설치·설정 변경·삭제 없음.
- 함께 보는 문서: [M1 도구 조합 조사](../research/m1-toolchain-fit-2026-12-17.md) — 이 문서는 "일하는 방식", 저 문서는 "무슨 도구를 어디에 쓰는가"를 다룬다.
- 표기: 확인 = 파일·실행 기록으로 대조, 추론 = 확인 사실의 조합, 미확인 = 근거 없음.
- `NOW.md` 인용 줄 번호는 이 감사 뒤 세션 항목을 추가하기 전 기준이다.

## 결론

작업 방식의 뼈대(협약 22줄, Code Mode 위임, 결정론 스모크·baseline, 옵트인 원칙, 리뷰 2패스)는 실제로 회귀를 막았다. 그러나 지금 가장 큰 비용은 **기술 검증과 심미 판정이 같은 관문에 섞인 채 반복되는 것**이고, 그다음이 **reviewer·오케스트레이션 계약의 모순**, **최소 하네스 시험 지표 공백**, **NOW·워크트리 비대**다. 새 도구(ComfyUI·Humanoit·MengTo Skills·three.js/TypeGPU Kit)는 도구를 늘리기 전에 "시각물은 스크린샷·레퍼런스 대조로 먼저 자르고, 코드·엔진 변경만 md5·스모크로 닫는다"는 통과 기준을 먼저 정해야 비용을 줄인다.

| 구분 | 유지 | 고칠 것 | 새로 붙일 것(제안) |
|---|---|---|---|
| 작업 관문 | 엔진·코드 변경은 결정론 스모크·baseline·reviewer | 작업 종류별 통과 기준 분리(엔진/시각/조사) | 같은 시각 결과 2회 연속 반려 시 방향 전환을 사용자에게 1회 묻기 |
| 위임 | Code Mode 스키마 반환 + 메인 기록 | reviewer 계약 모순, 타임아웃 폴백, 봉투 예외 | 심미 작업 봉투에 "첫 컷 PNG 경로 + 달라진 점 3줄 + 승인 전 완료 금지" 고정 |
| 기억 | AGREEMENT 22줄, NOW 상단 상태 | NOW 50KB 초과·hwaro AGENTS 낡음·friction 0건 | 결정·조사 포인터를 프로젝트 docs로 이동 |
| 도구 수용 | 로컬·무료·라이선스 기록 | 외부 스킬 규정 적용 사례 0개 | 1쪽 수용표(출처·커밋·라이선스·무료/네트워크·M1·glb.rs·원본 무수정+적응표) |

## 1. 잘 작동한 것 (유지)

| 항목 | 실제 근거 | 왜 유지하나 |
|---|---|---|
| 결정론 md5 스모크 + baseline | `README.md:75` `BASELINE OK (4)`; 클레이 2차 리뷰 `GLB 빌드 2회 md5 동일`·`PNG 2회 렌더 md5 동일`·`BASELINE OK (4)`; agent-loop `smoke_mcp mp4 md5 불변` | 시각 작업이 아니라 엔진·자산 계약 회귀를 실제로 잡았다. |
| 옵트인 기본 OFF, 기능 전 baseline | `memory/projects/hwaro/notes.md:64` "기능 전에 baseline"; Stage 11 "기존 경로 비트 동일" | 엔진 확장이 기존 4씬 바이트를 건드리지 않게 막았다. |
| tear 계약 8종 | `docs/review/agent-loop-2026-12-16.md:39` `TEAR CONTRACT OK (8)` node·CLI 6/6; 메모리 `tear가 잡아낸 하네스 레이스` | 데몬 회귀·래퍼 레이스(TOCTOU)를 실제로 검출했다. |
| 리뷰 2패스 + 국소 수정 | B1 1차 low 4건 → 2차 4/4 해소·신규 0; agent-loop 1차 low 3건 → 2차 검증됨·신규 0 | 지적이 고립된 low 결함이면 2패스로 닫힌다. |
| hwagent python-free 가속 | `docs/design/agent-pipeline-plan.md:87` 스모크 19.86/19.28/19.12 s → 3.52/5.08/3.42 s, 외부 python3 5→0 | 에이전트 왕복 시간을 실제로 줄였다. |
| Code Mode 스키마 반환 + 메인 기록 | researcher 파일 쓰기 실패 후 `NOW.md:83` 회수 절차; 이번 세션도 동일 | 자식의 파일 쓰기 실패를 결과 손실로 번지지 않게 한다. |

## 2. 반복 마찰과 비용

| # | 마찰 | 근거(파일:줄) | 관찰한 비용 | 개선 |
|---|---|---|---|---|
| M1 | **심미 판정 반복이 기술 게이트와 분리되지 않음** | `NOW.md:12` 키아트 v5 지적 뒤 v6~v10 재작성; `NOW.md:36` 헤드 클레이 v1→애니 셀 v2~v6; `DECISIONS.md:1-11` 하루 사이 헤드·클레이 방향 전환 | md5·계약·스모크가 모두 통과해도 "귀엽고 아름답다"는 판정은 못 한다. 사용자 판정이 마지막에 오면 반복 비용이 전부 낭비된다. | [추론] 작업 종류별 관문 분리. 시각물은 첫 컷 스크린샷 + 레퍼런스 대조 + 단계별 승인으로 먼저 자른다. 같은 결과 2회 연속 반려면 방향 전환을 1회 묻는다. |
| M2 | **이미지 생성 경로 차단을 늦게 우회** | `NOW.md:18` `generate_image` 후보 3건 모두 국가 미지원, 산출물 0 → 손코딩 SVG v1~v10; `preferences.md:53` "무료·로컬·코드만" | 지출·계정 없이 쓸 로컬 경로가 없어 시각 탐색이 느린 손작업으로 대체됐다. 정작 `~/ComfyUI`(0.48.0, SDXL 6.94GB)는 2026-12-13에 설치 완결이 확인됐지만 한 번도 띄우지 않았다(아래 §4, `toska/notes.md` ComfyUI 절). | [추론] ComfyUI를 컨셉·참조 이미지 탐색 전용으로 먼저 스모크한다. 첫 생성 실측 전에는 속도·품질을 약속하지 않는다. |
| M3 | **researcher 쓰기 실패 + reviewer 정적 검수 한계** | `NOW.md:83`; `orchestrate/SKILL.md §2.1` "2회 연속 턴을 끝내 산출물 0B"·`ai-mode-research/SKILL.md:88` "3연속 중단"; `teaser-clay-round1-2026-12-16.md:19` 스모크 `$BASH_SOURCE` 버그를 정적 검수가 놓침; `stage11-2026-12-15.md:5` reviewer 2차 타임아웃 → llm() 대체 | 파일 쓰기는 이미 스키마 반환으로 우회했지만, 리뷰가 실행 버그를 못 잡는 구조는 그대로다. 타임아웃 대체 절차도 스킬에 없다. | [추론] researcher 쓰기 실패는 공식 절차(스키마 반환→메인 기록)로 인정. reviewer는 "정적 대조"로 역할을 명시하고 실행 검증은 메인·worker가 맡는다. 타임아웃은 llm() 1회 재확인을 §8 표에 넣는다. |
| M4 | **reviewer·게이트 계약 모순** | `reviewer.md:53` "shell 4개만" vs `reviewer.md:13-51` shell 허용 13개(권한 항목 15개 중 deny 2개); `planner.md:85`·`researcher.md:78` "reviewer가 게이트 대신 실행" vs `reviewer.md:69` "메인·worker가 실행"; `orchestrate/SKILL.md:115` 봉투 "검증 명령 1개" vs reviewer 무실행 | 에이전트가 읽는 지시가 서로 반대라 reviewer가 통과라고 주장해도 근거 형식이 흔들린다. `SKILL.md:156` "검증됨=자식이 검증 명령 실행"도 정적 검수 현실과 안 맞는다. | [추론] planner·researcher의 게이트 절 삭제, reviewer는 정적 검수 전용으로 고정, 봉투에 reviewer 예외(검수 대상 경로·근거 형식) 추가. |
| M5 | **기억·컨텍스트·워크트리 비대** | `NOW.md` 119줄/54,897B(500자 초과 23줄(500B 초과 46줄)), read 상한 50KB 초과; `opencode-environment.md:21` 68KB NOW를 되돌려 18KB 날린 사고; `DECISIONS.md` 815줄/170,378B; 워크트리 12개(오픈 워크트리 9 + Desktop 3) | NOW는 세션 시작마다 읽는 상태판인데 상한을 넘었다. 워크트리 대부분은 이미 머지된 브랜치다. | [추론] NOW는 1~3줄+포인터로만 쓰고 오래된 항목은 archive로 보낸다. 워크트리는 "main 머지+7일 경과+미커밋 0"이면 삭제 후보로 보고한다(삭제는 승인). |
| M6 | **최소 하네스 시험 지표 공백** | `notes/friction.md:11-19` 최신 2026-11-30, 집계 "아직 없음"; 2026-12-13~2027-01-12 시험; 3파일 압축은 `AGREEMENT.md` 1,863→1,712B·delegation 799→798B, `NOW.md:32` 토큰 절감 미실측 | 시험 종료(2027-01-12)에 "증거 포함 첫 통과 ≥8/10·마찰 ≤2·금지 위반 0"을 판정할 데이터가 없다. | [추론] 최근 마찰 5건을 우회 비용과 함께 friction.md에 기록하고 12-24 중간 집계를 남긴다(기록 규칙 확인 후). |
| M7 | **오케스트레이션 스킬의 잔존·중복** | `orchestrate/SKILL.md:16` 오케스트레이터(general) 흡수 역할 vs `:126` 3계층 실패 3/3·`orchestration-facts.md:18` 6/6; `:90-103` code/llm 표 순서가 사후 예외; 220줄로 자체 스킬 최대, `delegation.md`·`AGENTS.md §3`와 중복; `:220` "3회 사용 후 검토" 발동 조건 도래 | 규칙이 길수록 에이전트가 일부만 읽거나 서로 다른 절을 인용한다. `general`을 오케스트레이터로 쓰지 않는다는 규칙과 역할 설명이 반대다. | [추론] 시험 종료 후 축소 심사 전이라도, 모순 4곳(general 역할 삭제, code/llm 순서, reviewer 봉투 예외, 타임아웃 폴백)은 먼저 고친다. |

## 3. orchestrate 스킬 자체 점검

| 항목 | 판정 | 근거 |
|---|---|---|
| Code Mode `agent()` 기본값 | 유지 | 최근 리뷰·조사 호출 모두 Code Mode; 스키마 검증으로 산출물 누락을 잡음. |
| 봉투 5칸(목표·합격 기준·수정 범위·검증 명령·보고 형식) | 유지(단, reviewer 예외) | 요구 해석을 서식으로 옮기는 데 유효. 단 reviewer에게 "검증 명령 1개"는 실행 불가. |
| 배분표 + 호출 순서 | 고칠 것 | "호출→반환 ID→표"는 `subagent` 전용 설명이라 `code`·`llm` 행이 예외문에 의존한다. `code`·`llm` 행은 반환 스키마 통과·산출 파일로 확인한다고 표에 먼저 못 박는다. |
| 오케스트레이터(general) 역할 | 삭제 후보 | `:16` 정의와 `:126` 실측(반환·작업 유실)이 모순이며, 결과가 필요한 위임은 메인이 직접 한다. |
| 타임아웃 실패 처리 | 보완 | `:203-212` §8 표에 타임아웃 행 없음. `stage11-2026-12-15.md:5` llm() 1회 재확인 사례를 표준으로 넣는다. |
| 3회 사용 후 검토 | 발동 | 발동 조건이 이미 충족됐을 가능성이 높다(12-15 취업 패키지·공고 스캔, 12-16 agent-loop, 이번 세션). 실제 호출 횟수는 미확인. |

## 4. 새 도구 수용표와 연결

Humanoit·MengTo Skills는 로컬 정본·메모리에 기록이 0건이었고, 외부 스킬 규정(원본 무수정+적응표+NOTICE·LICENSE)은 아직 적용 사례가 0개다. 새 도구는 먼저 이 1쪽 표를 통과시킨다(제안이며 이번에 파일을 만들지 않았다).

| 점검 | 통과 조건 | ComfyUI | Humanoit | MengTo Skills | three.js / TypeGPU·Kit |
|---|---|---|---|---|---|
| 출처·버전·커밋 | URL·태그·커밋 해시 기록 | 로컬 `~/ComfyUI` 0.48.0, 최신 v0.49.0(2026-12-15) | 2026-12-15 생성, 최신 커밋 `8930d80a`(2026-12-16) | MIT, 2026-12-16 push | npm·GitHub 태그 |
| 라이선스 | 코드/모델/자산 분리 기록 | 본체 GPL-3.0, Desktop·comfy-mcp AGPL/상용 듀얼, 모델별 상이 | 코드 MIT, 캐릭터 데이터 Epic EULA, SAFE-Hair 비상업 등 | MIT(저장소) + demo 자산은 개별 고지 | MIT·MIT |
| 로컬·무료 | 외부 API·계정·지출 없이 동작 | 로컬 MPS 경로 확인. Cloud·파트너 API는 쓰지 않음 | Companion·로컬. Nano Banana·Tripo 온라인 기능은 쓰지 않음 | 스킬 문서·데모만 로컬 | 로컬 브라우저 |
| 네트워크·다운로드 | 사전 승인·용량 기록 | 기존 설치 활용, 추가 다운로드 최소 | 최초 약 464MB+도구, 포트레이트 헤어 1.2GB, Chrome/Edge 별도 | 선택 스킬만 복사 | npm |
| M1 16GB·디스크 | 한 번에 무거운 작업 1개; 실측 전 약속 금지 | SDXL 6.94GB 적재 가능 추정, 실측 전 | RAM 요구 미문서, M1 실측 없음 | 문서·스크립트 작업이라 가벼움 | 브라우저 GPU 공유 |
| hwaro glb.rs 제약 | extensions 금지·단일 BIN·JOINTS_0 4영향·조인트 128·sparse 거부·128MiB | 해당 없음(이미지 도구) | 조인트 342/1,185, sparse, 다중 JOINTS_n, anisotropy → 직접 로드 불가 | 해당 없음 | three.js 뷰어는 별도 로더, hwaro 파이프라인 밖 |
| 원본 무수정·적응표 | 원본 해시·NOTICE·LICENSE·ADAPT 기록 | 해당 없음(설치본) | 해당 없음 | 복사 원본 무수정 + ADAPT 필수 | 패키지 버전 고정 |

- **지금 바로 쓸 수 있는 것**: 이미 설치된 ComfyUI(서버 기동·첫 SDXL 생성만 남음), Blender 5.3.0 헤드리스, hwaro.
- **스파이크 후 결정**: three.js 웹 프리뷰, TypeGPU Kit 웹 프로토타입, MengTo Skills 3~5개 도입.
- **보류**: Humanoit 파이프라인 편입(2일차 저장소·라이선스·GLB 제약·Chrome/Edge 미설치). 실험하려면 라이선스 확인과 샘플 GLB 대조를 먼저 통과해야 한다.

## 5. 개선안 우선순위

| 우선순위 | 실행안 | 대상 파일 | 승인·위험 | 완료 확인 |
|---|---|---|---|---|
| P0 | 작업 종류별 통과 기준 분리: 엔진=스모크·md5·reviewer, 시각=스크린샷·레퍼런스 대조·사용자 판정, 조사=출처·미확인 | `hwaro/AGENTS.md`, `orchestrate/SKILL.md` 게이트 절 | 문서 수정(현재 미실행) | 시각 작업 리뷰에 "사용자 시각 승인 대기"가 필수 칸이 됨 |
| P0 | reviewer 권한·게이트 주체·판정 어휘 모순 정리, 타임아웃은 llm() 1회 재확인 | `agents/planner.md`, `agents/researcher.md`, `agents/reviewer.md`, `orchestrate/SKILL.md §4.3·§8` | 설정 파일이라 사람 승인 필요 | 네 문서의 게이트 주체·판정 조건이 같은 말을 씀 |
| P0 | friction.md 기록 재개 + 12-24 중간 집계 | `AI-personal-memory/notes/friction.md` | 기억 파일, 주 에이전트만 | 2026-12-13 이후 마찰 줄 1개 이상, 집계 갱신 |
| P0 | NOW 50KB 초과 해소·hwaro AGENTS 현행화 | `NOW.md`, `hwaro/AGENTS.md`(main 2a2ebf4 기준) | 기억·문서 수정 | `NOW.md` ≤50KB, hwaro 현황이 현재 브랜치와 일치 |
| P1 | worker edit deny에 AGREEMENT·NOW·PHILOSOPHY 추가 | `agents/worker.md` | 설정 파일, 사람 승인 | deny 목록에 3파일 존재 |
| P1 | 오케스트레이션 스킬 모순 4곳 수정과 축소 심사 | `orchestrate/SKILL.md` | 설정 파일, 사람 승인 | general 역할 삭제, code/llm 확인 칸, reviewer 봉투 예외, 타임아웃 행 |
| P1 | 시각 작업에 스크린샷 진행 보고·2회 반려 상한 적용 | 봉투 템플릿(`delegation.md`), `hwaro/AGENTS.md` | 규칙 수정, 사람 승인 | 매 패스 PNG 경로+달라진 점 3줄, 2회 반려 시 방향 질문 1회 |
| P1 | 1쪽 수용표 + MengTo 선택 스킬 3~5개(복사 원본 무수정+ADAPT+NOTICE+LICENSE) | `files/docs/` 또는 `~/.config/opencode/instructions/`, 스킬 폴더 | 설정·스킬 추가, 사람 승인 | 수용표 1장, NOTICE·LICENSE·ADAPT 존재 |
| P2 | 워크트리 정리 기준("main 머지+7일+미커밋 0"→삭제 후보) | `orchestrate/SKILL.md §5 G0` | 삭제는 별도 승인 | 후보 목록 보고, 자동 삭제 없음 |
| P2 | WORKFLOW.md 삭제 에이전트 참조 정리, DECISIONS 월별 archive, model-orchestration-research 상태 갱신 | `WORKFLOW.md:132`, `DECISIONS.md`, `notes/model-orchestration-research.md:7,97` | 기억 파일 | 삭제된 에이전트 이름 0건, 옛 상태 문구 정정 |

## 6. 미검증

- orchestrate 스킬의 정확한 실제 호출 횟수(3회 검토 발동 여부)는 NOW 항목 표기로만 추정했다.
- 최소 하네스 시험 지표(증거 포함 첫 통과 ≥8/10, 마찰 ≤2, 금지 위반 0)의 실제 측정값은 기록이 없어 계산하지 못했다.
- 12-16 3파일 압축의 토큰·비용 절감 효과는 미실측이다.
- reviewer 2차 타임아웃의 원인(모델 제공사·네트워크·스텝 예산)은 진단하지 않았다.
- 시각 작업 관문을 분리했을 때 반복 횟수가 줄어드는지는 이번에 적용 전이라 미확인이다.
- ComfyUI 첫 생성 시간·메모리 실측은 이번 조사에서 실행하지 않아 미확인이다.
