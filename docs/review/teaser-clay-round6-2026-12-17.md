# 검수 — 정호 클레이 흉상 6차 (v4/v4b: hex 주석 피드백 반영, 2026-12-17)

- 대상: `feat/teaser-clay-jeongho` 델타(기준 main `1852c73`) — `stage3/tools/blender/build_clay_jeongho.py`, `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`, `docs/design/teaser-clay-round6.md`, `docs/research/clay-character-modeling-reference-2026-12-17.md`, `docs/design/teaser-clay-round5.md` 상단 안내 1줄
- 기간: 2026-12-17. 검수 범위: 이번 6차 변경 델타만(5차 이전 기록·무관 파일 제외).
- 방법: 메인이 주석 폴더의 `contact-sheet.webp`·`frames/frame-01.png`·`frames/frame-02.png`·`summary.md`와 사용자 클레이/비닐 레퍼런스 6장을 직접 열람 → `docs/design/teaser-clay-round6.md` 먼저 작성 → **researcher(웹 조사)·explore(로컬 탐색)·worker(구현 writer 1) 3개 동시 투입** → 메인 PNG 전체·머리/칼라 크롭 열람·v4b 피드백 → 메인 스모크·Baseline 직접 재실행 → reviewer 정적 검수(읽기 전용, `opencode-go/hy4-flash`) 1차 → 지적 수정 → 재검수 1회.
- 참고: 작업 중 별도 정리 세션으로 main이 `1852c73` → `f883676`으로 전진했다. 이 워크트리 기준·델타는 `1852c73` 그대로이며 커밋·병합·푸시는 사용자 몫이다.

## 1. 주석 피드백 대응 (이미지 마크 + 음성)

| # | 피드백 | v4/v4b 반영 | 근거(file:line) |
| --- | --- | --- | --- |
| 1 | 볼 연지 원형 패치 제거(“연지 같은 거 지워”) | `blush_r/l` 삭제, `clay_blush`는 `ear_concha_r/l`만 | `build_clay_jeongho.py`:1979-1988, :2013-2015 / `README.md` 구성 절 / `round6.md`:12,:35 |
| 2-1 | 콧대 세로선 제거·사람 코 | `nose_bridge`·`nose`·`nose_wing_r/l` 삭제, head 92×56 단일 메시 `nose_sculpt(x,z)`(콧대 경사·코끝·콧방울·미세 오목) | `build_clay_jeongho.py`:764-800, :1975-2008 / `round6.md`:13,:36 |
| 2-2 | 코끝 빨간 점 제거 | `nose_tip_blush` 삭제, `forbidden_tokens`에 nose·blush_ 포함 | `build_clay_jeongho.py`:1975-1988 / `round6.md`:14 |
| 2-3 | 떡 같은 귀 → 귀 구조 표현 | 귀 7층 해부(바닥·헬릭스 C 림·대이각·이각·concha·이주·귓불), v4b에서 중심 (±0.276, −0.036, 0.902)·1.08배·13°로 앞·밖 확대해 양쪽 노출 | `build_clay_jeongho.py`:717-721, :1280-1300 / `round6.md`:15,:37,:54-55 |
| 2-4 | 모자·덩어리 헤어 → 코일 헤어 | 숨은 얇은 두피 베이스 + 볼륨 코일 13 + 표면 코일 20(35% 하이라이트) + 프린지 5 + 왼 템플 1; v4b에서 귀 위/관자 가는 끝 정리·오른쪽 크레스트 +0.005~0.006 | `build_clay_jeongho.py`:1403-1472 / `round6.md`:16,:38,:54 |
| 2-5 | 갈색 칼라 정체불명 → 셔링 칼라 | 도넛 토러스·큰 퍼프 삭제, C 밴드+앞 라펠 2(width_r 0.050·thick 0.023)+어깨 플리스 2+작은 tuft 48(r 0.015~0.021·40~55% 매립·다열); 네이비 목도리 얇은 루프·슬림 꼬리로 구분 | `build_clay_jeongho.py`:1198-1274 / `round6.md`:17,:39,:54 |
| 유지 | 눈·눈썹·미소·터틀넥·목도리·파카·플래킷·단추·지퍼·3/4 웜 스튜디오 1080p | 유지(씬 카메라·조명·클레이·postFX·로그 불변, 씬 헤더 주석만 v4 갱신) | `teaser_clay_jeongho_scene.js`:1-9 |

## 2. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho/stage3/artifacts/clay_jeongho/jeongho_clay_1080p.png` (1920×1080, 487,533 B, md5 `f9e827dde21a02d96f6be9f837f53abc`)
- 달라진 점 3줄(v3→v4b):
  1. 볼 연지 원형 패치와 코끝 빨간 점이 사라지고, 콧대 swept tube 선·별도 코 구슬/콧방울 파트가 없어지며 **head 단일 메시 표면의 일체형 사람 코 sculpt**(콧대 경사·코끝·콧방울·미세 오목)로 바뀌었습니다.
  2. 귀가 떡 하나에서 **헬릭스 C 림·대이각·이각·concha·이주·귓불의 7층 해부**로 바뀌고 앞·밖 확대로 양쪽 귀가 보이며, 헤어는 캡+ridge에서 **숨은 얇은 두피 베이스+분리된 점토 코일(볼륨 13·표면 20·프린지/템플 6)+이중 톤(#5E4E4A/#947B73)·비대칭 크레스트**로 재구성됐습니다.
  3. 갈색 도넛 칼라+큰 퍼프가 **열린 앞깃 셔링 칼라(C 밴드+라펠 2+어깨 플리스 2+작은 tuft 48)** 로 바뀌고, 네이비 목도리는 얇은 루프+슬림 꼬리+프린지로 정리되어 칼라·목도리·파카·터틀넥 레이어가 구분됩니다.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.
- 레퍼런스 대조(개인 워크스페이스 6장 열람만·저장소 미복사, 상세 [조사 문서](../research/clay-character-modeling-reference-2026-12-17.md) §4):
  - 맞는 방향: ref_4~6의 “매끈한 캡이 아니라 분리된 코일 락의 층·골·흐름, 열린 셔링 라펠, 색 점 대신 형태로 읽히는 얼굴” 원칙을 정호 오리지널 해석으로 반영. 귀·코·헤어·칼라가 사용자 주석 5건과 대응.
  - 한계: 헤어는 여전히 스타일화된 점토 코일(실사 머리카락 결 아님)·정수리 코일 행이 약간 규칙적, 얼굴은 단순 클레이 인형 톤(비공개 사진의 세부 인상과 1:1 유사도 아님), 귀는 단순화된 7층 해부, 정적 단일 메시(표정·안경 변형 없음), 얼굴 피부는 균일한 살구빛, 파카는 어두운 올리브로 음영이 다소 무거움. v4 최초의 왼쪽 귀 미노출·가는 코일 안테나·공 같은 터프트는 v4b에서 수정.

## 3. 실행 명령·실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_jeongho.sh` → **`CLAY JEONGHO SMOKE OK`**
  - Blender 빌드 2회 md5 동일 `17bcde561b014ef400c1160740d4444f`, bytes 7,271,352, verts 48,332·tris 66,792, materials 14·images/textures 2/2·pbr_prims 10·height 1.2973, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `f9e827dde21a02d96f6be9f837f53abc`, `DIMS OK` 1920×1080, render_ms 138/132(최종 재실행 217/203 — 회차 변동), texture_bytes 27,773,608, PNG 487,533 B
  - result 로그: `TEASER CLAY JEONGHO path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=7271352 prims=14 nodes=14 generator=Khronos glTF Blender I/O v5.3.43`, `TEASER FRAME t=0 shot=clay_jeongho_34 draws=14 center=235,205,155 corner=226,208,185`, `GLTF images=2 textures=2 animations=0 duration=0`, `GLTF_PBR ... prims=14 pbr_prims=10 jpeg_images=0 textures=2`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver 확인
  - 산출물 해시: `jeongho_clay.glb` 7,271,352 B·md5 `17bcde561b014ef400c1160740d4444f`; `build_meta.json` 41,181 B·md5 `2065e22a0c03d1118508e3814a5a317b`(146 parts, checks 25 all true); `README.md` 13,373 B·md5 `b4bc34c494822b5b9f5d4077f481e1a0`; `anim.mp4` 34,317 B·md5 `92c7ff3b654dc31ea8a12ae8b5437086`; PNG 487,533 B·md5 `f9e827dde21a02d96f6be9f837f53abc`
- `cd stage3 && bash regress.sh` → **`BASELINE OK (4)`** (kit 120·gltf 48·postfx 120·texlight 24 png/mp4 same, DIFFSCENES 없음 — v4b 직후·하이라이트 목록 수정 후 2회 확인)
- 범위: 기존 tracked 파일 수정 0, 신규/기존 신규 무추적 파일만. `stage3/src/**`·baseline·기존 자산(레나 포함)·기존 씬/스모크 무변경, `smoke_teaser_clay_jeongho.sh` 패턴 변경 없음(9,202 B), 레퍼런스 이미지 저장소 복사 0, 빌더 외부 파일 의존 0.

## 4. reviewer 정적 검수 (opencode-go/hy4-flash, 읽기 전용)

- **1차**: 판정 `검증됨`. 지적 3건:
  1. **medium** — `docs/design/teaser-clay-round6.md`:35,:42 계약 검사명 `face_color_patches_absent`·`headband_absent`·“pantecho”가 실제 빌더/build_meta 키에 없음(실제 부재 검사는 `v4_absences_and_nose_sculpt_ok`). 최소 수정: 실제 키·forbidden_tokens 설명으로 교체, pantecho 제거.
  2. **low** — `docs/research/clay-character-modeling-reference-2026-12-17.md`:16 메시명 `clay_*gra` 오타. 최소 수정: `clay_<캐릭터>`(예: clay_jeongho·clay_rena).
  3. **low** — `stage3/tools/blender/build_clay_jeongho.py`:1941 `required_part_groups["hair_highlight"]`가 실제로는 `clay_hair_black`인 strand_03/07/12를 열거(진짜 하이라이트 00/01/02/04/05/09/16+fringe_02 누락). 최소 수정: 실제 하이라이트 파트 목록으로 정렬.
- **수정**: 위 3건 모두 국소 수정(문서 2곳 + 빌더 목록 1곳). 재빌드·스모크 후 GLB/build_meta/README/PNG md5는 수정 전과 동일(지오메트리·재질 무변경), `checks=25_all_pass`, `BASELINE OK (4)` 재확인.
- **재검수**: 판정 `검증됨`, `resolved=[true,true,true]`, 근거 file:line 확인(문서의 실제 검사명·forbidden_tokens·highlight 목록이 빌더 1941-1943/1975-2015와 일치). 새 지적 low 1건 — 조사 문서 실측 줄의 render_ms에 “최종 재실행 217/203(회차 변동)” 병기가 빠짐 → 메인이 즉시 병기(규칙상 재검수는 1회만 수행, 이 low 문구 수정은 재검수 생략하고 문서에 기록).
- 두 reviewer 호출 모두 `gate_note`: 게이트 미실행(정적 검수 전용) — 실행 검증은 위 §3 메인 실행 출력으로 판정. reviewer 남은 의심: 렌더·아티팩트 수치/해시는 메인 실행 보고에 의존, research 문서 웹 출처·로컬 프로브는 researcher/explore 반환 신뢰(재실행 금지), 사용자 시각 승인은 미완료.

## 5. 병렬 조사·재사용 산출물

- `docs/research/clay-character-modeling-reference-2026-12-17.md`(28,062 B) — 웹 확인 사실(Blender 5.3 Manual Clump/Curl/Profile/Curve Geometry/Curve to Mesh/Braid, Remesh·Clay Strips·Crease, StackExchange curl/fur/bpy 변환, Wikipedia 귀 해부 등 URL·조회일 2026-12-17 명기, AI 모드 0출처·튜토리얼 열람 실패는 **미확인** 분리) + explore 로컬 Blender 5.3.0 headless 프로브 표(curve bevel→mesh·metaball·remesh voxel·subsurf·displace·smooth·boolean·solidify·shrinkwrap·GN·bmesh 동작 / Hair Curves→mesh 실패 / 예외에도 exitCode 0) + 레퍼런스 6장 원칙 + v4/v4b 적용 + 다음 캐릭터용 체크리스트·레시피·업그레이드 후보.
- researcher는 파일 쓰기 없이 JSON 반환, explore는 읽기 전용, 문서 작성은 메인. 개인 사진·blob 복사 0.

## 6. 미검증·다음 행동

- 미검증(사용자 판정 전): 최종 심미·캐릭터 유사도 판정 — **사용자 시각 승인 대기**. 그 밖에는 스모크·Baseline·정적 검수·문서 일치 모두 실행/근거 확인.
- 한계: §2의 시각 한계 + 웹 튜토리얼 일부 미확인 + 고급 모디파이어는 미도입(계약·문서 갱신 필요).
- 다음 후보(사용자 결정 후): 승인 시 ① 정호 둥근 은테 안경 미스터리 변형·표정 모프 ② 레나에 같은 코일 헤어·코 sculpt·귀 해부 이식 ③ 투샷/씬·최종 Stage 12. 같은 결과 2회 연속 반려 시 방향 전환 1회 질문.
- 커밋·푸시는 사용자 직접 — 워크트리 `feat/teaser-clay-jeongho`(`1852c73` 기준) 신규 파일 무추적, main은 `f883676`.

## 7. 변경 파일

- 수정(워크트리 내 기존 신규 파일): `stage3/tools/blender/build_clay_jeongho.py`(111,340 B), `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`(2,965 B, v4 헤더 주석).
- 신규 문서: `docs/design/teaser-clay-round6.md`, `docs/research/clay-character-modeling-reference-2026-12-17.md`, `docs/review/teaser-clay-round6-2026-12-17.md`. `docs/design/teaser-clay-round5.md` 상단 6차 안내 1줄.
- 산출물(ignored): `stage3/artifacts/clay_jeongho/{jeongho_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`, `stage3/run/clay_jeongho_*`.
- 미변경: `stage3/src/**`, 기존 baseline·기존 자산(레나 포함)·기존 씬/스모크, 다른 워크트리.
