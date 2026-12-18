> 2026-12-17: 이 문서는 5차 POC 기록이며 최신 상태는 `docs/design/teaser-clay-rena-round6.md`를 본다. 5차는 사용자 헥스 주석 피드백으로 6차에 대체됐다.
# 티저 클레이 캐릭터 5차 — 레나 클레이 흉상 POC 5차 (2026-12-17)

- 상태: **5차 v4 구현·스모크 통과 — 사용자 시각 승인 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4` (브랜치 `feat/teaser-clay-round4`, 기준 `main` `1852c73`; 4차 미커밋 변경 위에 5차 반영 — 4차는 5차로 대체)
- 관련: [4차 설계](teaser-clay-rena-round4.md), [5차 검수](../review/teaser-clay-rena-round5-2026-12-17.md), `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 사용자 피드백 (2026-12-17, 채팅)

- 원문: "레나라는 사람 진짜 사진들을 참고를 했어야지 구리빛 곱슬 보브 소녀 이거만 참고하는게 아니라. 그리고 피부도 레나는 더 밝아. 또한 머리카락이 얼굴하고 완전히 하나인것같이 표현되었는데 머리카락 느낌을 제대로 살려줘. 머리스타일도 실제 레나의 머리스타일과는 달라 레나는 단발이 아니야 지금 니가만든거는 아줌마같아. 레나 얼굴은 좀더 어린느낌이야. 연지곤지 이런것도 없고 코모양도 너무 이상해. 또한 코에 분홍색 점같은것도 없애줘."
- 확정(질문 도구 응답): ① 레나 참조 = 커플 실사 사진 7장(private, 열람 전용) 기준 ② 머리 = 긴 웨이브 내린 머리.
- 4차 잘못: 2026-12-16 22:23 첨부된 클레이/펠트 스타일 레퍼런스 6장 중 구리빛 곱슬 보브 인형(`pasted-image-4.png`)을 "레나 사진"으로 해석한 것이 오류였다. 5차에서 보브 인형 기준은 폐기.

## 2. 실제 레나 참조 분석 (저장소 미복사·열람 전용)

- 참조: `~/.local/share/opencode/files/references/hwaro-teaser/private/couple-photos-2026-12-15/private_couple_01..07.jpg` (7장, 개인 워크스페이스 전용; 저장소 복사·텍스처/메시 원본 사용 금지, 느슨한 얼굴 특징·표정 큐로만 사용).
- **피부**: 밝고 흰 편(현재 클레이보다 훨씬 밝음).
- **머리**: 구릿빛 붉은(copper-red/ginger) 길고 물결지는 머리 — 어깨·가슴 아래까지 내려오며 자연스러운 굵은 웨이브와 컬, 옆 가르마, 얼굴 옆으로 흐르는 레이어. 단발(보브)이 아니다.
- **얼굴**: 20대의 어린 타원형 얼굴, 통통한 볼, 짧고 부드러운 턱.
- **눈·눈썹**: 크고 또렷한 세이지/그린·헤이즐 눈(뜬 눈), 가늘고 자연스러운 아치형 적갈색 눈썹.
- **코**: 작고 단정한 사람 코 — 낮은 콧대·작은 둥근 코끝·작은 콧방울. 분홍 점 없음.
- **입술**: 부드러운 자연 로즈빛 입술, 옅은 미소. 연지곤지 같은 진한 볼 점/원형 블러시 없음.
- **귀**: 자연 크기 귀, 작은 진주 귀걸이.

## 3. 5차 최종 반영 (v4)

| 항목 | 4차 v3 | 5차 v4 최종 |
| --- | --- | --- |
| 피부·연지곤지 | clay_skin #F4D2BA(warm tan), `blush_r/l` 원형 블러시, `nose_tip_blush` 분홍점 | clay_skin **#F8E4D8**(밝고 하얀 피부), `blush_r/l`·`nose_tip_blush` **삭제**; clay_blush #ECC8BE는 속귀 전용(작게: scale 0.20×0.28×0.68, center ±0.255, -0.044, EAR_Z+0.001) |
| 얼굴형 | HEAD_C.z=0.915, RZ 0.285, RZ_BOT 0.72, 하관 17% taper·볼 +3.5% | **HEAD_C=(0,0,0.868)**, RX 0.255·RY 0.264·RZ 0.290·**RZ_BOT 0.60**(짧고 둥근 턱 z≈0.694), 하관 20% taper·볼 +0.06. 파생 z: 눈 0.882·코 0.826·입 0.770·귀 0.850. 목 보임 ~0.08로 짧아져 어린 인상 |
| 눈 | 반쯤 감긴 가로 아몬드 + upper_lid 덮개, 짙은 에메랄드 홍채 | **뜬 눈**(upper_lid 삭제, 3° 틸트): sclera 0.046×0.0105×0.0295, iris_rim #4E5638 0.0285×0.0046×0.0265, iris **#8C9A6A**(차분한 세이지·헤이즐) 0.0238×0.0040×0.0220, pupil 0.0105×0.0028×0.0115, eye_hi 0.0050×0.0016×0.0056, upper_lash r 0.0028→0.0038 |
| 눈썹 | 낮고 두꺼운 진한 갈색(r 0.0118→0.0088) | 가늘고 부드러운 아치 적갈색(clay_brow_mouth #98604C, r 0.0064→0.0044, bx=±(0.045+0.098u), bz=EYE_Z+0.046+0.0055·sin(πu)^1.1+0.0015u) |
| 코 | 좁은 콧대 튜브(r 0.0088→0.0132)+큰 구형 코끝(r 0.024)+콧방울+분홍점 | **납작한 타원체 콧대**(scale 0.0078×0.0044×0.027, z=NOSE_Z+0.028, rot 6°, 얼굴에 묻힘 돌출 ~0.0036) + 작은 타원체 코끝(scale 0.0165×0.0115×0.0125, 돌출 ~0.0125) + 작은 콧방울(r 0.0075, ±0.0115). 분홍점 없음 |
| 입술 | #D47A66, 어두운 입 선(r 0.0020), ±0.08 넓음 | clay_lips **#E8AEA2**, 윗입술 ±0.064(0.0086×0.0104)·아랫입술 ±0.061(0.0120×0.0136)·얇은 입 선 ±0.056(r 0.0009→0.0006, 상승 0.0035u²)로 밝고 대칭적인 옅은 미소 |
| 귀·진주 | r 0.048 scale 0.54×0.84×1.00로 크게 돌출, 진주 r 0.022 | **r 0.033** scale 0.40×0.62×0.95, center ±0.250, -0.030, EAR_Z; 속귀 r 0.0075; 진주 r 0.015, ±0.250, -0.034, EAR_Z-0.050 |
| 헤어 | 보브 셸(HAIR_C/HAIR_R)+프린지 2+part_crown+락 9+가닥 25 (얼굴과 한 덩어리) | **긴 웨이브 내린 머리(헤어 42파트)** — ① `hair_cap` 1: 두피 1.075배(112 az×32 ring), 가르마 x≈-0.04 홈 -0.005 + 10개 클럼프 로브(≤0.017), 매끄러운 헤어라인(앞 52°·관자 76°·옆 84°·뒤 126°, 경계 -0.004) ② `hair_long_00..13` 14개 좌우 대칭 바깥 물결 락(phi 14..86/94..166°, z_end 0.44~0.58 레이어드, 0.050~0.060×0.030~0.038, 접선 웨이브 0.028~0.040·radial S-웨이브 0.012~0.020, swirl ±10~16°) ③ `hair_inner_01..05` 5개 안쪽 락(대칭 phi 36/63/90/117/144°) ④ `hair_side_r/l01·02` 4개 앞옆 레이어 락(귀 뒤/바깥 라우팅, 캡→카울 가장자리 z 0.528/0.548) ⑤ `hair_strand_00..13` 14개 반쯤 묻힌 가닥 릿지(r 0.0052) + `hair_strand_cap_00..03` 4개 캡 위 가닥(r 0.0040). 머리색 **#D97C4B**. 앞머리·헤어밴드·보브 셸·part_crown 없음 |
| 재질·계약 | 13슬롯·prims 13·pbr 7·PNG 2·checks 25 | 동일 유지(clay_lips normal 없음, clay_blush는 속귀 전용). `smoke_teaser_clay_rena.sh`의 4차 `prims=13` 패턴 유지(추가 변경 없음). scene은 헤더 주석만 round 5 v4 |

### 3-A. 패스 기록 (worker 구현 → 메인 시각 확인)

- **v1**: 보브 셸 방식을 버리고 긴 머리(두피 캡+긴 락 20+안쪽 6+잔머리 2+가닥 18)로 첫 개편, 피부·연지곤지·코·입술·눈·귀 신규. 스모크 통과했으나 머리가 곧은 실오리처럼 서 있고 정수리 캡 이음·관자놀이 검은 덩어리·큰 귀·긴 하관·막대 코·어두운 입술이 남아 v2 지시.
- **v2**: 웨이브 락 확대·귀/코/입술/얼굴 상수 조정 중 정수리 part 클럼프 편집 오류로 중간 상태(미검증 보고) — 레더 리본 꺾임·검은 띠·비대칭 잔머리·메타 미갱신 확인 후 v3 지시.
- **v3**: `hair_wave_lock`(타원 단면·r_out/w 프레임·n=28) 신규로 락 전면 교체, part 클럼프 삭제→캡 홈·클럼프로 흡수, 납작 타원체 콧대·타원체 코끝, 로즈 입술 #E8AEA2 대칭, 귀 r 0.033·진주 0.015, 메타/README 실제 수치 일치. 스모크·검증됨. 다만 정수리 캡이 헬멧처럼 매끄럽고 웨이브 실루엣·가닥 결이 약하며 비대칭 잔머리가 떠 보임 → v4 지시.
- **v4(최종)**: 바깥 락 14개 좌우 거울 대칭(radial S-웨이브 추가, amp 0.028~0.040), 비대칭 잔머리 삭제→대칭 앞옆 레이어 4개(귀 뒤/바깥), 캡 112 az·32 ring·10 클럼프 로브(≤0.017)·PCHIP 매끄러운 헤어라인, 가닥 14+캡 가닥 4, clay_blush #ECC8BE·속귀 축소. 스모크·검증됨(79파트, tris 47,208). reviewer 1차 low 2건(생성 메타 잔여 문구 14%→20%·≤0.015→≤0.017, 검수 §4 자리표시)은 메인이 문자열만 수정·재스모크(GLB 0c79a5ab…·PNG ed7d0fed… 불변, build_meta md5 f3d5c14f…).

## 4. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 633,587 B, md5 `ed7d0fed64bb0fc2683b672a7ec66ae6`)
- 달라진 점 3줄:
  1. 실제 레나 실사 7장 기준으로 피부를 밝은 흰 톤(#F8E4D8)으로 올리고 연지곤지·코 분홍점을 제거했으며, 짧은 턱·통통한 볼·뜬 세이지/헤이즐 눈·가는 아치 눈썹·작고 단정한 코·밝은 로즈 입술로 어린 얼굴을 재구성함.
  2. 보브 셸·프린지·헤어밴드풍 띠를 없애고 가르마 클럼프 캡 + 좌우 대칭 긴 물결 락 14개·안쪽 락 5개·앞옆 레이어 4개·가닥 릿지 18개로 어깨·가슴 아래까지 내려오는 구릿빛 긴 머리(#D97C4B)를 만들어 머리카락이 얼굴과 분리되고 결·볼륨이 보이게 함.
  3. 귀를 작고 자연스럽게(r 0.033) 줄여 양쪽 진주 귀걸이와 함께 보이게 하고, 과대 돌출 코·막대 콧대·어두운 입술을 정리함.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다. 같은 결과 2회 연속 반려 시 3차 수정 전 방향 전환을 사용자에게 1회 묻는다(현재 라운드 5는 첫 응답 대기).

## 5. 계약·검증 실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - Blender 빌드 2회 md5 동일 `0c79a5ab990a6f962bdf209580b85786`, bytes 6,693,064, verts 34,076·tris 47,208·materials 13·images/textures 2/2·height(glTF Y) 1.1797, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `ed7d0fed64bb0fc2683b672a7ec66ae6`, `DIMS OK` 1920×1080, render_ms 133/124(최신 스모크; 직전 132/122 — 회차 변동), texture_bytes 27,773,608, anim.mp4 52,253 B·md5 `eb8934ded5066e8fae356b062c81ed7f`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=13 pbr_prims=7`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (기존 4씬 동일)
- 산출물: `rena_clay.glb` 6,693,064 B·md5 `0c79a5ab…`; `build_meta.json` 33,174 B·md5 `f3d5c14f…`·scale "bust height 1.180 units"; `README.md` 13,985 B·md5 `d344f56e…`; PNG 633,587 B·md5 `ed7d0fed…`; 79파트(헤어 42)·팔레트 13색, bbox Blender X ±0.371·Y -0.27208..0.33992·Z 0..1.17966
- 엔진 `stage3/src/**`·baseline·기존 자산 수정 0, 레퍼런스 사진 저장소 복사 0(`git ls-files` private/couple 0), `git diff --check` clean, `stage3/smoke_teaser_clay_rena.sh` diff는 4차의 `prims=13` 1줄뿐.
- reviewer 정적 검수: [5차 검수](../review/teaser-clay-rena-round5-2026-12-17.md) §4 참조.

## 6. 변경 파일

- 수정: `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`(헤더 주석), `stage3/smoke_teaser_clay_rena.sh`(4차 prims=13 패턴 유지), `stage3/assets/teaser/clay/{README.md,build_meta.json,rena_clay.glb}`, `docs/design/teaser-clay-round3.md`(4차 대체 안내), `docs/design/teaser-clay-rena-round4.md`(5차 대체 안내 1줄).
- 신규: `docs/design/teaser-clay-rena-round5.md`, `docs/review/teaser-clay-rena-round5-2026-12-17.md`.
- 산출물(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`.
- 미변경: `stage3/src/**`, 기존 baseline, 기존 자산, 정호/다른 씬, 참조 사진(저장소 밖).
