# 티저 바디 B1 계획 — B0 자체 판정·재수정 + 복장·피부 텍스처·최종 전신 프리뷰

- 기준일: 2026-12-16
- 상태: **B1 완료·검증·검수 합격(2026-12-16, feat/teaser-body → main 머지·origin/main 푸시)** (사용자 지시: "@orchestrate 이제 니가 보고 이상한거 없는지 판단하에 재수정들어가줘 그리고 옷같은거도 입혀봐")
- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/teaser-body` (브랜치 `feat/teaser-body`, 기준 `ad74ce8` = B0 커밋)
- 관련 문서: `docs/design/teaser-body-plan.md`(B0 계획·결과), `stage3/run/teaser_body_ref/character-anatomy-spec.md` §2·§7, `teaser-plan.md` §1, `stage3/run/teaser_body_ref/leads/`(Stage 12 팔레트·복장 참고), `stage3/run/teaser_body_ref/heads/`(피부 팔레트·`enc_arr`·씬 그레이드 참고)

## 1. B0 자체 판정 (메인, 프리뷰 8컷·build_meta·코드 열람)

1. **피부 색 파이프라인 버그**: `make_skin_image`가 표시용 sRGB 값을 그대로 PNG에 저장(`lin_to_srgb` 인코딩 누락). 임베드 PNG (225,190,163) 대비 렌더 프레임 피부가 (102,74,51) 수준의 어둡고 탁한 갈색으로 출력됨 — 헤드/리드 세션의 `enc_arr`/`disp` 규약과 불일치. 128×128 그라디언트 placeholder로 해부 페인팅 없음.
2. **프리뷰 셰이딩 불일치**: clay grain 0.25·softness 0.1·어두운 배경·bloom/tonemap HDR 경로 → 헤드 세션(softness 0.50·grain 0.026·밝은 warm studio·8-bit finish) 대비 거칠고 어둡다.
3. **실루엣 각짐**: MPFB 베이스 18.3k/18.2k tris가 그대로 노출돼 어깨·팔·허벅지·손가락·발가락 윤곽이 다각형. B0 seam 계약(ring 48/52·perimeter·center·head offset)과 리그/웨이트를 지키기 위해 베이스 바디 토폴로지는 유지하고, 복장·장갑·부츠를 고해상도(서브디비전/충분한 링)로 제작해 가린다. 노출 피부는 텍스처/칼라로 관리.
4. **복장·피부 텍스처 부재**: B1 범위 그대로 진행.
5. **유지할 것**: 치수·비례(명목 1.72/1.57, 목 아래 AABB 1.4761/1.3359), 리그 104본·≤4 influence, seam 계약(translation 1.6103/1.4676, cut plane), testpose, 2회 빌드/렌더 결정론, kit-only.

## 2. B1 범위

- **베이스 바디**: 지오메트리·리그·웨이트·seam·testpose 계약 불변(스킨 텍스처·소재·UV만 교체).
- **피부 텍스처**: 512×512 임베드 PNG. 헤드 세션 팔레트와 동일한 표시 sRGB — 정호 base (0.915,0.775,0.665)/shade (0.800,0.620,0.530), 레나 base (0.945,0.805,0.710)/shade (0.845,0.655,0.565). `enc_arr`(lin_to_srgb) 인코딩(헤드 세션 규약)으로 저장해 hwaro 렌더가 의도한 표시색에 도달하게 한다. base UV 위 3D 투영 페인팅(관절·손끝·발끝 미세 색조), 결정론, 128 placeholder 폐기.
- **복장**(오리지널 절차적, 자체 제작; 외부 에셋 반입 없음. 헤드/머리/얼굴/안경/귀걸이/머리띠는 헤드 세션 범위로 제외):
  - **정호**: 올리브/차콜 파카(두께·밑단·소매·커프스·후드·지퍼 플래킷·단추 4·포켓 플랩·솔기), 양털 칼라(클러스터), 크림 니트 터틀넥 칼라, 남색 목도리(목 루프+꼬리), 5지 장갑(커프스), 짙은 팬츠(무릎 절개/솔기), 브라운 부츠(밑창·굽·끈·토우).
  - **레나**: 밝은 민트 A라인 울 코트(두께·라펠·벨트+버클·포켓·옆/등 솔기·밑단), 진주 단추 5+포켓/벨트, 크림 니트 목도리(루프+꼬리), 크림 5지 장갑, 짙은 레깅스, 갈색 털부츠(상단 털 링+클러스터·밑창·굽).
  - **팔레트**(표시 sRGB, Stage 12 leads 준수): coat_jh (0.48,0.53,0.44), coat_jh_dk (0.34,0.38,0.31), coat_jh_lining (0.68,0.58,0.40), shearling (0.99,0.91,0.78), shearling_dk (0.89,0.79,0.65), knit_cream (1.0,0.97,0.89), knit_cream_sh (0.95,0.90,0.80), scarf_navy (0.32,0.42,0.62), scarf_navy_dk (0.23,0.31,0.48), pants_jh (0.34,0.37,0.46), pants_jh_dk (0.26,0.28,0.36), glove_jh (0.32,0.34,0.42), glove_jh_dk (0.24,0.26,0.33), boot_jh (0.46,0.31,0.20), boot_jh_dk (0.30,0.20,0.13), sole (0.14,0.13,0.12), lace (0.76,0.65,0.49), zip (0.86,0.84,0.78), mint (0.61,0.87,0.76), mint_dk (0.43,0.69,0.58), mint_lt (0.74,0.94,0.86), pearl (0.99,0.975,0.94), leg_lena (0.22,0.19,0.26), leg_lena_dk (0.16,0.14,0.19), boot_lena (0.52,0.33,0.20), boot_lena_dk (0.36,0.22,0.13), fur (0.95,0.88,0.75), fur_dk (0.84,0.74,0.60), glove_lena (0.97,0.93,0.84), glove_lena_dk (0.88,0.82,0.71), silver (0.788,0.800,0.831), silver_dk (0.620,0.639,0.675).
  - **구조**: 한 GLB = 베이스 바디 + 복장(단일 메시·단일 skin 공유, 또는 동일 skin 공유 노드들). 소재 2종(피부 512 텍스처 / 복장 512 팔레트 아틀라스 16×16×32px), 임베드 PNG 2장. 모든 정점 ≤4 influence·가중치 합 1·zero-weight 0. 복장은 피부 밀착 페인트 껍질 금지(두께·볼륨·밑단/커프스 개구부·칼라/라펠/포켓/단추/벨트/솔기/털 클러스터). 장갑·부츠·팬츠/레깅스는 바디 표면 파생 셸+서브디비전 허용(장갑 5지·엄지 대립, 부츠 밑창 y=0·굽). 복장은 목 절단면 위로 올라가지 않는다: 전체 GLB AABB max.y = 목 seam y(정호 1.4761±0.0005, 레나 1.3359±0.0005), min.y=0, x 중심 ±0.002.
  - **변형**: testpose에서 복장 포함 유한·붕괴 삼각형 0·찢김/관통 없음(edge stretch max < 3.0, min area ratio > 0.05; 부위별 기록).
- **프리뷰 씬**: 1920×1080 13컷, kit-only·결정론, 헤드 세션과 같은 warm retro studio/clay 룩(clay toon bands 3 softness 0.50, wrap 0.52, grain 0.026, grainScale 10, rim 0.13; postFX aa 2, exposure 1.0, tonemap "none", bloom 0, brightness 1.02, contrast 1.03, saturation 1.05, vignette 0.03, outline width 1·threshold 0.08; 8-bit finish 경로로 128MiB 텍스처 예산 준수). 샷 13개: `jh_front, jh_threequarter, jh_side, jh_back, lena_front, lena_threequarter, lena_side, lena_back, jh_detail, lena_detail, glove_closeup, boots_detail, test_pose_pair`.
- **스모크**: 기존 `smoke_teaser_body.sh` 갱신 — 정적 검사, 빌드 2회 md5 동일·assets 일치, GLB 구조(extensions 0·uri 0·임베드 PNG 2장 512·prims≥2·materials 2·JOINTS_0/WEIGHTS_0/TEXCOORD_0/NORMAL·JOINTS_1 없음·testpose), 데몬 2회 렌더 13/13 md5 일치·13컷 distinct·1920×1080·픽셀 sanity·로그/샷 순서, 마지막 줄 `TEASER BODY OK`, python3/jq 토큰 0, 자기 네임스페이스만 정리(`run/teaser_body_smoke_*`, `artifacts/teaser_body`).
- **문서**: `stage3/assets/teaser/body/README.md`(B1 내용), `stage3/assets/teaser/body/build_meta.json`(B1), `docs/review/teaser-body-b1-2026-12-16.md`(검수 — 메인), `NOW.md`.

## 3. B1 합격 기준 (G2)

1. **피부·색**: 임베드 피부 PNG 512×512, 헤드 팔레트 일치·lin_to_srgb 인코딩, 렌더 프레임의 피부/복장 색조가 팔레트에 부합(어두운 갈색 아님; 밝은 크림/민트/네이비/올리브가 읽힘).
2. **복장 존재·커버리지**: 두 캐릭터 모두 §2 복장 파트 전부 존재(파트 목록·복장 정점/삼각형 build_meta), 누드 부위(가슴·골반·둔부) 미노출, 13컷에서 의상 실루엣·디테일 확인.
3. **계약 불변**: 명목 신장 1.72/1.57, 목 아래 AABB 1.4761/1.3359(=전체 GLB max.y), min.y=0, x 중심 0, 리그 104본, body seam 표 값 불변(ring 48/52·perimeter 0.4021/0.3701·center·offset 1.6103/1.4676), body 가중치 ≤4·합 1, 전체 가중치 ≤4·합 1, zero-weight 0.
4. **변형**: testpose 유한, 붕괴 삼각형 0, edge stretch max < 3.0·min area ratio > 0.05, 복장 관통/찢김 없음(프리뷰 `test_pose_pair` 확인).
5. **GLB 계약**: extensionsUsed/Required/객체 extensions 0·uri 0·단일 임베드 버퍼·임베드 PNG 2(512×512)·sampler 9729·non-sparse·모든 prim POSITION/NORMAL/TEXCOORD_0/JOINTS_0/WEIGHTS_0·JOINTS_1/WEIGHTS_1/TEXCOORD_1 없음·skins 1(104 joints)·animation `testpose` 1.0s·materials 2·prims ≥2.
6. **결정론**: 빌드 2회 md5 동일·assets 일치; 렌더 2회 13/13 md5 일치·13컷 distinct·1920×1080·result status=done.
7. **스모크·회귀**: `cd stage3 && bash smoke_teaser_body.sh` → exit 0·마지막 줄 `TEASER BODY OK`; 스모크 python3/jq 토큰 0; `cargo test --release` 51 passed; `git diff --check` clean; 기존 추적 파일 중 이 트랙 소유(B0 산출물·스모크·씬·빌드 스크립트) 외 수정 0; `stage3/src/**`·다른 스모크·다른 워크트리 무수정; `run/teaser_body_src`·`run/teaser_body_ref` 보존.
8. **문서**: README·build_meta·B1 계획·검수 문서 최신, 수치·md5·한계 정직(미검증 항목 명시).
9. **검수**: reviewer 1패스(지적 시 국소 수정 후 재검수 1회).

## 4. 산출물·경로

- 수정: `stage3/tools/blender/build_teaser_body.py`(필요 시 `teaser_body_common.py`, 신규 `teaser_body_outfit.py`), `stage3/assets/teaser/body/{jeongho_body.glb,lena_body.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_body_scene.js`, `stage3/smoke_teaser_body.sh`
- 신규: `docs/design/teaser-body-b1-plan.md`, `docs/review/teaser-body-b1-2026-12-16.md`
- ignored: `stage3/run/teaser_body_build/`, `stage3/run/teaser_body_smoke_*`, `stage3/artifacts/teaser_body/`
- 금지: `stage3/src/**`, 기존 추적 자산·씬·스모크(이 트랙 소유 외), `Cargo.lock`, 다른 워크트리, 커밋·푸시.

## 5. 위험·한계 (예상)

- 실제 헤드 GLB 조립 렌더는 여전히 헤드 세션 범위(미검증). 머리띠·귀걸이·안경 제외.
- 절차적 클레이 근사: 천 물리·주름 시뮬레이션 없음, 단일 testpose 프레임, LBS 관절 한계.
- 렌더 텍스처 예산(128MiB): 8-bit finish 경로 고정(bloom 0·tonemap none)로 회피; 실패 시 텍스처 축소·근거 기록.
## 6. 실행 결과 (2026-12-16, 메인 재검증)

- 상태: **B1 완료·검증** — feat/teaser-body (B0 커밋 `ad74ce8` 기준). 실제 헤드 GLB 조립은 여전히 헤드 세션 범위(미검증).
- 구현 경로: worker(opencode-go/deepseek-v4.1-flash) 1차 코드 작성 → 메인이 빌드 오류 수정 지시 → 2차 빌드 성공·씬 작성 → 메인이 B1 스모크(13컷) 갱신·실행 → 메인 시각 검수에서 결함 발견 → 3차 시각 수정(어깨 구멍·평판 챙·칼라/후드·부츠/팬츠 레이어·실선·커프스·배경 구체·마블링) → 4차 마감(어깨·부츠) → 워커가 마지막 편집을 미검증으로 남겨, 메인이 `build_coat_profile` 요크(측정 상한·밴드 축소·상단 목 칼라 감쇠·containment 범위)를 직접 수정하고 재빌드·스모크·13프레임 재검수.
- 최종 산출물:
  - `stage3/assets/teaser/body/jeongho_body.glb`: 3,681,680 B, md5 `499e21407feb177ebfb76efb23c65631`, tris 101,368, verts 52,169 (복장 34파트 42,023v/83,020t).
  - `stage3/assets/teaser/body/lena_body.glb`: 3,634,876 B, md5 `7f516708f633ede57015832f00d19d58`, tris 99,868, verts 51,408 (복장 31파트 41,333v/81,664t).
  - `stage3/assets/teaser/body/{build_meta.json,README.md}`, `stage3/tools/blender/{build_teaser_body.py,teaser_body_outfit.py}`, `stage3/scenes/teaser_body_scene.js`, `stage3/smoke_teaser_body.sh`.
- 복장 목록(최종): 정호 — 파카(요크·안감·밑단·플래킷·지퍼·단추4·토글2·포켓2·스냅·솔기·후드), 양털 칼라 밴드+퍼프 30, 크림 니트 터틀넥 2밴드, 남색 목도리(루프2·매듭·꼬리·프린지), 5지 장갑(셸+커프스), 팬츠(부츠 안으로 들어감), 갈색 부츠(토 박스·굽·밑창·커프스·혀·끈), 숄더 캡. 레나 — 민트 A라인 코트(요크·안감·밑단·앞여밈·라펠2·칼라 밴드·솔기), 벨트+버클(실버·진주), 진주 단추 5+포켓 단추2, 포켓2, 크림 니트 목도리(루프2·매듭·꼬리·프린지), 5지 장갑, 레깅스(부츠 안으로 들어감), 갈색 털부츠(토 박스·굽·밑창·털 링+퍼프 20), 숄더 캡. 색·lin_to_srgb 팔레트는 `build_meta.json.b1`·README와 일치.
- 피부·소재: 피부 512×512 PNG(정호 md5 `90b1747a635710a58eaad8690fcf5869` / 레나 `9371fcc7327b99e3af9b7f0c5089ba01`, 헤드 세션 표시 팔레트·enc_arr 인코딩·3D 투영 페인팅), 복장 팔레트 아틀라스 512×512(16×16×32px, md5 `13ef55e8fb74933d6044c832d5ae8aac`), 임베드 PNG 2장/GLB, 소재 2종, prim 2개.
- GLB 계약 실측: extensionsUsed/Required/객체 extensions 0, uri 0, 단일 임베드 버퍼, sampler 9729, non-sparse, 모든 prim POSITION/NORMAL/TEXCOORD_0/JOINTS_0/WEIGHTS_0, JOINTS_1/WEIGHTS_1/TEXCOORD_1 없음, skins 1(104 joints), animations [`testpose`] 1.0 s, build_meta `ok: true`(체크 87/87, 실패 0). 가중치 최대 4·합 [1.0,1.0]·zero 0(전 정점).
- 계약 불변 실측: 정호 seam 1.4761 m/perimeter 0.4021/ring 48/offset 1.6103/명목 1.72; 레나 seam 1.33589 m/perimeter 0.3701/ring 52/offset 1.46761/명목 1.57. GLB bounds max.y 1.4761/1.33589(=seam), min.y 0, x 중심 0, 정면 +Z.
- 변형 실측(testpose, 복장 포함 전체): 정호 유한=true·edge stretch max 2.6247(<3.0)·min area ratio 0.1466(>0.05)·붕괴 삼각형 0·edges 103,603; 레나 유한=true·2.3876·0.0829·0·edges 102,083. 최소 면적비는 정호 팔꿈치 안쪽, 레나 leggings 무릎 굽힘.
- 프리뷰 13컷: `jh_front, jh_threequarter, jh_side, jh_back, lena_front, lena_threequarter, lena_side, lena_back, jh_detail, lena_detail, glove_closeup, boots_detail, test_pose_pair` — `stage3/artifacts/teaser_body/frame_0000..0012.png` 1920×1080, 2회 렌더 13/13 PNG md5 일치·13컷 distinct·픽셀 sanity 13/13·result status=done. 씬은 kit-only(`hw.tri`/`hw.reset`/raw ops 0)·`Math.random`/`Date.now`/`new Date` 0, clay toon(softness 0.50·grain 0.026) + postFX(aa 2·outline·bloom 0·tonemap none 8-bit 경로), warm studio 배경.
- 실행(메인): `cd stage3 && bash smoke_teaser_body.sh` → `TEASER BODY OK`, wall_s=22·render_wall_s=5 (render_wall 4~5·wall 21~22 회차 변동), 빌드 2회 md5 동일·assets 일치; `cargo test --release` → 51 passed; `git diff --check` exit 0; 스모크 python3/jq 토큰 0; `stage3/src/**`·다른 스모크·다른 워크트리 무수정.
- 메인 시각 검수(13프레임 직접 열람): B0 결함(피부 색 인코딩·과한 grain·각진 실루엣) 해소. 1~4차 수정으로 어깨·겨드랑이 배경 비침 0, 목 둘레 평판/뾰족 어깨 없음, 누드 부위 미노출, 손목 피부 노출 0, 떠 있는 실선 0, 부츠 토 박스 매끄러움, 배경 노란 구체 제거 확인. 남은 한계: 어깨 요크가 넓고 구조적인 편(각지게 보일 수 있음), 후드·양털 칼라·칼라 밴드·소매 이음새·부츠 앞코는 단순화된 절차적 클레이 조형, 레나 뒷목 스카프 루프가 두툼한 캡슐처럼 보임.
- 미검증·한계: 실제 헤드 GLB와의 조립·목 맞춤 렌더 미실시(계약 수치만, 레나 스케일 0.108745 vs 0.10876·정호 ring 50 vs 48 문서화 유지), 머리띠·귀걸이·안경 제외, 천·주름 물리 시뮬레이션 없음, 단일 testpose 프레임만 검증, 13프레임 최종 품질 판정은 사용자 대기.
- 검수: reviewer(opencode-go/hy4-flash) 1차 `검증됨`·지적 4건(전부 low: 검수 문서 누락·스모크 시간 하드코딩·미사용 대입·README 한계 누락) → 메인 국소 수정 → 2차 재검수 4/4 해소·신규 0. 기록 `docs/review/teaser-body-b1-2026-12-16.md`.
