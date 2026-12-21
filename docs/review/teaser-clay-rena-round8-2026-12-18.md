# 검수 — 레나 클레이 흉상 8차 v6 시네마틱 씬 패스 (2026-12-18)

- 대상: `feat/clay-rena-v6` 델타(기준 main `66b1001`) — `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`(grep 패턴 2줄), 문서 `docs/design/teaser-clay-rena-round8.md`·본 문서. GLB·builder·엔진·baseline 무수정.
- 기간: 2026-12-18. 방법: 메인이 v6.1/v6.2 렌더를 직접 열어 판정·수치 지시 → worker 2패스 → 메인 스모크·Baseline 재실행(worker 로그 인용) → reviewer 정적 검수(읽기 전용·게이트 미실행).

## 1. 사용자 피드백 대응

| 사용자 요청 | 반영 | 근거 |
| --- | --- | --- |
| "레나 캐릭터도 이런식으로 다시 개선해봐" | 7차 v5 POC를 clay night v3.3 문법(밤 청록 배경·따뜻한 키·강한 림·ACES/블룸/비네트 그레이드·보케 오브·클로즈 3/4)으로 씬 패스. 지오메트리·팔레트는 v5 유지 | `teaser_clay_rena_scene.js`; §2 |
| "이거 작업했던거 어떤식으로했는지 기록해놔" | 재사용 플레이북 `docs/research/clay-cinematic-pass-workflow-2026-12-18.md`(clay-short 워크트리) + 기억 노트 등록 | `~/.local/share/opencode/files/memory/projects/hwaro/notes.md` |
| "저기에 추가해 저 남자는 빼버리고" | clay night v3.4: 남성 메이커 제거·레나 교체(별도 문서 `short-clay-night-v3` v3.4 절) | `docs/review/short-clay-night-v3-2026-12-18.md` |

## 2. 시각 작업 관문(필수 칸)

- 첫 컷 PNG 경로: `/Users/heojeongho/Desktop/My/hwaro-worktrees/clay-rena-v6/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 967,160 B, md5 `9250b3077b64a4615054c600ecd713ad`)
- 달라진 점 3줄: 설계 §4와 동일(밤 청록 그라데이션 배경벽+비대칭 보케/스파클, 따뜻한 키·림·ACES/블룸/비네트 그레이드, 약 8% 클로즈(화면 약 12% 확대) 3/4 구도 — 지오메트리·GLB 불변).
- **사용자 시각 승인 대기**.

## 3. 실측 (메인 최종 재실행 완료)

- 메인 최종 재실행: `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK` — Blender 빌드 2회 md5 동일 `e33d491621160224187270d2cb42e4b2`(7,589,680 B·verts 56,731·tris 74,748·materials 15·checks=25_all_pass), 렌더 2회 md5 동일 `9250b3077b64a4615054c600ecd713ad`(967,160 B·1920×1080·DIMS OK·render_ms 195/181(메인 최종 재실행; 이전 main 회차 191/173·worker 회차 188/176)·encode_ms 105·texture_bytes 31,920,808·draws=31), `GLTF images=2 textures=2`·`GLTF_PBR prims=15 pbr_prims=8`·`TEXTURE` 2건·`CLAY11 ... rim=0.42`·`FINISH11 aa=2 outline=off width=0 threshold=0 color=0,0,0` 로그 확인.
- 메인 재실행: `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (kit·gltf·postfx·texlight 4씬 동일).
- 산출 PNG md5 `9250b3077b64a4615054c600ecd713ad`·967,160 B(worker 회차와 동일, 결정론 확인).

## 4. reviewer 정적 검수

reviewer 1패스 `검증됨` — 치명 0 / 중간 2 / 경미 3 (지적 전부 반영 후 메인 재검증).

- **[중간→해소]** 클로즈 배율 표기: 실제 pos z 2.85→2.62(−8.1%), fov 30→29 포함 화면 약 12% 확대 → 설계·리뷰 문서를 "약 8% 클로즈(화면 약 12% 확대)"로 정정.
- **[중간→해소]** 검수 절 임시 자리표시자(placeholder) → 이 절로 대체.
- **[경미→해소]** render_ms: 문서를 메인 최종 실행값 191/173(worker 회차 188/176)으로 구분 표기.
- **[경미→해소]** `WALL={mesh:0,…}` 죽은 초기값 제거 → `WALL_MESH`/`WALL_POS`/`WALL_SCALE` 상수로 정리, 하드코딩 주석의 hot/soft 범위를 실제(0.80~0.95 / 0.30~0.45)로 정정.
- **[경미→해소]** 설계 §1 ①②③ 번호와 리뷰 §1 표 대응 어긋남 → 번호 제거하고 항목명으로 서술.
- **통과 항목**: scene 인자 엔진 검증 범위 내(clay rim 0.42·toon 3/0.5·wrap 0.56·grain 0.055·grainScale 16, GRADE vignette 0.22·brightness 1.035·contrast 1.10·saturation 1.10·exposure 1.18·bloom 0.46·threshold 0.60·aces·aa 2·outline 생략, LIGHT 1.30/0.44, emissive 0.10~0.95), smoke grep 패턴 2줄이 result.json 로그와 완전 일치·나머지 패턴 회귀 없음, `Math.random`/`Date` 0·raw op 0·`hw.kit` 14회, 배경벽 앞면 worst z≈−2.26로 오브(z −1.18~−1.78) 비가림, 4모서리 구체 적중, 오브 투영 잘림 0, `TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34` 유지, GLB md5 `e33d4916…`·PNG md5 `9250b307…` 재계산 일치, 델타 4파일 한정·main clean, "사용자 시각 승인 대기"·정직한 한계 기재.
- **잔여 미확인**: reviewer는 게이트를 실행하지 않아 최종 scene 수정(상수 정리) 후 스모크·regress는 메인이 재실행 확인(§3 갱신). 시각 품질·톤 판정은 사용자 몫.

## 5. 남은 한계

- 설계 §6과 동일: 지오메트리·팔레트 무변경(v5 한계 유지), 블룸 half-res 7탭·보케 원판, HDR+aa2로 outline 생략, 배경벽 약한 toon 밴드, 사용자 시각 승인 대기·미커밋.
