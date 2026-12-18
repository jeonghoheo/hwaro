# 티저 클레이 캐릭터 6차 — 정호 클레이 흉상 2차 (v4b: hex 주석 피드백 반영) (2026-12-17)

- 상태: **v4b 구현·스모크·Baseline 통과 — 사용자 시각 승인 대기.** (승인 전 완료 표기 금지)
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho` (브랜치 `feat/teaser-clay-jeongho`, 기준 `main` `1852c73`; 5차 v3 결과물 위에 증분 수정. 작업 중 별도 정리 세션으로 main은 `f883676`으로 전진 — 병합은 사용자 몫)
- 관련: [5차 설계](teaser-clay-round5.md), [5차 검수](../review/teaser-clay-round5-2026-12-17.md), [6차 검수](../review/teaser-clay-round6-2026-12-17.md), [조사·재사용 가이드](../research/clay-character-modeling-reference-2026-12-17.md), 빌더 `stage3/tools/blender/build_clay_jeongho.py`, 씬 `stage3/scenes/teaser_clay_jeongho_scene.js`, 스모크 `stage3/smoke_teaser_clay_jeongho.sh`
- 주석 원본: hex-annotate `1797518480089-2e59eba30d547269ca551d7bb5c8b569`(OpenCode Dev, 0:38, 2026-12-17) — `contact-sheet.webp`·`frames/frame-01.png`·`frames/frame-02.png`·`summary.md`를 변경 전에 확인했다. 개인 사진·blob은 저장소로 복사하지 않는다.

## 1. 주석 피드백 해석 (이미지 마크 + 음성)

| # | 마크/음성(ASR) | 해석 | v4/v4b 반영 |
| --- | --- | --- | --- |
| 1 | frame-01 두 볼의 원형 패치에 빨간 원 + “이거 이런 연지 같은 거는 왜 있는 거? 이런 거 지워주고” | 볼 연지(원형 블러시 패치) 제거 | `blush_r/l` 파트 삭제. 얼굴 원형 색 패치 0. `clay_blush`는 `ear_concha_r/l`(속귀)에만 최소 사용. |
| 2-1 | frame-02 콧대 세로선 mark ① + “이런 거 지워주고 … 코도 모양이 사람 코가 맞아 뭐 이런 식으로 내지 않아” | 콧대 swept tube(선) 제거, 사람 코로 재설계 | `nose_bridge`·`nose`·`nose_wing_r/l` 별도 파트 제거. **head 단일 메시(92×56) 표면의 `nose_sculpt(x,z)` 필드**로 콧대 경사·코끝·콧방울·미세 오목을 일체형으로. 별도 튜브·구슬 없음. |
| 2-2 | frame-02 코끝 circle ② + “코에 빨간색 건 뭐야 점 같은 거 이건 없애주고” | 코끝 빨간 점 제거 | `nose_tip_blush` 삭제. 코끝 색 점 없음. |
| 2-3 | (0:15–0:22) “귀 부분도 이거 무슨 떡 같은 거 하나 붙여놓은 것 같아 귀 좀 더 잘 표현해줘” | 떡 붙은 귀 → 귀 구조 표현 | 귀 7층 해부: 바닥 판 + **헬릭스 C 림** + 대이각 + 이각(crus) + concha 오목(`clay_blush`) + 이주(tragus) + 귓불(lobe). v4b에서 중심 (±0.276, −0.036, 0.902)·1.08배·13°로 앞·밖 확대 → **양쪽 귀가 3/4 뷰에서 보임**. |
| 2-4 | (0:15–0:26) “머리카락도 그냥 무슨 모자를 씌우는 것 같고 질감이 이상해 덩어리 하나 씌운 것 같아” | 모자/헬멧·덩어리 헤어 → 점토 코일 헤어 | 캡+ridge 폐기. 숨은 얇은 두피 베이스(오프셋 0.005~0.008) + **분리된 점토 코일** 볼륨 13 + 표면 코일 20(35% `clay_hair_highlight`) + 프린지 5 + 왼 템플 1. v4b에서 귀 위·관자에 가늘게 떠 있던 코일 끝을 정리(귀 위 pol 75~77에서 두툼하게 마감, temple 병합)하고 정수리 오른쪽 크레스트를 +0.005~0.006 올려 비대칭 실루엣 강화. |
| 2-5 | frame-02 갈색 칼라 circle ③ + “목도리도 뭔가 이거 뭔지 모르겠어 이 갈색 이 모양” | 갈색 양털 칼라 정체불명 | 도넛 토러스+큰 퍼프 폐기. **열린 앞깃 셔링 칼라**: C 밴드 + 앞 라펠 2개 + 어깨 플리스 2 + 양털 tuft. v4b에서 라펠을 더 넓고 평평하게(width_r 0.050·thick 0.023) 하고 tuft를 작고 촘촘하게(48개, r 0.015~0.021, 40~55% 매립, 스태거 다열) 바꿔 보송한 양털 라펠로 읽히게. 네이비 목도리는 얇은 루프 2겹+슬림 꼬리+프린지 4로 구분. |
| 유지 | 사용자가 언급하지 않은 좋은 요소 | 유지 | 짙은 갈색 눈·완만한 아치 눈썹·다문 미소·따뜻한 팔레트·올리브 파카·분리 set-in 소매·플래킷·단추 3·지퍼 풀·크림 터틀넥 2겹·3/4 웜 스튜디오 1080p 원컷·클레이/조명 파라미터·로그 유지. |

## 2. 참고 이미지 분석 (사용자 제공 클레이/비닐 인형 레퍼런스 6장, 저장소 미복사)

이번 패스에서 6장 전체를 열람했다(2026-12-16 22:23 첨부 blobs, 개인 워크스페이스 전용). 상세 분석은 [조사·재사용 가이드](../research/clay-character-modeling-reference-2026-12-17.md) §4에 남겼다. 요지: **“매끈한 캡이 아니라 분리된 코일·락의 층과 흐름, 단순하지만 읽히는 실루엣”**.

- **ref_4 (비닐/디자이너 토이 남성)**: 빗질되어 위·옆으로 넘어간 두툼한 코일 락 여러 개가 층·골을 만들고, 큰 라운드 귀가 머리에 자연스럽게 붙으며, 재킷 위 셔링 칼라 라펠 두 개가 앞으로 열려 즉시 칼라로 읽힘. 얼굴 색 패치는 거의 은은한 그라데이션 수준.
- **ref_5 (점토 소년)**: 두툼한 점토 코일 다발이 겹치며 틈·끝 taper가 보이고, 매트 클레이 표면·큰 부드러운 귀·두꺼운 옷 볼륨이 특징.
- **ref_6 (점토/울 인형 여성)**: 코일 로제트 클러스터가 분리된 덩어리 층을 이루고, 니트 터틀넥·가디건이 두께·짜임으로 읽힘.
- **적용 원칙**: ① 헤어는 락 단위의 분리·겹침·taper·흐름이 실루엣을 만들게. ② 귀는 림·오목·귓불의 위계 + 양쪽 노출. ③ 코는 얼굴 표면의 부드러운 sculpt field로(별도 튜브·구슬·점 금지). ④ 색 점 패치 제거, 형태·음영으로 얼굴을 읽힘. ⑤ 칼라는 열린 라펠·두께·보송한 tuft, 목도리는 루프·꼬리로 역할 분리. 레퍼런스 캐릭터를 복제하지 않고 오리지널 정호로 해석.

## 3. 최종 설계·구현(v4b)

기존 계약(GLB 확장 0·단일 임베드 buffer·임베드 PNG 1024² 2장 normalTexture 전용·skins/anims/cameras 0·TRIANGLES/POSITION/NORMAL/TEXCOORD_0/indices·단일 메시 `clay_jeongho`·재질 14슬롯·고정 팔레트/PBR/노멀맵 매핑·자체 계약 25검사·2회 빌드 md5·2회 렌더 1080p md5·BASELINE OK (4)·외부 파일 의존 0·외부 python3 0)을 유지했다. 정점 48,332·삼각형 66,792(`triangle_budget_80k` 이내)·146파트·높이 1.2973.

| 항목 | 최종 반영(v4b) |
| --- | --- |
| 연지·코끝 점 | `blush_r/l`·`nose_tip_blush` 파트/코드 삭제. `clay_blush` #EDBFA8은 `ear_concha_r/l` 두 곳에만 사용. 계약: `v4_absences_and_nose_sculpt_ok`(forbidden_tokens로 blush_·nose·nose_bridge·nose_wing·nose_tip_blush 등 부재, `blush_only_concha`(clay_blush 파트가 ear_concha_r/l만), 통합 코 돌출 0.028~0.045 `nose_sculpt_ok` 검사). |
| 코(일체형 sculpt) | `head_mesh` 92×56 단일 메시. `nose_sculpt(x,z)`: 콧대는 눈썹 사이(폭 0.012·돌출 0.004)에서 코끝(폭 0.028·돌출 0.022)으로 완만히 솟고, 코끝 가우시안(0.026), 양 콧방울(±0.019·돌출 0.0125), 콧방울 사이/아래 미세 오목(−0.0046/−0.0030), 인중 얕은 홈(−0.0018). `head_map_dir`·`head_surface_point` 모두 같은 필드를 사용. 별도 nose·nose_bridge·nose_wing 파트 없음. |
| 귀(해부 레이어, 양쪽 노출) | 귀 중심 (±0.276, −0.036, 0.902)·1.08배 확대·13° 뒤·밖 회전. ① 귀 바닥 판(머리 옆면에 안쪽 매립) ② 헬릭스 C 림 swept tube(r 0.0094→0.0064) ③ 대이각(r 0.0068→0.0046) ④ 이각 crus(r 0.0054→0.0038) ⑤ concha 얇은 `clay_blush` 타원 ⑥ 이주 tragus ⑦ 귓불 lobe. 양쪽 귀 3/4 뷰 노출, 귀걸이 없음. |
| 헤어(점토 코일 레이어) | `clay_hair_black` #5E4E4A + `clay_hair_highlight` #947B73. ㉠ 숨은 얇은 두피 베이스(`hair_scalp`, 오프셋 0.005~0.008, 피부 노출 방지용; 실루엣 기여 없음) ㉡ 볼륨 코일 13개(`hair_coil_vol_00..12`, swept_lock width 0.036~0.042·thick 0.028~0.038·radial 10·sample 8·end taper 0.34/0.32): 정면 왼쪽 파트→오른쪽 콤마/스웁트 3+왼 템플 1, 정수리 좌→우·뒤 대각선 4(오른쪽 크레스트가 v4b에서 +0.005~0.006 높음), 사이드·뒤·뒷목 5(귀 위 pol 75~77에서 두툼하게 마감) ㉢ 표면 코일 20개(`hair_coil_strand_00..19`, width 0.022~0.028·thick 0.018~0.021·radial 8, 7개=35% 하이라이트): 락 위 오프셋 0.050~0.070로 겹침·골·흐름·말린 끝 ㉣ 프린지 코일 5개(`hair_coil_fringe_00..04`: 오른쪽으로 쓸리는 겹침·다른 길이·눈썹 위 말린 끝, 그중 fringe_02 하이라이트) + 왼 템플 코일 1개(`hair_coil_temple_l`, 헤어 매스에 병합). 얇은 ridge 0개. 귀/이마 클리어런스 확보. |
| 양털 칼라(셔링) | `clay_fur_brown` #9B7856. 도넛 토러스·큰 소시지 퍼프 없음. ① 뒤·어깨 C 밴드(`shear_collar_band`, 열린 링 swept ribbon) ② 앞 라펠 2개(`shear_lapel_r/l`, width_r 0.050·thick_r 0.023·x 중심 ±0.118→±0.094·아래 끝 z≈0.436, 안쪽으로 열림) ③ 어깨 플리스 2개(`shoulder_fleece_r/l`) ④ 작은 양털 tuft 48개(`fur_tuft_00..47`, r 0.015~0.021·납작 로브·40~55% 매립·스태거 다열: 밴드+어깨+라펠) ⑤ 계약 `shear_collar_*∃` + `fur_puff_*/fur_collar_band 부재`. |
| 목도리·터틀넥·파카 | `clay_scarf_navy` #394870 — 얇은 루프 2겹(upper major 0.146 minor 0.026 z 0.603, lower major 0.162 minor 0.030 z 0.576) + 슬림 꼬리(width_r 0.036) + 프린지 4가닥. `clay_knit_cream` #F1E6CE 2겹 터틀넥 롤(outer major 0.116 minor 0.038 z 0.648, inner major 0.100 minor 0.027 z 0.676). `clay_parka_olive` #5F6F5A — 슬림 몸통(가슴 최대 Rx 0.246·밑단 0.236)·분리 set-in 소매(중심 최대 0.318·반지름 0.084·겹침 0.008~0.012)·플래킷·단추 3(`clay_button` #C19A5F)·지퍼 풀. 레이어(안→밖): 목 피부→크림 터틀넥→남색 목도리→브라운 셔링 칼라→올리브 파카. |
| 재질·노멀맵 | 14슬롯: `clay_skin` #F7DCC6, `clay_blush` #EDBFA8, `clay_brow_mouth` #33241E, `clay_lips` #C9836E, `clay_hair_black` #5E4E4A, `clay_hair_highlight` #947B73, `clay_parka_olive` #5F6F5A, `clay_fur_brown` #9B7856, `clay_knit_cream` #F1E6CE, `clay_scarf_navy` #394870, `clay_button` #C19A5F, `clay_sclera` #F8F0E4, `clay_iris_brown` #765238, `clay_pupil` #1D1715(`iris_rim_r/l`은 이 재질로 합침). 임베드 PNG 1024² 2장: `clay_normal`→skin·blush·brow_mouth·button(4), `fiber_normal`→hair_black·hair_highlight·parka·fur·knit·scarf(6). **pbr_prims=10**, prims=14. roughness 0.84~0.94, metallic 0, Specular IOR 0.5. |
| 씬·계약 | 씬 카메라·조명·클레이·postFX·로그(`TEASER CLAY JEONGHO`/`TEASER FRAME t=0 shot=clay_jeongho_34`) 유지, v4 헤더 주석 갱신. 자체 계약 25검사(존재+부재+수 범위, `len(checks)==25` assert): `composition_parts_present`(`ears_anatomy`·`hair_scalp_base`·`hair_coil_volume/surface/fringe` 개수 범위·`hair_highlight`·`shear_collar` 그룹: 밴드·라펠·어깨·tuft 48), `v4_absences_and_nose_sculpt_ok`(forbidden_tokens: headband·glasses·spectacle·earring·pearl·hair_tip·nose·blush_·fur_puff·fur_collar_band·hair_cap·hair_fringe·hair_sweep·hair_part_·hair_strand_ 부재 + `blush_only_concha` + `nose_sculpt_ok`), `eye_layer_materials_ok`(눈 레이어 재질·hair_highlight 비율 0.25~0.40·ear concha), `palette_pbr_ok`, `normal_texture_mapping_ok` 등. |

### 3-A. 패스 기록

- **v4 (최초)**: 주석 5건 반영 구현. 스모크 통과(132파트·64,048 tris·GLB md5 `cf3a3ebfd98c9944f1302f9e5f8065fd`·PNG md5 `dc084454165a72d2c997b4701e1ea3b3`). 메인 PNG 열람: 연지·코끝 점·콧대 선 제거, 일체형 코 sculpt, 코일 헤어 층, 열린 셔링 라펠 확인. 다만 ① 왼쪽 귀가 안 보임(귀가 뒤로 매립) ② 오른쪽 귀 위·왼 관자에 가는 코일 끝이 안테나처럼 뜸 ③ 라펠 터프트가 공 목걸이처럼 보임.
- **v4b (최종)**: 귀 중심 (±0.276, −0.036, 0.902)·1.08배·13°로 앞·밖 확대(양쪽 귀 노출), 귀 위·관자 코일 끝 정리·정수리 오른쪽 크레스트 +0.005~0.006, 라펠 width_r 0.050·thick_r 0.023 + tuft 48개(r 0.015~0.021·40~55% 매립·다열). 146파트·66,792 tris·높이 1.29734. 메인 재열람: 양쪽 귀·코일 층·비대칭 헤어·보송한 셔링 라펠·네이비 목도리 구분 확인.

## 4. 병렬 실행 계획·결과

| # | 목적 | 수단 | 에이전트 | 읽기/쓰기 | 산출물 | 결과 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 웹 조사 — 점토/비닐 3D 캐릭터 기법(헤어 클럼프·컬·프로파일, 귀 해부, sculpt/remesh, fur tufts, headless bpy) | code | researcher(deepseek-v4.1-flash) | 읽기(웹) | 반환 JSON → `docs/research/clay-character-modeling-reference-2026-12-17.md` | 완료: Blender 5.3 Manual·StackExchange·Wikipedia 등 확인 출처 10+·미확인 분리 |
| 2 | 로컬 탐색 — 빌더 인벤토리 + Blender 5.3.0 headless 가용성 프로브 | code | explore(hy4-flash) | 읽기 전용 | 반환 JSON → 조사 문서 §3 | 완료: curve/metaball/remesh/subsurf/GN/bmesh 동작, Hair Curves 메시 변환 실패, 빌더 헬퍼 line 인용 |
| 3 | v4/v4b 구현 — 주석 5건 반영·빌드·스모크 | code | worker(deepseek-v4.1-flash, writer 1) | 쓰기 | 빌더·자산·씬/스모크 | 완료: v4→v4b 2패스, 스모크·Baseline 통과 |
| 4 | 메인 — PNG 전체·머리/칼라 크롭 열람, 스모크·Baseline 재실행, 조사·설계·검수 문서, reviewer | main | — | 쓰기 | 문서·NOW.md | 완료(검수 문서 참조) |

- 조사 문서: [clay-character-modeling-reference-2026-12-17.md](../research/clay-character-modeling-reference-2026-12-17.md) — 웹 사실(출처 URL·기준일·미확인 분리), 로컬 headless 프로브 표, 레퍼런스 6장 분석, v4/v4b 적용, 다음 캐릭터용 체크리스트·레시피·업그레이드 후보.

## 5. 시각 작업 관문·실측 (메인 재실행, 2026-12-17)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho/stage3/artifacts/clay_jeongho/jeongho_clay_1080p.png` (1920×1080, 487,533 B, md5 `f9e827dde21a02d96f6be9f837f53abc`)
- 달라진 점 3줄(v3→v4b):
  1. 볼 연지 원형 패치와 코끝 빨간 점이 사라지고, 콧대 swept tube 선·별도 코 구슬/콧방울 파트가 없어지며 **head 단일 메시 표면의 일체형 사람 코 sculpt**(콧대 경사·코끝·콧방울·미세 오목)로 바뀌었습니다.
  2. 귀가 떡 하나에서 **헬릭스 C 림·대이각·이각·concha·이주·귓불의 7층 해부**로 바뀌고 앞·밖 확대로 양쪽 귀가 보이며, 헤어는 캡+ridge에서 **숨은 얇은 두피 베이스+분리된 점토 코일(볼륨 13·표면 20·프린지/템플 6)+이중 톤·비대칭 크레스트**로 재구성됐습니다.
  3. 갈색 도넛 칼라+큰 퍼프가 **열린 앞깃 셔링 칼라(C 밴드+라펠 2+어깨 플리스 2+작은 tuft 48)** 로 바뀌고, 네이비 목도리는 얇은 루프+슬림 꼬리+프린지로 정리되어 칼라·목도리·파카·터틀넥 레이어가 구분됩니다.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.
- 실측:
  - `bash stage3/smoke_teaser_clay_jeongho.sh` → **`CLAY JEONGHO SMOKE OK`**
    - Blender 빌드 2회 md5 동일 `17bcde561b014ef400c1160740d4444f`, bytes 7,271,352, verts 48,332·tris 66,792, materials 14·images/textures 2/2·pbr_prims 10·height 1.2973, `checks=25_all_pass`
    - 1080p 2회 렌더 md5 동일 `f9e827dde21a02d96f6be9f837f53abc`, `DIMS OK` 1920×1080, render_ms 138/132(최종 재실행 217/203 — 회차 변동), texture_bytes 27,773,608, PNG 487,533 B
    - result 로그: `TEASER CLAY JEONGHO path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=7271352 prims=14 nodes=14 generator=Khronos glTF Blender I/O v5.3.43`, `TEASER FRAME t=0 shot=clay_jeongho_34 draws=14 center=235,205,155 corner=226,208,185`, `GLTF_PBR ... prims=14 pbr_prims=10 jpeg_images=0 textures=2`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver 확인
    - 산출물 해시: `jeongho_clay.glb` 7,271,352 B·md5 `17bcde561b014ef400c1160740d4444f`; `build_meta.json` 41,181 B·md5 `2065e22a0c03d1118508e3814a5a317b`(146 parts, checks 25 all true); `README.md` 13,373 B·md5 `b4bc34c494822b5b9f5d4077f481e1a0`; `anim.mp4` 34,317 B·md5 `92c7ff3b654dc31ea8a12ae8b5437086`; PNG 487,533 B·md5 `f9e827dde21a02d96f6be9f837f53abc`
    - bbox Blender X ±0.4020·Y −0.2884..0.3182·Z 0..1.2973; glTF Y-up X ±0.4020·Y 0..1.2973·Z −0.3182..0.2884
  - `cd stage3 && bash regress.sh` → **`BASELINE OK (4)`** (kit 120·gltf 48·postfx 120·texlight 24 png/mp4 same, DIFFSCENES 없음)
  - 엔진 `stage3/src/**`·baseline·기존 자산·기존 씬/스모크 수정 0(신규/기존 신규 무추적 파일만), 레퍼런스 이미지 저장소 복사 0, 빌더 외부 파일 의존 0.
  - reviewer 정적 검수: [6차 검수](../review/teaser-clay-round6-2026-12-17.md) 참조.

## 6. 변경 파일

- 수정(워크트리 내 기존 신규 파일): `stage3/tools/blender/build_clay_jeongho.py`(111,340 B, v4/v4b), `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`(2,965 B, v4 헤더 주석). `stage3/smoke_teaser_clay_jeongho.sh`는 패턴 변경 없음(9,202 B).
- 신규 문서: `docs/design/teaser-clay-round6.md`, `docs/research/clay-character-modeling-reference-2026-12-17.md`, `docs/review/teaser-clay-round6-2026-12-17.md`. `docs/design/teaser-clay-round5.md` 상단에 6차 안내 1줄 추가.
- 산출물(ignored): `stage3/artifacts/clay_jeongho/{jeongho_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`, `stage3/run/clay_jeongho_*`.
- 미변경: `stage3/src/**`, 기존 baseline·기존 자산(레나 포함)·기존 씬/스모크, 다른 워크트리. 커밋·푸시 없음.
