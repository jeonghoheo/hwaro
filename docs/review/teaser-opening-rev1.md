# 1차 검수 — 티저(오프닝) 기획·캐릭터 프리뷰 개정 (2026-12-15)

- 대상(delta): `docs/design/teaser-plan.md`, `stage3/scenes/teaser_characters_scene.js`, `stage3/smoke_teaser_characters.sh`
- 산출물: `stage3/artifacts/teaser_chars/frame_0000..0004.png` (1280×720, 5장), `result.json`, 스모크 로그
- 검수자: reviewer (`opencode-go/hy4-flash`), 읽기 전용
- **판정: 검증됨** (지적 1건 low → 메인 수정 완료)

## 메인 실행 근거 (2026-12-15)

```text
$ cd /Users/heojeongho/.local/share/opencode/worktree/e49238/teaser/stage3 && bash smoke_teaser_characters.sh
...
  ok    teaser char png/dimension/determinism/log checks

-- measurements
   frames=5 res=1280x720 out=artifacts/teaser_chars
   md5 t0=7933ecaf3dc997e83824d973c3707690
   md5 t1=bbeb99d5c942acbe276686b3fcbb5bac
   md5 t2=bbb9859c3081733295d87a5f6dab2fba
   md5 t3=ed78d9bd0b2d8e1227b0c3816df9f55b
   md5 t4=04711bbf1281c0935ccbea458e59015b
TEASER CHARACTERS OK
```

- 결과: exit 0, 5 PNG 1280×720, 2회 렌더 5/5 md5 일치, 5장 서로 다른 md5.
- `result.json`: `status=done`, `frames=5`, `render_ms=527`, `encode_ms=208`, `mp4_bytes=173601`, `fps=24/1` (렌더/인코드 시간은 실행마다 변동).
- `git status --short`: 지정 3파일만 untracked(범위 밖 수정 0), `git diff --check` clean.
- 메인이 프리뷰 5장을 직접 열람: t0/t4 키 차이(정호가 큼)와 무안경, t1/t2 클로즈업 정상, t3에만 정호 안경 + 빛나는 마트료시카 + 청록/보라 톤 확인.

## reviewer 결과

- 판정 줄: `검증됨 — stage3/run/teaser_opening_worker_smoke.log 마지막 'TEASER CHARACTERS OK'(exit 0, 5 PNG 1280×720, 2회 렌더 5/5 md5 일치), artifacts/teaser_chars/result.json frames=5·fps 24/1, PNG 5장 시각 판독이 설명과 일치. 단 §9 렌더시간 수치 1건 불일치(저심각도).`
- 문서↔산출 대조: md5 5종·프레임 5·1280×720·fps·mp4_bytes·draws 270/290·픽셀 샘플 수치 일치. 예외는 §9의 render_ms/encode_ms 1건.
- 씬 요구사항: SHOTS 5개 순서/이름 일치, 레나 스케일 157/172, `manGlasses` 분리(t3에서만), LCG 결정론, `hw.kit.*` 전용(원시 op 0, 랜덤/시계 호출 0).
- 스모크: 5프레임·5샷 이름·CHAR/FRAME 로그·2회 렌더 md5 5/5·유니크 md5·치수·비배경/명도 검사 수행. 자기 네임스페이스만 사용, 기존 스모크/엔진 미수정.
- IP/사진: 그래비티 폴즈 고유 명칭·상징·테마 없음. 원본 사진은 ignored 경로에만 있고 추적 파일 아님.
- 이미지 시각: 5장 직접 열람 결과 문서 설명과 일치.

### 지적 (1건, low) 및 처리

| # | 심각도 | 위치 | 문제 | 처리 |
|---|---|---|---|---|
| 1 | low | `docs/design/teaser-plan.md` §9 | 문서의 `render_ms=518`, `encode_ms=236`이 메인 재실행 후 `result.json` 값(`527`/`208`)과 불일치(run-dependent 값) | 메인이 §9를 현재 `result.json` 값(`render_ms=527`, `encode_ms=208`)으로 갱신하고 실행마다 변동함을 명시. md5·프레임 수·mp4_bytes·fps는 불변 |

## 남은 항목 / 미검증

- 1920×1080·20~24초·H.264+AAC 최종 규격, 오디오/타이틀 합성, 툰/클레이 셰이딩·외곽선·AA, 리그/표정 애니메이션은 미구현·미검증(문서 §10에 명시).
- Stage 10~12 미착수.
- 사용자 확정 필요: 최종 타이틀(후보 A «Зимние тайны / Winter Secrets / 겨울의 비밀», B «Полуночный фонарь / Midnight Lantern / 자정의 등불», C «Снежный ключ / Snowbound Key / 눈 속의 열쇠»), 세부 비밀 플롯, 클레이 룩 강도, 음악 구체안.
- 커밋/푸시 없음(사용자 담당).
