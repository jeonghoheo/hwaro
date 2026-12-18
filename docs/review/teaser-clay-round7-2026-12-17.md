# 검수 — 정호 클레이 흉상 7차 (v5f: 비공개 레퍼런스 특징 대조·반복 수정, 2026-12-17)

- 대상: `feat/teaser-clay-jeongho` 델타(기준 main `1852c73`, 기존 워크트리 재사용·미커밋) — `stage3/tools/blender/build_clay_jeongho.py`(141,470 B, v5f), `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`(4,069 B, 헤더 주석만 v5f), `docs/design/teaser-clay-round7.md`, `docs/research/clay-likeness-capture-2026-12-17.md`, `docs/review/teaser-clay-round7-2026-12-17.md`.
- 기간: 2026-12-17. 검수 범위: 이번 7차 델타만(5·6차 기록·무관 파일 제외).
- 방법: hex-annotate `1797521436476-0f167683fc4bb061be3078c313472ce3`(1:30, OpenCode Dev)의 `contact-sheet.webp`·`frames/frame-01..08.png`·`summary.md`·`annotation.json`을 먼저 열람 → 비공개 레퍼런스 사진 7장(`~/.local/share/opencode/files/references/hwaro-teaser/private/couple-photos-2026-12-15/`)을 **개인 워크스페이스에서 열람만** 하고 특징을 표로 정리(저장소·에셋·문서에 복사·임베드 0) → `docs/design/teaser-clay-round7.md` 먼저 작성 → **researcher(웹 조사)·explore(로컬 인벤토리)·worker(구현 writer 1) 3개 동시 투입** → worker 6패스(v5a→v5f)와 메인 시각 대조 6회 반복 → 메인 스모크·Baseline 재실행 → reviewer 정적 검수(읽기 전용, `opencode-go/hy4-flash`) 1차 → 지적 2건 수정·재생성 → 재검수 1회.
- 참고: 빌드·렌더·스모크·Baseline은 메인이 최종 재실행했다. 비공개 사진은 열람만 했고 빌더는 외부 파일을 읽지 않는다(수치 파라미터만).

## 1. 주석 피드백 대응 (이미지 마크 + 음성)

| # | 피드백(프레임/발화) | 해석 | v5a→v5f 반영 |
| --- | --- | --- | --- |
| 1-2 | frame-01·02 현재 v4b 렌더 빨간 원 + “지금 이거를 여기 … 보면은 경우가 있잖아” | 현재 결과물을 레퍼런스 사진과 비교하라는 지시 | v4b를 기준선으로 실제 인물 특징을 7항목 매트릭스로 대조(§2) |
| 3-4 | frame-03·04 비공개 커플 사진의 남성 얼굴·머리 원 + “계속 비교하면서 똑같이 … 얼굴이랑 … 될 때까지 계속 수정해” · “계속 보고 비교해 가지고 수정해” | 얼굴·머리 특징이 같아질 때까지 렌더↔사진 반복 비교·수정 | v5a→v5f 6패스, 패스마다 메인 첫 컷 PNG(전체·머리 크롭·얼굴 2배 크롭)와 레퍼런스 열람 대조 → 차이를 다음 패스에 반영 |
| 5-6 | frame-05 미디어(안경 사진 다수) + “여기에도 머리 스타일이” · “이게 되게 괜찮아” | 머리 스타일이 핵심 특징 | 이마 덮는 소프트 오프센터 파트 검은 코일 뱅·층진 크라운 클럼프·짧은 옆/뒤 |
| 7-8 | frame-06·08 안경 쓴 남성 머리·얼굴 원 + “계속 비교해가지고 얼굴이 이렇게 될 때까지 … 똑같이 만들어” · “여기도 특징이 있을 거야 특징” | 사진마다 두드러지는 특징(둥근 안경, 좁은 눈, 두꺼운 눈썹, 풍만한 볼·둥근 턱, 넓은 코, 도톰한 입술 미소, 귀, 검은 머리)을 잡으라 | 둥근 얇은 와이어 안경(기존 `clay_pupil` 재질 재사용), 좁고 또렷한 짙은 갈색 눈, 두껍고 편안한 눈썹, 소프트 타원 얼굴, 넓고 둥근 일체형 코 sculpt, 도톰한 더스티 로즈 입술 미소, 0.94배 밀착 7층 귀, 검은 머리(#38302D·#6A5A53) |

## 2. 특징 대조 매트릭스 (레퍼런스 관찰 요약, 사진 미복사)

| 항목 | 레퍼런스 관찰 | v4b(이전) | v5f(최종 후보) |
| --- | --- | --- | --- |
| 얼굴형 | 둥글고 볼 풍만하며 소프트 턱, 앞머리 아래 세로로 긴 편 | 긴 계란형·뾰족 턱·평평한 볼·높은 이마 | HEAD_RX 0.245·RY 0.258·RZ 0.311·하관 RZ_BOT 0.882, 볼 gain +3.6%, 아래 taper 7.5%, 턱 둥글게·길이 축소(가시 비율 약 1.26→균형) |
| 헤어 | 검은 머리, 이마를 덮는 소프트 사이드파트/뱅·둥근 볼륨·층, 옆/뒤 짧음 | 이마 노출 하이 퀴프, 갈색 리본 줄무늬 | volume 16·strand 20·fringe 9·temple 1, 관찰자 왼쪽 오프센터 파트, 4개 둥근 클럼프 팁 엇갈림(A −69/72·B −47/73·C −27/72·D −15/75·좌 −124/71·−139/69)+작은 V 홈 이마 노출, 필러 pol 63, #38302D/#6A5A53, highlight 9/30=30% |
| 안경 | 얇은 둥근 메탈 와이어, 아치 브리지, 귀 위로 걸리는 템플 | 없음 | `glasses_rim_r/l`(56×10 토러스 major 0.0655·tube 0.0032, 외경 0.1374, ±0.102·EYE_Z+0.008·0.018 전방·12° wrap)+`glasses_bridge`(r 0.0030, 아치 EYE_Z+0.022)+`glasses_temple_r/l`(r 0.0030, tx 0.176..0.236·z 0.9435→0.9520 곡선, 귀 상단 훅)+`glasses_hinge_r/l`(0.0040), 전부 `clay_pupil` 재사용(새 슬롯 0) |
| 눈 | 가늘고 온화한 홍채 또렷한 눈 | 큰 둥근 쌍꺼풀 인형 눈 | sclera (0.033, 0.0095, 0.0155), iris rim 0.0175/iris 0.0150/pupil 0.0068(홍채 지름 0.035) z −0.0006, 후드 0.044×0.0105×0.0235(상단 ~15% 덮음), lower_lid 0.036×0.0090×0.0024 z −0.0198, lash 0.0014·완만 아크, highlight 0.0040, 틸트 3.0° |
| 눈썹 | 짙고 두꺼운 편·곧은~완만 아치 | 얇고 높은 아치 | BROW_RADIUS 0.0121→END 0.0090, x 0.060..0.150, arch 0.0050, base z 0.926, #3B2D26 |
| 코 | 콧대 존재·둥글고 넓은 코끝·콧방울/콧구멍 | 가늘고 작은 tube 기반 | 일체형 head sculpt(별도 파트 0): 콧대 0.0080→0.0220·폭 0.0155→0.030, 코끝 폭 0.0235·z폭 0.0205·돌출 0.0245, 콧방울 ±0.0285·폭 0.0140, 비익 홈 −0.0033@±0.042, 콧구멍 −0.0062, 돌출 계약 0.028..0.045 |
| 입·미소 | 입꼬리 오른 부드러운 미소, 도톰한 자연 장밋빛 입술 | 작은 진한 입·얇은 립 | clay_lips #E9B6A7·roughness 0.90, 윗 0.0078×0.0096·반폭 0.077, 아래 0.0104×0.0116·반폭 0.074, MOUTH_HALF 0.081·LIFT 0.0120·LIP_Z 0.806, mouth_line r 0.0015, lip_upper/lower 법선 바깥 반전(flip=True) — v5d까지 어두운 벽돌색의 원인이던 안쪽 법선 수정 |
| 귀 | 보통·머리에 가까움 | 1.08배·±0.276 과대 | 중심 ±0.264, y −0.046, z 0.902, tilt 10.5°, scale 0.94, 7층 해부 유지·양쪽 노출·귀걸이 0 |
| 피부·복장 | 밝고 따뜻한 살구빛 | 창백한 살구빛 | clay_skin #F7E0CF, 복장·셔링 칼라 48 tufts·목도리·터틀넥·파카·카메라·조명·postFX·로그 불변 |

## 3. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho/stage3/artifacts/clay_jeongho/jeongho_clay_1080p.png` (1920×1080, 467,057 B, md5 `ac4190696fb029fec6e9b9f5c5e6a741`)
- 달라진 점 3줄(v4b→v5f):
  1. 길고 뾰족한 계란형·큰 둥근 인형 눈·얇은 높은 눈썹·작은 진한 입을 **둥글고 볼 풍만한 소프트 타원 얼굴, 좁고 또렷한 짙은 갈색 눈(홍채 0.035·하이라이트 0.0040), 두껍고 편안한 눈썹, 콧대·콧방울·콧구멍·비익 홈이 읽히는 일체형 사람 코, 도톰한 더스티 로즈 입술의 온화한 미소**로 재설계했습니다.
  2. 드러난 이마 퀴프를 **관찰자 왼쪽 오프센터 파트에서 갈라지는 검은 점토 코일 뱅 4개(엇갈린 둥근 팁·작은 V 홈 이마 노출)와 층진 크라운 클럼프**로 바꾸고, **얇은 둥근 와이어 안경(림 2·아치 브리지·곡선 템플 2·힌지 비드, 기존 재질 재사용)**을 추가했으며, 큰 귀를 **0.94배·앞및 밀착(±0.264, −0.046, 7층 유지)**으로 줄였습니다.
  3. 피부 #F7E0CF·입술 #E9B6A7(법선 반전으로 렌더 색 보정)·머리 #38302D/#6A5A53로 팔레트를 다듬고, 복장·카메라·조명·postFX·로그를 유지하면서 14재질·prims 14·pbr_prims 10·임베드 노멀맵 2장·25계약 검사·`CLAY JEONGHO SMOKE OK`·`BASELINE OK (4)`를 통과했습니다.
- 레퍼런스 대조(비공개 사진 7장 열람만·저장소 미복사, 상세 [조사 문서](../research/clay-likeness-capture-2026-12-17.md)):
  - 맞는 방향: 둥근 와이어 안경, 이마 덮는 오프센터 파트 검은 뱅/소프트 헤어, 가늘고 온화한 눈·두꺼운 눈썹, 풍만한 볼·둥근 턱, 넓고 둥근 코, 입꼬리 오른 도톰한 장밋빛 입술, 작은 귀가 v5f에서 모두 읽힘. v5a→v5f 6패스 동안 매 패스 렌더를 레퍼런스와 항목별로 대조.
  - 한계(정직한 미달): 여전히 **스타일화된 클레이/비닐 인형 해석**이며 사진과 1:1 사실적 동일 인물 묘사는 아니다. 헤어는 점토 코일 클럼프(뱅 끝단은 다소 단순한 지그재그 리듬), 얼굴 비율은 레퍼런스보다 약간 넓은 인형 비율(가시 1.26), 입술은 매끈한 단색 클레이, 안경은 렌즈 없는 와이어 프레임, 정적 단일 메시(표정·안경 토글·모프 없음), 비공개 사진의 미세 피부결·점·머리카락 가닥은 의도적 미반영.
- **사용자 시각 승인 대기**: 최종 심미·유사도 판정은 사용자 몫이며 승인 전 완료 표기 금지. 같은 결과 2회 연속 반려 시 방향 전환을 사용자에게 1회 질문.

## 4. 패스 기록·실측 (worker 6패스 + 메인 최종 재실행, 2026-12-17)

| 패스 | 요지 | GLB md5 | verts / tris | height | PNG md5 |
| --- | --- | --- | --- | --- | --- |
| v4b(기준) | 이전 6차 | `17bcde561b014ef400c1160740d4444f` | 48,332 / 66,792 | 1.29734 | `f9e827dde21a02d96f6be9f837f53abc` |
| v5a | 둥근 안경·검은 머리·축소 귀·넓은 얼굴·가는 눈·도톰한 입 도입(성긴 앞머리·두꺼운 안경·졸린 눈·방울코) | `bf7a48970f8f0750d9c919c1a6bfaa21` | 50,632 / 69,544 | 1.2436 | `98b3647174fd0c09bfee1a11f18cf7d8` |
| v5b | 전폭 앞머리·아치 브리지·얇은 와이어·하이라이트(얼굴 비율 1.64 과다·눈가방·그릇 머리) | `4dc235838c2906567cc06001c172b8ec` | 56,641 / 77,236 | 1.2631 | `2453f239a2c363065d4fe5e0ad0147ae` |
| v5c | 소프트 타원 비율 1.26·층진 코일 머리·밝은 피부(흰자 과다·얇은 활 눈썹·스머크·긴 턱) | `dd46dabdf79d63f15d4d358c1d981f6a` | 56,256 / 76,416 | 1.2945 | `5d94c57a1d631cda237cd8eb65c175fe` |
| v5d | 홍채 확대·림 0.0655 매끄럽게·턱 축소·입 확대(입술 어두운 벽돌색·뱅 사선 슬래브) | `edab8d4facf95d5dc981e894baa429f1` | 57,246 / 77,884 | 1.29346 | `eb98aec6f1bf191c2da86c31572890e0` |
| v5e | 입술 법선 반전·밝아짐·눈썹/눈 개선(파스텔 입술 한 줄·뱅 미분리·좌우 흰자 넓음) | `81c775209677a9c2486b32241b2bceac` | 57,485 / 78,136 | 1.2938 | `6d167e94928de9a31a193ed272638c13` |
| **v5f(최종 후보)** | 더스티 로즈 입술 볼륨·엇갈린 둥근 뱅 클럼프/V 홈·좁아진 흰자·문서 정합 | **`5a78314921c821a47195d180238dea90`** | **57,731 / 78,500** | **1.29379** | **`ac4190696fb029fec6e9b9f5c5e6a741`** |

- 메인 최종 재실행(라운드 라벨·문서 수정 후 포함 2회):
  - `bash stage3/smoke_teaser_clay_jeongho.sh` → **`CLAY JEONGHO SMOKE OK`**
    - Blender 빌드 2회 md5 동일 `5a78314921c821a47195d180238dea90`, bytes 7,642,400, verts 57,731, tris 78,500, materials 14, images 2, textures 2, prims 14, pbr_prims 10, height 1.2938, `checks=25_all_pass`
    - 1080p 2회 렌더 md5 동일 `ac4190696fb029fec6e9b9f5c5e6a741`, `DIMS OK` 1920×1080, render_ms 138/129(회차 변동), texture_bytes 27,773,608, PNG 467,057 B
    - result 로그: `TEASER CLAY JEONGHO path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=7642400 prims=14 nodes=14 generator=Khronos glTF Blender I/O v5.3.43`, `TEASER FRAME t=0 shot=clay_jeongho_34 draws=14 center=230,202,153 corner=226,208,185`, `GLTF_PBR ... prims=14 pbr_prims=10 jpeg_images=0 textures=2`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver 확인
    - 최종 산출물 해시: `jeongho_clay.glb` 7,642,400 B·md5 `5a78314921c821a47195d180238dea90`; `build_meta.json` 51,691 B·md5 `4612bcdf5590c3fb17f82e62ad64779f`(162파트·checks 25/25 true·glb_md5 일치·height 1.29379); `README.md` 18,945 B·md5 `570414efa12992e64c2f985014cad71a`; `anim.mp4` md5 `034d756c728e6e9c9fe5f689fe7e3042`; PNG 467,057 B·md5 `ac4190696fb029fec6e9b9f5c5e6a741`
  - `cd stage3 && bash regress.sh` → **`BASELINE OK (4)`**(kit 120·gltf 48·postfx 120·texlight 24 png/mp4 same, DIFFSCENES 없음)
- 계약 25검사(최종): extensions_zero, no_root_extensions, no_section_extensions, single_buffer_embedded, images_two_embedded_png_1024, textures_two, no_skins_anims, no_cameras, no_external_uris, triangles_mode, attributes_complete, indices_present, single_mesh_named_clay_jeongho, material_slots_8_14, palette_pbr_ok, normal_texture_mapping_ok, normal_map_stats_guide, scalar_triangles, triangle_budget_80k, height_1_10_1_36, bbox_matches_mesh, composition_parts_present, v5_absences_glasses_nose_sculpt_ok, eye_layer_materials_ok, external_file_dependencies_zero. 강제: glasses 7파트·clay_pupil 재사용, 금지 토큰에서 glasses/spectacle만 제외(headband·earring·pearl·별도 nose·연지 패치·구 토러스/퍼프/캡/ridge 금지 유지), hair volume 16(14..16)·strand 20(18..24)·fringe 9(7..10)·temple 1·fur_tuft 48(42..50), highlight 9/30=30%(25..40%), eyes 14파트 재질 매핑, ears 7층×2·`clay_blush`는 ear_concha_r/l 전용, 코 일체형 돌출 0.028..0.045.
- 범위: `stage3/src/**`·baseline·기존 자산(레나 포함)·기존 씬/스모크 무변경, `smoke_teaser_clay_jeongho.sh` 패턴 무변경, 저장소 내 `*.jpg/*.jpeg/*.webp` 0건, 기존 tracked 수정 0(전부 무추적 신규 파일), 빌더 외부 파일 의존 0, 커밋·푸시 없음.

## 5. 병렬 실행 결과·조사 문서

| # | 목적 | 에이전트·모델 | 읽기/쓰기 | 결과 |
| --- | --- | --- | --- | --- |
| 1 | 웹 조사 — 스타일화 3D 캐릭터 얼굴 유사도·특징 포착 기법 | researcher(deepseek-v4.1-flash) | 읽기(브라우저 Google 검색 1회 + AI 모드 1회, 폴백 없음) | `검증됨`: 원문 대조 사실 14건·출처 6개, 미확인 분리 → `docs/research/clay-likeness-capture-2026-12-17.md`(5,307 B). 개인정보·사진 질의 0 |
| 2 | 로컬 탐색 — v5 수정 지점·고정 계약·스모크 기대값 인벤토리 | explore(hy4-flash) | 읽기 전용 | `검증됨`: 빌더/씬/스모크/README file:line 인벤토리, 금지 토큰 glasses 제거 필요·25검사 개수·14슬롯·prims 14·pbr_prims 10·스모크 고정 로그 확인. 개인 사진 미열람 |
| 3 | 구현 writer 1 — v5a→v5f 6패스 + 스모크 | worker(deepseek-v4.1-flash) | 쓰기(빌더·자산·씬 헤더) | 6패스 모두 빌드 2회·렌더 2회 md5 동일·25검사·스모크 OK. 메인이 매 패스 PNG 대조 후 다음 패스 지시 |
| 4 | 최종 스모크·Baseline·문서·reviewer | main + reviewer(hy4-flash) | reviewer 읽기 전용 | 최종 스모크·Baseline 통과, reviewer 1차 지적 2건 수정 후 재검수 `검증됨` |

- 조사 문서 요지(출처 URL·기준일·미확인 분리): Tripo 얼굴 유사도 워크플로(2026-12-14/2026-11-19)에서 정면(눈 간격·눈썹 높이·입 너비·턱 윤곽)·측면·후면 체크리스트, 동공 정렬 오버레이, 단일 변수 반복·고정 카메라, 눈·입 분리 형상, 렌더 재입력 루프; note(2023-07-12)에서 대각선 우선·옆얼굴 눈 삼각형·Z축 윤곽; CLIP STUDIO TIPS(2026-06-12)에서 정면 편중·비율; 네이버 블로그(2014-06-06/2025-02-23)에서 클레이 캐리커처 특징 목록화·얼굴 먼저. 헤어(소프트 사이드파트/뱅)·얇은 와이어 안경 수치 팁은 AI 개요·AI 모드에 원문 출처가 없어 **미확인**으로 분리(레퍼런스 사진 관찰을 우선).

## 6. reviewer 정적 검수 (opencode-go/hy4-flash, 읽기 전용)

- **1차**: 판정 `미검증`(지적 2건, 나머지 통과).
  1. **medium** — 버전/라운드 라벨 불일치: README 1행·3행, 씬 1행, 빌더 1·726·2277·2328·2330행, build_meta purpose가 `round 8/8차`인데 설계·검수 범위는 `7차`. 최소 수정: `round 7/7차`로 통일·재생성.
  2. **low** — 설계 `docs/design/teaser-clay-round7.md` 52·133행이 코일/Tuft 개수 범위를 `12..16/16..24/4..6`로 기재했으나 빌더 2126-2133행 강제값은 `14..16/18..24/7..10/42..50`. 최소 수정: 문서 범위를 빌더 강제값으로 갱신.
  - 통과 확인: 25계약 키·강제(빌더 1801-2258+2259 가드, `v5_absences_glasses_nose_sculpt_ok` 2215-2217, glasses 7파트·clay_pupil 재사용, 금지 토큰 2147-2149, hair 16/20/9/1 2128-2132, highlight 25~40% 2244, ears 7층, 코 돌출 0.028..0.045), README/build_meta v5f 파라미터·팔레트·해시 정합, 설계 §6·§8 파일 크기/해시/로그 정합, 연구 문서 출처·미확인 분리, 시각 관문 3줄·승인 대기, 비공개 사진 미복사 서술. reviewer 의심: 조사 문서 일부 행 출처 축약 표기·게이트 미실행·git/find는 메인 보고에 의존.
- **수정(메인)**: 빌더 텍스트 `round 8`/`라운드 8`/`8차 비공개` → `round 7`/`라운드 7`/`7차 비공개`(라벨만; 지오메트리·재질 무변경), README의 `비공개 사진·블롭 미사용.`을 `비공개 사진·블롭은 저장소·에셋에 포함·복사하지 않음(특징 관찰만, 빌드 입력 0).`로 명확화, 씬 헤더 1행 `round 7 / v5f`, 설계 52행(explore 당시 v4 범위 → v5b 갱신 명시)·133행(강제 14..16/18..24/7..10/42..50) 수정. 스모크 재실행으로 GLB md5 불변(`5a7831…`)·PNG md5 불변(`ac4190…`)·build_meta md5 `4612bcdf…`·README md5 `570414ef…` 확인, 설계 수치 동기화.
- **재검수(1회)**: 판정 **`검증됨`**, `resolved=[true,true]`, 근거: 빌더 1·726·2277·2328·2330행/씬 1행/README 1·3·4행/build_meta 6행이 round 7·7차로 통일(잔존 grep 0), README 문구 명확화, 설계 52·133행이 빌더 2126-2133행 강제값과 일치, 크기/해시/`render_ms 138/129`/`texture_bytes 27,773,608`가 메인 보고와 정적 일치. 새 지적 low 1건: 빌더 2125행 주석 `(v5c)`와 설계 52행 `v5b에서 갱신` 라벨 불일치(수치 자체는 일치, 기능 영향 없음) — 규칙상 1회 재검수 후 남은 지적은 재수정하지 않고 기록(코드 주석 라벨만의 경미 사항).
- 두 reviewer 호출 모두 `gate_note`: 게이트 미실행(정적 검수 전용, 메인 실행 보고만 참조). reviewer의 `검증됨`은 실행 검증을 대체하지 않으며, 실행 검증은 §4의 메인 스모크·Baseline 출력으로 판정.

## 7. 미검증·다음 행동

- 미검증(사용자 판정 전): 최종 심미·실제 인물 유사도 판정 — **사용자 시각 승인 대기**. 그 밖의 스모크·Baseline·계약 25검사·문서/코드 정합·정적 검수는 실행/근거 확인.
- 한계: §3의 시각 한계(점토 인형 해석·뱅 끝단 리듬·인형 비율 1.26·매끈 단색 입술·렌즈 없는 안경·정적 메시) + reviewer 재검수 low 1건(빌더 2125행 주석 `v5c` 라벨) + 웹 조사 중 헤어/안경 수치 미확인.
- 다음 후보(사용자 결정 후): 승인 시 ① 정호 표정 모프·안경 토글·미스터리 변형 ② 레나에 7차 특징(와이어 안경·뱅 클럼프·입술 법선 반전·코 sculpt) 이식 ③ 투샷/씬·최종 Stage 12. 반려 시 받은 주석/피드백으로 v6 패스(같은 워크트리, 문서 먼저, writer 1). 같은 결과 2회 연속 반려 시 방향 전환 1회 질문.
- 커밋·병합·푸시는 사용자 직접 — 워크트리 `feat/teaser-clay-jeongho`(기준 `1852c73`), 전부 무추적 신규 파일, tracked 수정 0.

## 8. 변경 파일

- 수정(워크트리 내 기존 신규 파일): `stage3/tools/blender/build_clay_jeongho.py`(141,470 B, v5f), `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`(4,069 B, 헤더 주석 v5f만).
- 신규 문서: `docs/design/teaser-clay-round7.md`(38,949 B→갱신), `docs/research/clay-likeness-capture-2026-12-17.md`(5,307 B), `docs/review/teaser-clay-round7-2026-12-17.md`(이 문서).
- 산출물(ignored): `stage3/artifacts/clay_jeongho/{jeongho_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`, `stage3/run/clay_jeongho_*`.
- 미변경: `stage3/src/**`, baseline, 기존 자산(레나 포함), 기존 씬/스모크, `stage3/smoke_teaser_clay_jeongho.sh`, 다른 워크트리. 비공개 사진 저장소 복사 0. 커밋·푸시 없음.
