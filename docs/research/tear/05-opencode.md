# OpenCode에 붙이는 방법 — 설치본과 소스가 다르다

## 1. 스킬 로드 (권장) — 설정 한 줄

`opencode.json`(프로젝트 또는 전역)에 카탈로그 URL을 넣으면 에이전트가 tear 사용법을 스스로 읽는다.

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["https://raw.githubusercontent.com/anomalyco/tear/dev/skills/"]
}
```

- 카탈로그 형식 확인: `skills/index.json` → `{"skills":[{"name":"tear","version":"17","files":["SKILL.md"]}]}`. OpenCode는 `<base>/<name>/<files>` 규약으로 읽고, 엔트리는 `SKILL.md` 또는 `<name>.md`여야 한다 — tear 구조가 정확히 일치한다.
- **현재 `~/.config/opencode/opencode.jsonc`에는 `skills` 항목이 없다.** 추가는 사용자 승인 후.
- 카탈로그는 `version` 필드로 갱신을 관리한다(현재 17). 저장소 쪽이 올리면 로컬은 그대로 둬도 된다.

**실무 판단**: 이건 "tear를 쓸 때만 켜는" 옵션이 아니라 **상시 로드**된다. 스킬 본문 220줄이 매 세션 컨텍스트에 들어간다. cairn 작업을 실제로 시작할 때 켜고, 아니면 끄는 편이 낫다. → **프로젝트 `cairn/.opencode/` 쪽에 두는 것을 권한다.**

## 2. 스킬 본문이 시키는 것 (220줄, 5단계 강제)

1. 프로젝트·타깃·레이어 선택
2. 프로젝트 패키지매니저로 설치
3. 기존 테스트 **옆에** 작성(필요 시 concurrency)
4. **통과 확인 → 버그 심어 실패 확인 → 토큰 리플레이 → 되돌림**
5. 테스트 명령에 연결하고, **실행한 것만** 보고

4단계가 핵심이다. `AGENTS.md:15`에도 같은 규칙이 있다: **"Every check must be seen to fail."** 통과만 확인한 테스트는 검증으로 치지 않는다. 이건 우리 `AGENTS.md`의 "실행한 명령과 실제 수치 / 미검증 표기" 규칙과 같은 사고다.

Pass 1 뒤에 **중단·보고 게이트**가 있다. 에이전트가 혼자 6시간 돌지 않게 설계돼 있다.

## 3. `tear skill` 명령 — 함정

| | 저장소 0.3.1 | npm 설치본 0.3.0 |
|---|---|---|
| `tear skill` | 있음 (`crates/tear-cli/src/main.rs:91`) | **없음** — `error: unknown command "skill"` exit 3 (실측) |
| 서브커맨드 | 9개 | 8개 |

즉 README의 `npx -y @anomaly/tear skill > .../SKILL.md`는 **지금 npm 설치본으로는 실패한다.** 스킬을 파일로 떨구려면 저장소에서 직접 받아야 한다.

```
curl -o .opencode/skills/tear/SKILL.md \
  https://raw.githubusercontent.com/anomalyco/tear/dev/skills/tear/SKILL.md
```

## 4. CLI 표면 (실측)

- 서브커맨드: `test` `export` `pin` `view` `det` `pbt` `doctor` `init` (+ 소스만 `skill`)
- 전역: `--json`, `--out <FILE>`
- 종료코드: **0** pass / **1** fail·반례 / **2** bounded·불확정 / **3** 사용법·인프라 오류
- `doctor`가 있다 — 환경 진단용. 도입 첫날 여기부터 돌리는 게 맞다.

종료코드가 4분법이라 CI·에이전트 판정에 그대로 쓸 수 있다. "2 = 불확정"을 따로 둔 건 성숙한 설계다(많은 도구가 이걸 0이나 1로 뭉갠다).

## 5. `install.sh`는 사실상 `cargo install`

`install.sh`가 아키텍처 4종을 감지하고 SHA-256 검증 다운로드를 시도하지만, **다운로드 표가 `-`로 비어 있어** 실제로는 체크아웃 경로의 `cargo install`로 떨어진다(`install.sh:63-105`). sudo는 쓰지 않고 PATH 경고만 낸다.

→ 결론: **npm 경로를 쓴다.** Apple Silicon 바이너리가 정식 배포되므로 cargo 빌드(수 분)를 기다릴 이유가 없다.

## 6. 에이전트 운용에 주는 시사점

tear가 우리 워크플로우에 주는 것은 테스트가 아니라 **"에이전트가 자기 작업을 반증하게 만드는 절차"**다.

- 지금 우리 서브에이전트 보고는 "검증됨"이라는 자기 선언에 의존한다.
- tear 스킬은 "버그를 심어 실패를 관측하지 못하면 통과라고 하지 마라"를 강제한다.
- 우리 `orchestrate` 스킬의 "미검증 표기" 규칙과 **같은 방향**이되, tear는 그걸 **실행 가능한 형태**로 만든다.

이게 도구 자체보다 오래 남을지도 모르는 부분이다. 다만 그건 스킬 문서를 읽고 흉내내는 것으로도 되고, 반드시 설치가 필요한 건 아니다.
