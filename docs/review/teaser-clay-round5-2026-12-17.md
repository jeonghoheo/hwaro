# 검수 — 정호 클레이 흉상 POC 5차 (2026-12-17)

- 대상: `feat/teaser-clay-jeongho` 델타(기준 main `1852c73`) — `stage3/tools/blender/build_clay_jeongho.py`, `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`, `stage3/smoke_teaser_clay_jeongho.sh`, `docs/design/teaser-clay-round5.md`
- 기간: 2026-12-17. 검수 범위: 이번 5차 신규 델타만(기존 파일·무관 작업 제외).
- 방법: 메인이 스모크·Baseline 직접 재실행 + PNG 전체·머리 크롭 열람 + worker 3패스(Code Mode, 프로젝트 지정 플래시) + reviewer 정적 검수(읽기 전용, `opencode-go/hy4-flash`), low 지적 1건 수정 후 동일 reviewer 1회 재검수.
- 참고: 작업 중 별도 세션의 저장소 정리로 main이 `1852c73` → `f883676`으로 전진했다. 이 워크트리의 기준·델타는 `1852c73` 그대로이며 main 병합·커밋은 사용자 몫이다.

## 1. 설계 문서 대응(정적 검수 근거)

| 항목 | 이행 | 근거(file:line) |
| --- | --- | --- |
| 최종 팔레트 14슬롯·pbr_prims 10·노멀맵 2장 | 설계 §2·§2-A v3와 빌더·README·메타 일치. `clay_iris_rim` 제거(`iris_rim_r/l`→`clay_pupil`), `clay_hair_highlight` #665860 추가, `clay_hair_black` #473D42·`clay_skin` #F7DCC6. clay_normal 4 + fiber_normal 6 = 10 | `docs/design/teaser-clay-round5.md`:29,:39 / `build_clay_jeongho.py`:60-66 / `README.md`:8 / `build_meta.json`:947 |
| 계약 25검사 실강제 | 25개 checks 정의 후 미통과 시 problems 누적·`RuntimeError` 종료. `checks=25_all_pass` 로그는 전부 통과 시에만 출력 | `build_clay_jeongho.py`:1502-1835, :1843-1846, :1993 / `build_meta.json`:988-991 / `README.md`:59 |
| 형상·파트 실측 | 111파트·정점 41,147·삼각형 56,152·높이 1.3396·bbox 일치, 머리(캡·비대칭 헤어라인·콤마 프린지·스웁트 락·구레나룻·가닥 26), 얼굴(짙은 갈색 눈·아치 눈썹·다문 미소·볼 블러시·귀), 복장(분리 소매 파카·양털 칼라·터틀넥 2겹·네이비 목도리 루프·꼬리·프린지) | `build_meta.json`:164-946, :947, :982 / `README.md`:40-51 / `docs/design/teaser-clay-round5.md`:17,:21 |
| 씬·스모크 로그/경로 일치 | `TEASER CLAY JEONGHO`·`TEASER FRAME`·`GLTF_PBR prims=14 pbr_prims=10` 패턴과 씬 출력 일치, 키트 전용·RNG 0, 2회 빌드/2회 렌더 md5·dims·TEXTURE 2건 검사 | `teaser_clay_jeongho_scene.js`:11,:14,:15,:54 / `smoke_teaser_clay_jeongho.sh`:44,:51,:54,:151,:156-176,:163,:192 |
| 외부 파일·비공개 사진 미사용 | 노멀맵은 시스템 임시 디렉터리 생성 후 로드, 빌더는 자기 출력 경로만 접근, 비공개 사진·blob·외부 파일 참조 없음, 저장소 복사 0 | `build_clay_jeongho.py`:375-377, :1448, :1486, :1901, :1989 / `README.md`:2,:6 / `docs/design/teaser-clay-round5.md`:12 |
| 시각 작업 관문 표기 | 첫 컷 PNG 경로·md5·달라진 점 3줄·**사용자 시각 승인 대기**·알려진 한계 명시 | `docs/design/teaser-clay-round5.md`:3,:52,:57 / `README.md`:2 |

## 2. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho/stage3/artifacts/clay_jeongho/jeongho_clay_1080p.png` (1920×1080, 481,218 B, md5 `b34999356bc109369554b399ba48a266`)
- 달라진 점 3줄(최종 v3 = 레나 흉상 계열 위 정호 신규 구현·v1~v3 다듬음):
  1. 머리가 매끈한 검은 돔에서 따뜻한 다크 차콜(#473D42)의 밀착 캡·비대칭 옆가르마·이마 V 여백·두 겹 콤마 프린지·비대칭 대각선 정수리 스웁트·하이라이트 가닥(#665860)의 숏 스웁트 헤어로 바뀌고, 짙은 갈색 눈·완만한 아치 눈썹·온화한 다문 미소·노출 귀의 클레이 흉상이 읽힘.
  2. 복장이 살구빛 피부(#F7DCC6) 위에서 딥 올리브 파카(#5F6F5A)의 슬림 몸통·분리 set-in 소매·플래킷·단추 3·지퍼 풀, 브라운 양털 칼라(#92704F, 밴드·라펠·퍼프 10), 2겹 크림 터틀넥(#F1E6CE), 네이비 목도리 루프 2겹·꼬리·프린지 4로 분리되어 읽힘.
  3. 3/4 웜 스튜디오 1080p 원컷·14재질·임베드 노멀맵 2장(clay 4+fiber 6=pbr_prims 10)·자체 계약 25검사(111파트, 높이 1.3396, 삼각형 56,152)·2회 빌드/렌더 md5 동일.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.
- 레퍼런스 대조(비공개 사진 01~04는 느슨한 특징 단서로만 열람·저장소 미복사; 클레이/펠트 인형 레퍼런스는 스타일 방향만):
  - 맞는 방향: 클레이/비닐 인형의 둥근 얼굴·부드러운 표면·따뜻한 저채도 팔레트·스튜디오 조명, 짧은 검은 머리의 옆으로 쓸어내린 콤마 프린지·귀 노출·부드러운 볼·다문 온화한 미소·짙은 눈썹/눈. 티저 바이블의 정호 겨울 복장(올리브/차콜 파카·브라운 양털 칼라·크림 니트 터틀넥·남색 목도리)을 흉상으로 축약하고, 기본 안경 없음(미스터리 버전은 다음 후보)을 지켰다.
  - 한계: 머리 픽셀 명도가 낮고(p50=11, p99=51, max=177, 0..255 max채널; 가닥 대비는 육안 확인), 볼 블러시가 여전히 두 타원 패치로 보이며, 상단 크라운 노치 배경 노출 2px(육안 식별 불가 수준), 정적 단일 메시(스킨·모프·표정·안경 변형 없음), 양털 퍼프·옷 주름·니트 짜임은 단순 클레이 수준, 실루엣을 깨는 실제 섬유 메시/보풀 없음, 노멀맵은 전역 평면 UV 투영이라 부위별 아틀라스 아님.

## 3. 실행 명령·실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_jeongho.sh` → **`CLAY JEONGHO SMOKE OK`**
  - Blender 빌드 2회 md5 동일 `37a39472fc52ce1279822a8000cbdba7`, bytes 6,977,600, verts 41,147·tris 56,152·materials 14·images/textures 2/2·pbr_prims 10·height 1.3396, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `b34999356bc109369554b399ba48a266`, `DIMS OK` 1920×1080, render_ms 138/126(회차 변동), texture_bytes 27,773,608, PNG 481,218 B
  - result 로그 확인: `TEASER CLAY JEONGHO path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=6977600 prims=14 nodes=14 generator=Khronos glTF Blender I/O v5.3.43`, `TEASER FRAME t=0 shot=clay_jeongho_34 draws=14 center=234,205,155 corner=226,208,185`, `GLTF images=2 textures=2 animations=0 duration=0`, `GLTF_PBR ... prims=14 pbr_prims=10 jpeg_images=0 textures=2`, `TEXTURE` 2건·`format=Rgba8Unorm bytes=5592404 level0=4194304`, `CLAY11`/`FINISH11`·waiver 확인
  - 산출물 해시: `jeongho_clay.glb` 6,977,600 B·md5 `37a39472fc52ce1279822a8000cbdba7`; `build_meta.json` 32,286 B·md5 `d342bd18092e233afd10bebb09afcb81`(111 parts, checks 25 all true); `README.md` 12,020 B·md5 `c7269e41f1c1f61aae14fa75c9e3cc74`; `anim.mp4` 33,185 B·md5 `5188a1c6f51fa8d31814cdbaa8fb6cf7`; PNG 481,218 B·md5 `b34999356bc109369554b399ba48a266`
- `cd stage3 && bash regress.sh` → **`BASELINE OK (4)`** (kit 120·gltf 48·postfx 120·texlight 24 png/mp4 same, DIFFSCENES 없음)
- 범위: 기존 tracked 파일 수정 0, 신규 파일만(스모크·엔진 `stage3/src/**`·기존 자산·기존 씬/스모크 무변경). `git status`는 `docs/design/teaser-clay-round5.md`·`stage3/assets/teaser/clay/jeongho/`·`stage3/scenes/teaser_clay_jeongho_scene.js`·`stage3/smoke_teaser_clay_jeongho.sh`·`stage3/tools/blender/build_clay_jeongho.py` 무추적만 표시.

## 4. reviewer 정적 검수

- **1차**: 판정 `검증됨`. 지적 1건(low, `docs/design/teaser-clay-round5.md`:38 "팔레트 9색 밝힘"이라 쓰고 괄호에 10개 hex 열거 — 과거 v2 패스 기록의 수·열거 불일치, 현재 자산 값 무영향). 최소 수정안: "9색" 수치 표기 제거 또는 10색으로 정정.
- **수정**: 해당 문구를 `팔레트 색조 밝힘(`으로 정정(수치 주장 제거).
- **재검수**: 판정 `검증됨`, `finding_count_resolved=true`, 새 지적 0건. 근거 `docs/design/teaser-clay-round5.md`:38 — `팔레트 색조 밝힘(피부 #F5D8BF·…·입술 #C9836E)`, 파일 내 "9색" 0건. 두 reviewer 호출 모두 `gate_note`: 게이트 미실행(정적 검수 전용) — 실행 검증은 위 §3 메인 실행 출력으로 판정.
- reviewer 남은 의심(그대로 기록): 게이트·스모크·Baseline·GLB 해시 대조는 reviewer가 직접 실행하지 않음(메인 실행 보고만 참조); 엔진 로그 포맷(GLTF_PBR·CLAY11·FINISH11·waiver)의 실제 출력 일치 여부는 reviewer 범위 밖(stage3/src 미열람).

## 5. 미검증·다음 행동

- 미검증(사용자 판정 전): 최종 심미·캐릭터 유사도 판정 — **사용자 시각 승인 대기**. 그 밖의 미검증은 없다(스모크·Baseline·정적 검수·문서 일치 모두 실행/근거 확인).
- 다음 후보(사용자 결정 후): 승인 시 ① 정호 안경(둥근 은테) 미스터리 변형·표정 파츠/모프 ② 레나·정호 투샷/씬 ③ 최종 Stage 12 티저 재작성. 2회 연속 반려 시 방향 전환을 사용자에게 1회 질문.
- 커밋·푸시는 사용자 직접 — 현재 워크트리 `feat/teaser-clay-jeongho`(`1852c73` 기준) 신규 파일 무추적, main은 별도 세션 정리로 `f883676`.

## 6. 변경 파일

- 신규: `stage3/tools/blender/build_clay_jeongho.py`, `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`, `stage3/smoke_teaser_clay_jeongho.sh`, `docs/design/teaser-clay-round5.md`, `docs/review/teaser-clay-round5-2026-12-17.md`.
- 산출물(ignored): `stage3/artifacts/clay_jeongho/{jeongho_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`, `stage3/run/clay_jeongho_*`.
- 미변경: `stage3/src/**`, 기존 baseline·기존 자산·기존 씬/스모크, 레나 파일·다른 워크트리.
