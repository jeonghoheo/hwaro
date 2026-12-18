# 검수 — 레나 클레이 흉상 POC 6차 (2026-12-17)

- 대상: `feat/teaser-clay-round4` 델타(기준 main `1852c73`, 4·5차 미커밋 위 6차 반영분 포함) — `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, 재생성 자산 3파일, 6차 설계·조사 문서
- 기간: 2026-12-17. 검수 범위: 6차 델타(4·5차 산출물은 6차로 대체).
- 방법: researcher 2 + explore 1 병렬 조사·진단 → worker 2패스(v1→v2, Code Mode) → 메인 스모크·Baseline 재실행 → reviewer 정적 검수(읽기 전용·게이트 미실행).

## 1. 사용자 피드백 대응 (헥스 주석 `1797518360699-16b03f3134a78f1e78d0d5e148c3fbbc`)

| # | 피드백 | 반영(v2 최종) | 근거 |
| --- | --- | --- | --- |
| 1 | 머리카락이 "나뉘는 거 하나도 없고 그냥 다 뭉탱이" — 다른 사람들 머리 표현 참고 | 5차 닫힌 캡+겹친 락+묻힌 가닥을 어두운 속캡(clay_hair_deep #A95534) 위 66파트 4층 위계로 재구축: 3로브 정수리 클럼프 8(가르마 x≈−0.04 틈 ~0.0095~0.0132)·3로브 긴 락 16(groove 0.26~0.32·±0.006 레이어)·2로브 중간 락 8(groove 0.21)·안쪽 deep 속락 5·앞옆 4·표면 리브 16(~72% 노출)·헤어라인 가닥 4·잔머리 4 | `build_clay_rena.py` hair 블록; `build_meta.json` parts(hair 66, deep 6); README; PNG |
| 2 | 귀가 "귀 같지도 않고 그냥 흙 같은 하나 붙여놓은 것 같아" | 해부 구조 7파트/쪽: base·helix rim(0.0054→0.0040)·antihelix(0.0036→0.0030)·concha 단일 clay_blush 오목(0.0028×0.0105×0.0135)·tragus(0.0052)·lobe(0.0105)·pearl(0.0122) | `build_clay_rena.py` ear 블록; `required_part_groups.ears`; README; PNG |
| 3 | 코가 "내린 데" 모양 — 다른 사람들 것 참조 | 가는 막대+구슬을 쐐기 loft 콧대(w 0.0045→0.0135·p 0.0012→0.0105·t^1.6) + −8° 코끝(0.0160×0.0128×0.0108) + 양끝 매몰 괄호 콧방울(0.0060→0.0052) + 밑면 columella 5파트로 재구성, 분홍점 없음 | `build_clay_rena.py` nose 블록; `required_part_groups.nose`; README; PNG |
| 4 | 다른 아티스트·스킬 참고(재사용) | 머리 조사 문서 T1~T10·출처 12건, 귀·코 조사 문서 구조·기법·미확인 분리, explore 로컬 진단 | `docs/research/clay-hair-ear-nose-refs-2026-12-17.md`, `docs/research/clay-ear-nose-refs-2026-12-17.md` |
| 5 | "@orchestrate ... 병렬로 계획해서 실행" | researcher 2 + explore 1 병렬 → worker 1 순차 2패스(v1→v2) → 메인 검증 | 설계 §2·§3-D |

## 2. 시각 작업 관문(필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 629,353 B, md5 `056d6abdc588a613fa106437a8a3d21d`)
- 달라진 점 3줄:
  1. 머리: 어두운 속캡(clay_hair_deep #A95534) + 3로브 정수리 클럼프 8개(가르마 x≈−0.04 틈 ~0.01) + 3로브 긴 락 16개(홈 0.26~0.32·±0.006 레이어) + 2로브 중간 락 8개 + 안쪽 속락 5개 + 앞옆 레이어 4개 + 표면 리브 16개 + 헤어라인 가닥 4개 + 잔머리 4개로 재구축해 가르마·클럼프 분할·가닥 홈/리브·어두운 속층이 보임.
  2. 귀: helix rim·antihelix·concha(단일 clay_blush 오목)·tragus·lobe·진주 귀걸이의 해부 구조 7파트/쪽으로 재설계함.
  3. 코: 미간→코끝 쐐기 loft 콧대·위로 선 −8° 코끝·양 끝 매몰된 괄호형 콧방울·밑면(columella) 5파트로 재구성했고 분홍점·처짐을 없앰.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 3. 실행 명령·실측(메인 재실행)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - 빌드 2회 md5 동일 `09b8987401ba197ce4546401ae912a00`, bytes 7,356,928, verts 50,556·tris 69,792·materials 14·images/textures 2/2·height 1.2217, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `056d6abdc588a613fa106437a8a3d21d`, `DIMS OK`, render_ms 201/185, encode_ms 170, texture_bytes 27,773,608, anim.mp4 52,673 B·md5 `8b3c761a4b96241596503e2051f2e678`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=14 pbr_prims=8`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (기존 4씬 동일)
- 산출물 md5/bytes: GLB 7,356,928 B·`09b89874…`, build_meta 47,229 B·`768bed4e…`, README 15,402 B·`5e3d95f0…`, PNG 629,353 B·`056d6abd…`, anim.mp4 52,673 B·`8b3c761a…`.
- 파트 112(머리 66·귀 7/쪽·코 5), 팔레트 14색, `clay_hair_deep` 파트 = hair_cap + hair_inner_01..05, bbox Blender min (−0.371,−0.27394,0)·max (0.371,0.34507,1.22166).
- 엔진 `stage3/src/**` 수정 0, `git diff --check` clean, 참조 사진 저장소 복사 0. scene 헤더 주석만 round 6 v2, smoke 스크립트는 `prims=14 pbr_prims=8` 패턴·ok 메시지 2줄 변경.

## 4. reviewer 정적 검수

- 1차(Code Mode reviewer, `opencode-go/hy4-flash`, 읽기 전용·게이트 미실행): **`검증됨`** — 합격 기준 5항목(6차 문서·시각 관문·14재질/14prim/8pbr 계약·parts 112/헤어 66/귀 7·쪽/코 5/팔레트 14색·build_meta/README 실측 일치·스모크 diff 2줄·scene 헤더 주석만·엔진 `stage3/src` 변경 0·옛 이름/수치 잔재 0·research 2문서 출처/기준일/미확인·참조사진 미복사) 모두 통과, **지적(finding) 0건**.
- reviewer 한계(명시): 게이트 미실행·read/grep 정적 대조만 수행 — GLB/build_meta/README/PNG/anim.mp4 md5 재계산과 2회 빌드/렌더 동일성은 reviewer 권한 밖이며 메인 스모크 출력(§3)으로 확인. v1 수치(114파트·헤어 68·tris 69,568 등)는 v1 로그 기반 역사 기록으로 6차 판정에 영향 없음. 지적이 없어 재검수는 생략(자동 수정 0건).
