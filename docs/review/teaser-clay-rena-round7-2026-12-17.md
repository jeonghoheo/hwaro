# 검수 — 레나 클레이 흉상 POC 7차 (2026-12-17)

- 대상: `feat/teaser-clay-round4` 델타(기준 main `1852c73`, 4·5·6차 미커밋 위 7차 반영분 포함) — `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, 재생성 자산 3파일, 7차 설계·검수 문서·이전 연구 문서
- 기간: 2026-12-17. 검수 범위: 7차 델타(4·5·6차 산출물은 7차로 대체).
- 방법: 메인이 헥스 주석 `contact-sheet.webp`·`frames/frame-01..10.png`와 실사 레나 사진 7장(열람 전용·저장소 미복사)을 직접 열람·대조 → worker 5패스(v1~v5, Code Mode) → 메인 스모크·Baseline 재실행 → reviewer 정적 검수(읽기 전용·게이트 미실행).

## 1. 사용자 피드백 대응 (헥스 주석 `1797521724431-792dd398e3466a1c32c9490355e30308`)

| # | 피드백 | 반영(v5 최종) | 근거 |
| --- | --- | --- | --- |
| 1 | "진짜 사진 볼 보고 네가 만든 거랑 계속 비교해서 사진과 같이 될 때까지 수정" · "레나 느낌이 안 나" | 실사 7장·헥스 10프레임을 메인이 직접 대조(사진은 저장소 미복사, 분석 크롭은 저장소 밖 temp)하고 v1~v5마다 비교·방향 수정. 6차의 치비 비율·어두운 빨간 돔·작은 고양이 코·작은 무표정 입을 성인 타원·밝은 구리 웨이브·자연스러운 코·밝은 로즈 다문 미소로 교체 | 설계 §2; `docs/design/teaser-clay-rena-round7.md` |
| 2 | "머리카락이랑 어떤 느낌이야?" | 중앙 가르마 x=0, 밝고 차분한 구리색 #DE9A6E/#B06E4B, 캡 1.050배·헤어라인 55.5/83/89/131°, crown 17개(브리징 5)·long 16·mid 8·inner 5·side 4·가슴 앞 4층 8가닥·rib 16+fine rib 8·fly 4 = 머리 87파트, 정수리 단일 돔·매끈한 가르마 | `build_clay_rena.py` hair 블록; `build_meta.json` parts(hair 87); README; PNG |
| 3 | 얼굴·이목구비 (실사 대조에서 도출) | 밝은 핑크 피부 #F7E1DB, 좁고 긴 타원(HEAD_RX 0.195·RZ 0.315·RZ_BOT 0.68·lower taper 14%·cheek +0.020·relief), 밝은 회헤이즐 눈 #9A9470/#5C5742(±0.082·EYE_Z 0.878·위/아래 눈꺼풀), 풍성한 아치 눈썹 #A76B53, 뚜렷한 중간 코 5파트, 밝은 로즈 다문 미소 #F5C2BB(±0.0735·입꼬리 +0.0128), 주근깨 60개 #E8C1B0 | `build_clay_rena.py` head/eye/nose/mouth/freckles 블록; `build_meta.json` palette 15; README; PNG |
| 4 | 귀걸이·목 (실사 대조) | 큰 흰 진주 드롭 → 작은 스터드 r 0.0048(±0.1985/−0.012/0.800), 귀 7파트/쪽 유지, 목 반지름 +22% | `build_clay_rena.py` ear/pearl/neck; README |
| 5 | "@orchestrate 계속 비교하면서 만들어" | worker 1(순차 5패스) + 메인 직접 대조·스모크·Baseline, 조사 문서(6차 연구 2편) 참고 | 본 문서 §3·§4; 설계 §6 |

## 2. 시각 작업 관문(필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 614,935 B, md5 `5c1b63a7c13599a92fdabdfbc324aa81`)
- 달라진 점 3줄:
  1. 얼굴을 좁고 긴 성인 타원형(HEAD_RX 0.195·HEAD_RZ 0.315·HEAD_RZ_BOT 0.68, relief)으로 재구성하고, 밝은 핑크 피부(#F7E1DB)·덮인 회헤이즐 눈(#9A9470/#5C5742)·풍성한 아치 눈썹(#A76B53)·뚜렷한 중간 코·밝은 로즈 다문 미소(#F5C2BB)·은은한 주근깨 60개(#E8C1B0)로 레나의 성인 얼굴 특징에 맞춤.
  2. 머리를 중앙 가르마(x=0)·차분한 구리색(#DE9A6E/#B06E4B)으로 재구축해 crown 17개·긴 락 16개·중간 락 8개·안쪽 5개·앞옆 4개·가슴 앞 4층 가닥 8개·표면 리브 16+가는 리브 8·잔머리 4개(머리 87파트)로 가슴까지 내려오는 느슨한 웨이브와 매끈한 단일 돔 정수리·가르마 홈을 만듦.
  3. 큰 흰 진주 드롭을 작은 스터드(r 0.0048)로 줄이고 목을 두툼하게(+22%) 했으며, 15번째 재질 `clay_freckle`을 추가(materials/prims 15·pbr_prims 8)하고 코트·카울·소매·단추·clay/LIGHT/SHOT/카메라는 유지함.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 3. 실행 명령·실측(메인 재실행)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK` (`stage3/run/clay_r7_smoke_final.log`)
  - 빌드 2회 md5 동일 `e33d491621160224187270d2cb42e4b2`, bytes 7,589,680, verts 56,731·tris 74,748·materials 15·images/textures 2/2·height 1.2234, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `5c1b63a7c13599a92fdabdfbc324aa81`, `DIMS OK`, render_ms 190/177(최종 run; 회차 변동), encode_ms 167, texture_bytes 27,773,608, anim.mp4 51,679 B·md5 `50dd74289c990eca7257eb2c98b50f33`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=15 pbr_prims=8`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (기존 4씬 동일, 메인 재실행)
- 산출물 md5/bytes: GLB 7,589,680 B·`e33d4916…`, build_meta 68,865 B·`a3c2e6de…`, README 18,372 B·`0fee8228…`, PNG 614,935 B·`5c1b63a7…`, anim.mp4 51,679 B·`50dd7428…`.
- 파트 138(머리 87: cap1 crown17 long16 mid8 inner5 side4 front8 rib16 fine8 fly4; 기타 51), 팔레트 15색, `clay_hair_deep` 파트 = hair_cap + hair_inner_01..05, bbox Blender min (−0.371,−0.30514,0)·max (0.371,0.33323,1.22344).
- 엔진 `stage3/src/**` 수정 0, `git diff --check` clean, 참조 사진 저장소 복사 0. scene 헤더 주석만 round 7 v5, smoke 스크립트는 `prims=15 pbr_prims=8` 패턴·ok 메시지 2줄 변경, builder 상단 주석 crown 17개로 정정.

## 4. 패스 기록 (worker 5패스, 메인 실사 대조)

| 패스 | 핵심 변경 | 파트/ tris/ height | GLB md5 / PNG md5 | 메인 대조 결과 |
| --- | --- | --- | --- | --- |
| v1 | 15슬롯(clay_freckle)·성인 타원·덮인 눈·중간 코·열린 미소(teeth 8)·주근깨 36·머리 70(중앙 가르마·crown 8·front 4)·스터드 0.0048 | 121 / 75,580 / 1.20394 | `b59fcfcba69ab9dbd108ab5abade0df4` / `3a7f47dc4c6f0e5116fba46a5a234ee7` | 치아 구슬 부자연·얼굴 넓고 짧음·큰 돌출 초록눈·얇은 콧대·두 클러스터 주근깨·정수리 구멍·성긴 앞 튜브·진한 적갈색 → v2 |
| v2 | 다문 미소(teeth 삭제)·HEAD_RX 0.228·RZ 0.300·RZ_BOT 0.63·눈 ±0.095·sclera 0.031·iris #7F7A5A·눈썹 0.0026→0.0016·코 확대·주근깨 60·머리 #E9A87A/#B4704D·crown 12·long radial14·front 6·rib16·edge4 | 125 / 74,296 / 1.20835 | `7fd52451db1a4a238a3ed0b55f81fa07` / `ef52ad3d3e4db57d3784ca6bddb4d41f` | 다문 미소·밝은 구리·주근깨 개선, 그러나 얼굴 가로:세로 ≈1:1·졸린 실눈·얇은 눈썹 선·코 혹·립스틱·정수리 M자/쐐기 틈·성긴 앞가닥 → v3 |
| v3 | HEAD_RX 0.195·RY 0.270·RZ 0.315·RZ_BOT 0.68·relief·눈 ±0.082·sclera 0.036·iris #8C8763·눈썹 0.0050→0.0026·코 w 0.021·p 0.023·tip 0.0265·wings ±0.031·입 ±0.068·#F0B7B0·목 +12~15%·머리 #E8A97D/#BE7A55·crown 12·long radial12·front 6·관자 83°/옆 89° | 125 / 68,300 / 1.22351 | `a95fd441f77ec88e3f36b85270fbc98a` / `1d44ef32f32fad59075efbac6d9917e6` | 비율·정수리 진전, 그러나 어두운 올리브 구슬눈·얇은 선 눈썹·작은 코 혹·진한 립스틱/검은 선·뾰족한 아래턱·정수리 사각 아티팩트/쐐기 틈·굵은 튜브 → v4 |
| v4 | lower taper 0.14·cheek +0.020·relief 강화·iris #9A9470/#5C5742·sclera #F5EADF·sclera 0.0375·lower_lid·위 덮개 18~22%·눈썹 0.0058→0.0032 #A76B53·코 w 0.022·p 0.026·d 0.013·tip 0.0290×0.0235×0.0200·wings 0.0100→0.0078·±0.035·입술 #F5C2BB·±0.072/0.070/0.063·+0.011·mouth_line 0.0004·머리 #DE9A6E/#B06E4B·crown 14·front 8·fine rib 8·edge 4 | 139 / 73,668 / 1.2241 | `7646390f864a87ad6e8168c23b4173a4` / `9908ef833182a04889a81c24b2bf7ad1` | 큰 진전, 다만 이마 위 어두운 선 2개(hair_edge)·정수리 V 홈/쐐기 틈/미세 주름·처진 아래덮개·미소 조금 더 따뜻하게 → v5 |
| v5 | `hair_edge_*` 4개 삭제·브리징 crown c01·r06/l06·극점 겹침 −0.050·taper 0.60~0.90(끝 0.46/0.42)·crown 17·upper_lid z 0.0180(14~18%)·틸트 0°·lower_lid 0.0365×0.0036×0.0060·−0.0158·LIP_HALF 0.0735·LOWER 0.0715·MOUTH 0.064·SMILE_LIFT +0.0128 | 138 / 74,748 / 1.22344 | `e33d491621160224187270d2cb42e4b2` / `5c1b63a7c13599a92fdabdfbc324aa81` | 이마 어두운 선 0, 정수리 V 홈/쐐기 틈/노치 제거, 눈 더 열리고 아래 눈가 매끈, 미소 약간 넓고 따뜻함 → 최종 |

## 5. reviewer 정적 검수

- 1차(Code Mode reviewer, `opencode-go/hy4-flash`, 읽기 전용·게이트 미실행): **`미검증`** — 기준 5항목 대부분 정적 일치(문서·시각 관문·계약 15슬롯/138파트/crown 17/checks 25·smoke diff 2줄·scene 헤더 주석만·엔진 `stage3/src` 0·사진 미복사·research 2문서). 지적 3건: ① **medium** — builder purpose 문자열 끝 헤어 합계 `= 88`이 87파트 계약과 모순(build_meta.json:6·build_clay_rena.py:2763) ② **low** — builder 활성 코드 주석 3곳 `round 7 v3` 구버전 표기 ③ **low** — 문서 encode_ms 114 vs 최종 result.json 113 불일치.
- 수정(메인): ① builder purpose `= 88`→`= 87` 후 `bash stage3/smoke_teaser_clay_rena.sh` 재실행 → `CLAY RENA SMOKE OK`(GLB md5 `e33d4916…`·PNG md5 `5c1b63a7…` 불변, build_meta md5 `ff954b9b…`→`a3c2e6de…`, README md5 `0fee8228…` 불변, purpose `= 87`·`= 88` 0) ② builder 주석 3곳+2차에서 발견된 1곳(대문자 `Round 7 v3`, 총 4곳) `round 7 v3`→`round 7 v5` ③ 문서 render_ms/encode_ms를 최종 실행 로그·result.json 기준으로 갱신(render_ms 190/177, encode_ms 167 — 회차 변동 명시).
- 2차(수정 확인, reviewer `opencode-go/hy4-flash`, 읽기 전용·게이트 미실행): **`검증됨`** — 지적 ① purpose `= 87` 반영(py·build_meta, `= 88` 0)·계약값(138파트/머리 87/palette 15/checks 25/GLB `e33d4916…`/verts 56,731/tris 74,748/height 1.22344) 유지 ③ 문서 render_ms 190/177·encode_ms 167·build_meta `a3c2e6de…`·README `0fee8228…`·anim `50dd7428…` 일치·§5 1차 기록/수정내역·시각 관문·남은 한계 유지·회귀 없음(smoke diff 2줄·scene 헤더만·`stage3/src` 0·사진 0) 확인. 신규 high/medium 0. 남은 low 1건: builder 696행 대문자 `Round 7 v3` 주석 잔존 → 메인이 `Round 7 v5`로 1줄 수정(주석만 변경, GLB/meta/README/PNG md5 불변 — 스모크 재실행 불필요). reviewer는 게이트·md5 재계산을 하지 않았으므로 실행 검증은 메인 스모크 출력(§3)으로 확인.

## 6. 남은 한계·미검증

- 7차 v5는 6차 대비 인물 특징이 크게 개선됐지만 여전히 스타일화된 클레이 인형 POC이며 사진과 1:1 초상 일치는 아니다(눈·코끝·입술은 단순화된 analytic 볼륨, 머리는 87개 analytic 파트, 다문 미소로 치아·활짝 웃는 표정·미세 피부 음영은 미재현). 최종 심미 판정은 사용자 시각 승인 대기.
- reviewer는 게이트를 실행하지 않아 md5 재계산·2회 빌드/렌더 동일성은 메인 스모크 출력으로 확인한다.