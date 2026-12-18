# 검수 — 레나 클레이 흉상 POC 5차 (2026-12-17)

- 대상: `feat/teaser-clay-round4` 델타(기준 main `1852c73`, 4차 미커밋 위 5차 반영분 포함) — `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, 재생성 자산 3파일, 설계 문서
- 기간: 2026-12-17. 검수 범위: 5차 델타(4차 산출물은 5차로 대체).
- 방법: 메인 스모크·Baseline 재실행 + worker 4패스(Code Mode, v2는 구문 오류로 미검증 보고 후 v3에서 복구) + reviewer 정적 검수(읽기 전용).

## 1. 사용자 피드백 대응

| # | 피드백 | 반영(v4 최종) | 근거 |
| --- | --- | --- | --- |
| 1 | 진짜 레나 사진들을 참고했어야지(구리빛 곱슬 보브 소녀만 아님) | 클레이/펠트 인형 기준 폐기, 실사 7장(private/couple-photos-2026-12-15, 열람 전용·미복사) 특징 기준으로 재설계. 확정 질문 응답: 7장 실사 기준 | 설계 §2; `build_clay_rena.py` purpose/meta·README |
| 2 | 피부도 레나는 더 밝아 | clay_skin #F4D2BA→#F8E4D8 | `PALETTE_HEX`·meta `palette_hex` |
| 3 | 머리카락이 얼굴과 완전히 하나인 것 같음 → 머리카락 느낌 제대로 | 보브 셸·프린지·part_crown 삭제 → 가르마 홈·10 클럼프 로브 캡(헤어라인 52/76/84/126°) + 매끄러운 웨이브 락 생성기(hair_wave_lock, 접선+radial S-웨이브) 14 바깥·5 안쪽·4 앞옆 레이어·가닥 14+캡 가닥 4 = 헤어 42파트. 얼굴과 분리된 헤어라인·결 | `build_clay_rena.py` hair 블록; `build_meta.json` parts(헤어 42) |
| 4 | 레나는 단발이 아니다, 지금 것은 아줌마 같아 | 어깨·가슴 아래까지 내려오는 긴 머리(z_end 0.44~0.58) 구릿빛 #D97C4B, 좌우 대칭 레이어드 물결 락·앞옆 레이어 | `build_clay_rena.py` hair_long_00..13/inner/side/strand; PNG |
| 5 | 레나 얼굴은 좀 더 어린 느낌 | HEAD_C.z 0.868, RZ 0.290, RZ_BOT 0.60(짧은 턱 z≈0.694), 하관 20% taper·볼 +0.06, 뜬 세이지/헤이즐 눈(#8C9A6A/#4E5638)·가는 눈썹(#98604C), 밝은 피부 | `build_clay_rena.py` HEAD 상수·eye/brow 블록 |
| 6 | 연지곤지 없음 | `blush_r/l` 파트·"blush" 그룹 삭제, clay_blush #ECC8BE는 속귀 소형(0.20×0.28×0.68)만 | parts 79(blush 없음), `required_part_groups`에서 blush 제거 |
| 7 | 코 모양 이상·코 분홍색 점 제거 | `nose_tip_blush` 삭제; 좁은 콧대 튜브·큰 구형 코끝 → 얼굴에 묻힌 납작 타원체 콧대(돌출 ~0.0036)+작은 타원체 코끝(0.0165×0.0115×0.0125, 돌출 ~0.0125)+작은 콧방울 | `build_clay_rena.py` nose 블록 |
| 8 | 입술 형태 개선(4차 연계) | clay_lips #E8AEA2, 윗/아랫입술 대칭 ±0.064/±0.061, 입 선 ±0.056(r 0.0009→0.0006) | `build_clay_rena.py` lips 블록 |

## 2. 시각 작업 관문(필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 633,587 B, md5 `ed7d0fed64bb0fc2683b672a7ec66ae6`)
- 달라진 점 3줄:
  1. 실제 레나 실사 7장 기준으로 피부를 밝은 흰 톤(#F8E4D8)으로 올리고 연지곤지·코 분홍점을 제거했으며, 짧은 턱·통통한 볼·뜬 세이지/헤이즐 눈·가는 아치 눈썹·작고 단정한 코·밝은 로즈 입술로 어린 얼굴을 재구성함.
  2. 보브 셸·프린지·헤어밴드풍 띠를 없애고 가르마 클럼프 캡 + 좌우 대칭 긴 물결 락 14개·안쪽 락 5개·앞옆 레이어 4개·가닥 릿지 18개로 어깨·가슴 아래까지 내려오는 구릿빛 긴 머리(#D97C4B)를 만들어 머리카락이 얼굴과 분리되고 결·볼륨이 보이게 함.
  3. 귀를 작고 자연스럽게(r 0.033) 줄여 양쪽 진주 귀걸이와 함께 보이게 하고, 과대 돌출 코·막대 콧대·어두운 입술을 정리함.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 3. 실행 명령·실측(메인 재실행)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - 빌드 2회 md5 동일 `0c79a5ab990a6f962bdf209580b85786`, bytes 6,693,064, verts 34,076·tris 47,208·materials 13·images/textures 2/2·height 1.1797, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `ed7d0fed64bb0fc2683b672a7ec66ae6`, `DIMS OK`, render_ms 133/124(최신 스모크; 직전 132/122 — 회차 변동), texture_bytes 27,773,608, anim.mp4 52,253 B·md5 `eb8934ded5066e8fae356b062c81ed7f`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=13 pbr_prims=7`, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)`(기존 4씬 동일)
- 산출물 md5/bytes: GLB 6,693,064 B·`0c79a5ab…`, build_meta 33,174 B·`f3d5c14f…`, README 13,985 B·`d344f56e…`, PNG 633,587 B·`ed7d0fed…`, anim.mp4 52,253 B·`eb8934de…`.
- 엔진 `stage3/src/**` 수정 0, `git diff --check` clean, reference 사진 저장소 복사 0. scene 헤더 주석만 round 5 v4, smoke 스크립트는 4차 `prims=13` 1줄 외 변경 없음.

## 4. reviewer 정적 검수

- 1차(Code Mode reviewer, `opencode-go/hy4-flash`, 읽기 전용·게이트 미실행): **`검증됨`** — 8항목 반영·계약 코드·수치/산출물 정적 대조·scene/smoke 최소 diff·엔진 변경 0·레퍼런스 미복사 통과. low 2건: ① 생성 메타·주석 잔여 문구(build_clay_rena.py의 "lower 14% taper"·"clump lobes <=0.015" vs 실제 20%·0.017) ② 이 검수 문서 §4 자리표시. md5 재계산·render_ms 2회차·2회 빌드 동일성은 reviewer 권한 밖으로 미확인(게이트 미실행 명시).
- 수정: 메인이 builder 문자열만 6곳 수정(14%→20%, ≤0.015→≤0.017, round 5 v2→v4, frame lock→side layer locks) 후 `bash stage3/smoke_teaser_clay_rena.sh` 재실행 → `CLAY RENA SMOKE OK`(GLB md5 `0c79a5ab…`·PNG md5 `ed7d0fed…` 불변, build_meta md5 `64bbd8fe…`→`f3d5c14f…`, 33,174 B).
- 2차(최종 확인, reviewer `opencode-go/hy4-flash`, 읽기 전용·게이트 미실행): **`검증됨`** — builder·build_meta·README 문자열 6곳 수정 반영(14%/0.015/round 5 v2/frame lock 잔재 0, 20%·0.017·v4 일치), 두 문서 수치·시각 관문 유지, high/medium 모순 없음. 남은 low 1건(§4 포인터 미채움)은 본 기록으로 해소. reviewer는 게이트를 실행하지 않아 md5 실제 값·2회 빌드/렌더 동일성은 메인 스모크 출력으로 확인(§3).
