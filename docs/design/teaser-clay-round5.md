> 2026-12-17: 이 문서는 5차(v3) 기록이며, 6차 hex 주석 피드백 반영(v4/v4b)이 [teaser-clay-round6.md](teaser-clay-round6.md)에 이어진다.
# 티저 클레이 캐릭터 5차 — 정호 클레이 흉상 POC (2026-12-17)

- 상태: **v3 구현·스모크·Baseline 통과 — 사용자 시각 승인 대기.** (승인 전 완료 표기 금지)
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho` (브랜치 `feat/teaser-clay-jeongho`, 기준 `main` `1852c73`)
- 관련: [3차 설계](teaser-clay-round3.md), [티저 기획](teaser-plan.md) §1·§3, `stage3/tools/blender/build_clay_jeongho.py`, `stage3/assets/teaser/clay/jeongho/{jeongho_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_jeongho_scene.js`, `stage3/smoke_teaser_clay_jeongho.sh`, [5차 검수](../review/teaser-clay-round5-2026-12-17.md)
- 참고: 레나 4차(별도 워크트리 `teaser-clay-round4`, 미커밋)의 `build_clay_rena.py` 아키텍처(analytic 프리미티브·단일 메시·임베드 노멀맵 2장·자체 계약 25검사·2회 빌드 md5·1080p 2회 렌더 md5)를 패턴으로만 읽고, 정호 전용 빌더를 새로 작성했다. 레나 파일은 수정·복사하지 않았다.

## 1. 목표·범위

- **목표**: 사용자(허정호)를 모티프로 한 **오리지널 클레이/비닐 인형 스타일 정호 흉상 POC 1차(v3 최종)** 를 만들어 hwaro 1080p 3/4 원컷 PNG로 렌더한다. 레나 클레이 흉상과 같은 스튜디오·조명·클레이 셰이딩 계열의 짝이 되는 정호 흉상을 확보한다.
- **범위**: 정호 클레이 흉상 정적 단일 메시 1개(`clay_jeongho`, 111파트), 임베드 노멀맵 2장, 14 재질 슬롯, 렌더 씬 1개, 스모크 1개, 자산 메타·README. 엔진(`stage3/src/**`)·baseline·기존 자산·기존 스모크·레나 파일 수정 0.
- **비범위(다음 후보)**: 표정 변형(눈·입·눈썹 파츠/모프), 안경 착용 미스터리 버전(기본은 안경 없음 — 티저 바이블 “평소 안경 안 씀”), 전신·리그·모션, 투샷/배경/씬, 최종 Stage 12 티저.
- **레퍼런스 사용 원칙**: 비공개 커플 사진(개인 워크스페이스 보관, 저장소 미복사)은 **느슨한 특징·표정 단서로만 열람**했고 형상·텍스처 소스로 복제하지 않는다. 클레이/펠트 인형 레퍼런스 6장(2026-12-16 22:23 첨부, 저장소 미복사)은 재질·스타일 방향만 참고했다. 이미지 파일을 저장소·에셋에 넣지 않았고 빌더는 외부 파일 의존 0이다.
- **단서(비공개 사진 01~04 열람 요약, 머리·표정만)**: 짧은 검은 머리 — 정수리 볼륨과 옆으로 쓸어내린 프린지(콤마/사이드 스웁트), 관자·뒷목은 짧게 정리, 귀가 보임. 둥글고 부드러운 볼·턱, 따뜻한 미소(입을 다문 잔잔한 미소), 짙은 눈썹·짙은 갈색 눈, 둥근 은테 안경은 사진에서 자주 착용하나 티저 바이블상 기본은 안경 없음.

## 2. 최종 설계 (v3 실제값)

레나 4차와 동일한 1 unit≈1 m 흉상 관례·Blender Z-up/정면 -Y → glTF Y-up/정면 +Z를 유지한다. 흉상 전체 높이 1.3396 unit(허용 1.10~1.36), 바닥 절단면 z=0. 파트 111개·정점 41,147·삼각형 56,152·재질 14슬롯·prims 14·pbr_prims 10.

| 항목 | 최종 반영(v3) |
| --- | --- |
| 얼굴형·목 | `HEAD_LIFT=0.040`, `HEAD_C=(0,0,0.925)`, `HEAD_RX=0.262`·`HEAD_RY=0.258`·`HEAD_RZ=0.292`, `HEAD_RZ_BOT=0.76`. `head_taper=(1-0.12\,lower)(1-0.045\,top)(1+0.04\,cheek)` — 하관 taper 12%(레나 17%보다 덜 좁아진 부드러운 남성 턱), 볼 +4%, 상부 4.5% 축소. `head_depth` 아래 3.5% 얕아짐, 앞턱 0.016 전진. 목 프로파일 반지름 0.093~0.098·scale y 0.94로 약간 두껍게. |
| 눈·눈썹 | 짙은 갈색 눈·온화한 뜬 눈매. `EYE_Z=0.893+LIFT`, ex ±0.106, 바깥쪽 2.5° 상승 틸트. 흰자 (0.043, 0.011, 0.027) `clay_sclera`; 홍채 림 (0.0255, 0.0045, 0.0235)·홍채 (0.0205, 0.0040, 0.0190) `clay_iris_brown` #765238·동공 (0.0098, 0.0030, 0.0110) `clay_pupil` #1D1715·왼위쪽 작은 흰 하이라이트 (0.0046, 0.0016, 0.0052, `clay_sclera` 재사용). `iris_rim_r/l` 파트는 형상·이름 유지, 재질을 `clay_pupil`로 합침(14슬롯 한도 유지). flush 피부 위 눈꺼풀 덮개 `upper_lid` (0.042, 0.0105, 0.014) local z 0.0210(아주 약간만 덮어 미소짓는 듯하면서 뜬 눈 유지). 위 속눈썹/아이라인 `upper_lash` 반지름 0.0034→0.0040 `clay_brow_mouth` #33241E. 눈썹은 바깥 끝이 더 짧고 가는 완만한 아치 swept tube: `bx=side*(0.048+0.112u)`, `bz=0.955+LIFT+0.006\sin(\pi u)+0.004u`, 반지름 0.0120→0.0086, 표면-0.003. |
| 코 | 눈 사이에서 시작하는 콧대 swept tube 7점(`bz=NOSE_Z+0.078-0.069u`, 표면-(0.0010+0.0045u), 반지름 0.0096→0.0142), 둥근 코끝 ellipsoid r 0.0255 scale (1.0, 0.88, 0.80) 표면-0.010, 콧방울 2개(r 0.013, ±0.0160, 표면-0.007), 옅고 작은 코끝 블러시(r 0.012, scale 0.9/0.20/0.65, `clay_blush`). |
| 입·볼 | 입꼬리 상승 0.011u²의 입을 다문 온화한 미소. `clay_lips` #C9836E 윗입술(반폭 0.074, 0.0066×0.0086, 컵틱스 보우)·아랫입술(반폭 0.070, 0.0092×0.0114), `mouth_line` 반폭 0.076·r 0.0024→0.0018 `clay_brow_mouth`. 볼 블러시 `clay_blush` #EDBFA8 — `r=0.035`, scale (1.0, 0.15, 0.78), 중심 (±0.170, 0.808+LIFT), 피부와 대비 낮춘 넓은 납작 타원. |
| 귀 | 앞쪽으로 꺼낸 귀 2개(r 0.050, center (±0.278, -0.050, 0.865+LIFT), scale 0.52×0.82×1.00) + 속귀(r 0.014, scale 0.30×0.42×0.95) `clay_blush`. 귀걸이 없음. |
| 헤어 | **짧은 따뜻한 다크 차콜 숏 사이드 스웁트** — `clay_hair_black` #473D42 + `clay_hair_highlight` #665860(하이라이트 가닥 8개·스웁트 락 1개에만). ① 밀착 비대칭 가변 헤어라인 캡 셸 `HAIR_C=(0,0.040,1.001)`·`HAIR_R=(0.260,0.258,0.278)`: 정면 이마선 ~62~66°, 가르마 쪽(az -100~-115°) 53~55°로 더 올려 이마 삼각형 여백 노출, 관자·귀 위 ~89~93° 정지(귀 노출), 뒷목 ~127° 테이퍼, 흐름 사인파 요철 0.010+0.005·양의 클리어런스·내부 림. ② 정면 왼쪽 사이드 파트(x≈-0.075, z≈1.160)에서 이마를 가로질러 오른쪽(+x)으로 쓸려 내려가는 **큰 콤마 프린지**(시작 0.5배 얇게, 중간 볼록 offset 최대 ≈0.056, width 0.062, thick 0.040, 끝 x≈+0.225 z≈1.020 눈썹 위 정지·가늘게 말리는 taper). ③ 그 위·뒤에 겹친 둘째 스웁트 락(x≈0.03 z≈1.150 offset 0.052 → x≈0.10 z≈1.118 offset 0.056 → x≈0.155 z≈1.085 offset 0.048, width 0.050, thick 0.034). ④ 파트에서 왼쪽으로 짧은 템플 프린지(x≈-0.075 z≈1.160 → x≈-0.218 z≈1.040, offset 0.028~0.040, width 0.044, thick 0.030)와 두 프린지가 갈라지는 V 여백. ⑤ 파트 라인 릿지 `hair_part_crown` + 크라운 파트 필러 `hair_part_fill`(`hair_crown_fill_r`). ⑥ 비대칭 대각선 스웁트 볼륨 락 4개(`hair_sweep_0..3`, offset 0.022~0.046; 왼쪽은 낮게 눌리고 오른쪽·뒤로 갈수록 솟는 크레스트, `hair_sweep_0`만 `clay_hair_highlight`). ⑦ 사이드 2·백 3·크라운 필러 1 볼륨 락. ⑧ 귀 바로 앞 아주 가는 flush 구레나룻 2개(width 0.014, thick 0.009, z 0.995→0.930, offset 0.008~0.010). ⑨ 뒷목·옆면 짧은 테이퍼 락 5개(offset 0.006~0.010로 납작하게 붙고 끝이 얇음). ⑩ 가닥 릿지 26개: 대각선 결 11개(굵은 `clay_hair_highlight` 8개 반지름 0.0100→0.0060·offset +0.0068, black 3개 0.0090→0.0056·offset +0.0060) + 관자·뒷목 세로결 15개(black, 0.0090→0.0056·offset +0.0060). 긴 보브 셸·끝 컬(`hair_tip`)·안경·머리띠·귀걸이 없음. |
| 복장(흉상) | ① **딥 올리브 파카** `clay_parka_olive` #5F6F5A — 슬림 몸통 lathe(`PARKA_PROFILE` 가슴 최대 Rx 0.246, 밑단 0.236, `PARKA_SY=0.62`, 어깨 위로 감소) + 몸통과 분리되어 바깥으로 선 set-in 소매 2개(`ARM_PROFILE` 중심 x 최대 0.318, 반지름 최대 0.084, 몸통 겹침 0.008~0.012로 틈 없음, 바닥 평면 절단 z=0) + 앞 플래킷 swept lock strip(width 0.022, thick 0.012) + 단추 3개(z 0.400/0.310/0.220, ellipsoid r 0.024 `clay_button` #C19A5F) + 지퍼 풀(z 0.505). ② **브라운 양털 칼라** `clay_fur_brown` #92704F — 밴드 토러스(major 0.190, minor 0.050, z 0.532, scale 1.06/0.97/0.92) + 앞 라펠 패드 2개(r 0.056, ±0.075, 0.512) + 플리스 퍼프 10개(r 0.033, z≈0.566). ③ **크림 니트 터틀넥** `clay_knit_cream` #F1E6CE — 2겹 롤(outer major 0.116 minor 0.038 z 0.648, inner major 0.100 minor 0.027 z 0.676, scale 1.0/0.95/0.96). ④ **네이비 목도리** `clay_scarf_navy` #394870 — 루프 2겹(upper major 0.150 minor 0.032 z 0.604, lower major 0.166 minor 0.038 z 0.574) + 오른쪽 가슴으로 떨어지는 납작한 꼬리(width 0.050, thick 0.016) + 끝 프린지 4가닥(r 0.0065→0.0045, `parka_front_y` 표면 추종). 레이어 순서(안→밖): 목 피부 → 크림 터틀넥 → 남색 목도리 → 브라운 양털 → 올리브 파카. |
| 재질(14슬롯) | `clay_skin` #F7DCC6, `clay_blush` #EDBFA8, `clay_brow_mouth` #33241E, `clay_lips` #C9836E, `clay_hair_black` #473D42, `clay_hair_highlight` #665860, `clay_parka_olive` #5F6F5A, `clay_fur_brown` #92704F, `clay_knit_cream` #F1E6CE, `clay_scarf_navy` #394870, `clay_button` #C19A5F, `clay_sclera` #F8F0E4, `clay_iris_brown` #765238, `clay_pupil` #1D1715. (원 계획의 `clay_iris_rim`은 슬롯 한도 14 유지 위해 `clay_pupil`로 합침.) Principled BSDF, roughness 0.84~0.94, metallic 0, Specular IOR Level 0.5, sRGB hex→linear baseColorFactor. |
| 노멀맵 2장 | 임베드 PNG 1024×1024 2장(normalTexture 전용, 공유 이미지→텍스처 2개): `clay_normal`(평균 B 250.27, 최대 기울기 24.00°) → `clay_skin`·`clay_blush`·`clay_brow_mouth`·`clay_button`(4); `fiber_normal`(평균 B 243.43, 최대 기울기 38.00°) → `clay_hair_black`·`clay_hair_highlight`·`clay_parka_olive`·`clay_fur_brown`·`clay_knit_cream`·`clay_scarf_navy`(6). 매끈(노멀맵 없음): `clay_lips`·`clay_sclera`·`clay_iris_brown`·`clay_pupil`. **pbr_prims=10**, **prims=14**. |
| 씬·렌더 | `stage3/scenes/teaser_clay_jeongho_scene.js` — 1920×1080 1컷 3/4 흉상. 웜 베이지 클리어 `[0.88,0.81,0.72,1]`, 레나 4차와 같은 키트·클레이 파라미터(`toon bands 3 softness 0.50`, `clay wrap 0.56 grain 0.055 grainScale 16 rim 0.15`), `postFX aa 2·tonemap none·outline width 1 threshold 0.08`, 같은 방향광·그레이드. 모델 rot `[0,-0.26,0]`, 카메라 `pos=[0.36,0.755,2.90]`, lookAt `[0,0.665,0]`, fov 30. 로그: `TEASER CLAY JEONGHO path=... bytes=... prims=... nodes=... generator=...`, `TEASER FRAME t=0 shot=clay_jeongho_34 draws=... center=... corner=...`. 키트 전용(`hw.tri`/`hw.reset` 0), RNG·시계 호출 0. |
| 계약(25검사) | 빌더 자체 검사 25개: extensions_zero, no_root_extensions, no_section_extensions, single_buffer_embedded, images_two_embedded_png_1024, textures_two, no_skins_anims, no_cameras, no_external_uris, triangles_mode, attributes_complete, indices_present, single_mesh_named_clay_jeongho, material_slots_8_14(14), palette_pbr_ok, normal_texture_mapping_ok(pbr_prims 10), normal_map_stats_guide, scalar_triangles, triangle_budget_80k, height_1_10_1_36(1.3396), bbox_matches_mesh, composition_parts_present(정호 필수 파트 그룹·hair_highlight 8가닥), headband_absent(머리띠·안경·귀걸이·hair_tip 부재), eye_layer_materials_ok, external_file_dependencies_zero. 출력 `jeongho_clay.glb`+`build_meta.json`+`README.md`, 성공 로그 `CLAY_JEONGHO_BUILD ok ...`+`checks=25_all_pass`. |
| 스모크 | `stage3/smoke_teaser_clay_jeongho.sh` — 자체 네임스페이스(`run/clay_jeongho_*`, 소켓 `/tmp/clay_jeongho_smoke_$$.sock` 및 `/tmp/*` 확인, `artifacts/clay_jeongho/`). Blender 빌드 2회 md5 일치, 씬 정적 검사(키트 전용·RNG 0·경로/로그·외부 인터프리터 토큰 0), `cargo build --release --bins --examples`, 자체 데몬 1080p 2회 렌더 md5 일치·`DIMS OK` 1920×1080, 결과 로그 패턴(`TEASER CLAY JEONGHO`·`TEASER FRAME t=0 shot=clay_jeongho_34`·`GLTF ... images=2 textures=2 animations=0 duration=0`·`GLTF_PBR ... prims=14 pbr_prims=10 jpeg_images=0 textures=2`·TEXTURE 2건·`format=Rgba8Unorm bytes=5592404 level0=4194304`·CLAY11/FINISH11·waiver), 산출물 복사 `jeongho_clay_1080p.png`·`frame_0000.png`·`result.json`·`anim.mp4`, 마지막 `CLAY JEONGHO SMOKE OK`. |

### 2-A. 패스 기록

- **v1 (최초 구현)**: 설계 1차 반영·스모크 통과(14슬롯·pbr_prims 9·계약 25검사). 메인 PNG 열람 결과 머리가 매끈한 검은 돔/보울처럼 보이고 머리결·콤마 프린지가 안 읽힘, 피부·파카·목도리가 어두워 색 분리가 약함, 크림 터틀넥이 얇은 띠로만 보임, 소매·몸통이 한 덩어리 배럴처럼 뭉개짐.
- **v2 (색·복장·헤어 1차)**: 팔레트 색조 밝힘(피부 #F5D8BF·블러시 #EDBFA8·차콜 헤어 #3B3238·올리브 #5F6F5A·양털 #92704F·크림 #F1E6CE·네이비 #394870·버튼 #C19A5F·홍채 #765238·입술 #C9836E), 볼/코끝 블러시 형상, 눈썹·눈꺼풀·입술 미세 조정, 밀착 캡·옆가르마·콤마 프린지·겹친 둘째 프린지·대각선 락 4·구레나룻·가닥 26, 슬림 몸통(0.246/0.236)+분리 소매(중심 최대 0.318·반지름 0.084·겹침 0.008~0.012), 2겹 크림 터틀넥·넓어진 네이비 루프·양털 밴드/라펠/퍼프(0.033). 메인 재열람: 터틀넥·색 분리·소매는 좋아졌으나 머리가 여전히 검은 돔이고 가닥이 안 읽힘.
- **v3 (최종, 헤어 집중)**: `clay_iris_rim` 제거(iris_rim_r/l → `clay_pupil`)로 슬롯을 비워 `clay_hair_highlight` #665860 추가(14슬롯 유지; clay 4 + fiber 6 = **pbr_prims 10**), `clay_hair_black` #473D42·`clay_skin` #F7DCC6·`clay_iris_brown` #765238 최종. 캡 `HAIR_C=(0,0.040,1.001)`·`HAIR_R=(0.260,0.258,0.278)`로 축소·비대칭 헤어라인(정면 62~66°·가르마 53~55°·관자 89~93°·뒷목 127°), 큰 콤마 프린지(끝 x +0.225·z 1.020)·겹친 둘째 스웁트 락·왼 템플 프린지·V 여백·part ridge/필러·비대칭 대각선 스웁트 락 4(`hair_sweep_0` highlight)·사이드2/백3/크라운필러1·flush 구레나룻(z 0.995→0.930)·테이퍼 락 5·가닥 26(대각선 11=하이라이트 8+black 3, 세로 15). 총 111파트. 메인 재열람: 옆가르마·이마 V 여백·콤마 프린지 층·비대칭 정수리 흐름·하이라이트 가닥이 읽히고 구레나룻 떠 보임 없음. 머리 픽셀은 팔레트·클레이 음영상 여전히 어둡다(p50=11, p99=51, max=177, 0..255 max채널) — 한계로 기록.

## 3. 실행 계획·합격 기준

1. **G0**: 새 워크트리 `teaser-clay-jeongho` 생성·세션 이동·브랜치 `feat/teaser-clay-jeongho` 확인 — 완료.
2. **설계 문서 먼저**: 이 문서 §1~§3 작성 후 구현 착수 — 완료.
3. **구현**: 단일 writer worker(Code Mode, 프로젝트 지정 플래시) 3패스(v1 최초·v2 색/복장/헤어1차·v3 헤어집중)로 빌더·씬·스모크·자산 생성.
4. **메인 검증**: 스모크·Baseline 직접 재실행, PNG(전체·머리 크롭) 직접 열람·피드백, 문서 갱신.
5. **정적 검수(reviewer)**: 이번 델타만, `docs/review/teaser-clay-round5-2026-12-17.md` — 결과는 검수 문서 참조.
6. **기록**: 이 문서 실측값·시각 관문·변경 파일 확정, `NOW.md` 갱신, 미커밋 상태로 사용자 보고.

## 4. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-jeongho/stage3/artifacts/clay_jeongho/jeongho_clay_1080p.png` (1920×1080, 481,218 B, md5 `b34999356bc109369554b399ba48a266`)
- 달라진 점 3줄(최종 v3 = 레나 흉상 계열 위 정호 신규 구현·v1~v3 다듬음):
  1. 머리가 매끈한 검은 돔에서 따뜻한 다크 차콜(#473D42)의 밀착 캡·비대칭 옆가르마·이마 V 여백·두 겹 콤마 프린지·비대칭 대각선 정수리 스웁트·하이라이트 가닥(#665860)의 숏 스웁트 헤어로 바뀌고, 짙은 갈색 눈·완만한 아치 눈썹·온화한 다문 미소·노출 귀의 클레이 흉상이 읽힘.
  2. 복장이 살구빛 피부(#F7DCC6) 위에서 딥 올리브 파카(#5F6F5A)의 슬림 몸통·분리 set-in 소매·플래킷·단추 3·지퍼 풀, 브라운 양털 칼라(#92704F, 밴드·라펠·퍼프 10), 2겹 크림 터틀넥(#F1E6CE), 네이비 목도리 루프 2겹·꼬리·프린지 4로 분리되어 읽힘.
  3. 3/4 웜 스튜디오 1080p 원컷·14재질·임베드 노멀맵 2장(clay 4+fiber 6=pbr_prims 10)·자체 계약 25검사(111파트, 높이 1.3396, 삼각형 56,152)·2회 빌드/렌더 md5 동일.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다. 알려진 한계: 머리 픽셀 명도가 낮고(p50=11, p99=51), 볼 블러시가 여전히 두 타원 패치로 보이며, 상단 크라운 노치의 배경 노출 2px(육안 식별 불가 수준), 정적 단일 메시(표정·안경 변형 없음).

## 5. 계약·검증 실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_jeongho.sh` → **`CLAY JEONGHO SMOKE OK`**
  - Blender 빌드 2회 md5 동일 `37a39472fc52ce1279822a8000cbdba7`, bytes 6,977,600, verts 41,147·tris 56,152·materials 14·images/textures 2/2·pbr_prims 10·height 1.3396, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `b34999356bc109369554b399ba48a266`, `DIMS OK` 1920×1080, render_ms 138/126(회차 변동), texture_bytes 27,773,608, PNG 481,218 B; result 로그 확인: `TEASER CLAY JEONGHO path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=6977600 prims=14 nodes=14 generator=Khronos glTF Blender I/O v5.3.43`, `TEASER FRAME t=0 shot=clay_jeongho_34 draws=14 center=234,205,155 corner=226,208,185`, `GLTF images=2 textures=2 animations=0 duration=0`, `GLTF_PBR ... prims=14 pbr_prims=10 jpeg_images=0 textures=2`, `TEXTURE` 2건·`format=Rgba8Unorm bytes=5592404 level0=4194304`, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY JEONGHO`/`TEASER FRAME` 로그
  - 산출물: `jeongho_clay.glb` 6,977,600 B·md5 `37a39472fc52ce1279822a8000cbdba7`; `build_meta.json` 32,286 B·md5 `d342bd18092e233afd10bebb09afcb81` (111 parts, checks 25 all true, scale "bust height 1.340 units (1.10..1.36 range)"); `README.md` 12,020 B·md5 `c7269e41f1c1f61aae14fa75c9e3cc74`; `anim.mp4` 33,185 B·md5 `5188a1c6f51fa8d31814cdbaa8fb6cf7`; PNG 481,218 B·md5 `b34999356bc109369554b399ba48a266`; 빌더 `build_clay_jeongho.py` 97,033 B, 씬 2,569 B, 스모크 9,202 B
  - bbox Blender X ±0.4020·Y -0.2855..0.3506·Z 0..1.3396; glTF Y-up X ±0.4020·Y 0..1.3396·Z -0.3506..0.2855
- `cd stage3 && bash regress.sh` → **`BASELINE OK (4)`** (kit 120·gltf 48·postfx 120·texlight 24 png/mp4 same, DIFFSCENES 없음)
- 엔진 `stage3/src/**`·baseline·기존 자산·기존 씬/스모크 수정 0(기존 tracked 파일 수정 0, 신규 파일만), 레퍼런스 이미지 저장소 복사 0, 빌더 외부 파일 의존 0.
- reviewer 정적 검수: [5차 검수](../review/teaser-clay-round5-2026-12-17.md) 참조.

## 6. 변경 파일

- 신규: `stage3/tools/blender/build_clay_jeongho.py`(97,033 B), `stage3/assets/teaser/clay/jeongho/jeongho_clay.glb`(6,977,600 B), `stage3/assets/teaser/clay/jeongho/build_meta.json`(32,286 B), `stage3/assets/teaser/clay/jeongho/README.md`(12,020 B), `stage3/scenes/teaser_clay_jeongho_scene.js`(2,569 B), `stage3/smoke_teaser_clay_jeongho.sh`(9,202 B), `docs/design/teaser-clay-round5.md`, `docs/review/teaser-clay-round5-2026-12-17.md`(검수 문서).
- 산출물(ignored): `stage3/artifacts/clay_jeongho/{jeongho_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`; 실행 로그·리빌드(`stage3/run/clay_jeongho_*`, ignored).
- 미변경: `stage3/src/**`, 기존 baseline·기존 자산(`assets/teaser/clay/rena_clay.glb` 등)·기존 씬/스모크, 레나 파일·다른 워크트리.
