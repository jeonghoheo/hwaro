> 2026-12-16: 이 문서는 1차 POC 기록이며 최신 상태·촉감 패스는 `docs/design/teaser-clay-round2.md`를 본다.
# 티저 클레이 캐릭터 1차 — 레나 클레이 흉상 POC (2026-12-16)

- 상태: **1차 POC 구현·스모크 통과 — 사용자 시각 판정 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay` (브랜치 `feat/teaser-clay`, 기준 `main` `f05f6c7`)
- 관련: 사용자 첨부 클레이/펠트/비닐 인형 레퍼런스 6장(이미지 blobs, 저장소 미복사), `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`, `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 방향 전환

- 90년대 애니/만화풍·사실적 성인 해부(`docs/design/character-anatomy-spec.md`)·ink-face(Stage 13)·손코딩 SVG 키아트(v1~v10)·three.js 전환 스파이크는 이번 티저에서 **보류/폐기**하고, **단순한 클레이/비닐 인형 스타일 3D**로 간다.
- 렌더 스택은 기존 **hwaro(Stage 11 clay/toon) + Blender 5.3 헤드리스 자산** 파이프라인을 유지한다(엔진 코드 수정 0, 기존 `feat/ink-face` 변경 보존).
- 레퍼런스 공통점: 큰 둥근 머리, 큰 비율의 단순 얼굴(점/타원 눈, 굵은 아치 눈썹, 작은 코, 한 줄 미소, 볼 블러시), 둥글고 말랑한 클레이/비닐 재질, 따뜻한 저채도 팔레트, 부드러운 스튜디오 조명, 단순한 옷 실루엣.

## 2. 1차 구현 (레나 클레이 흉상)

- **에셋**: Blender 5.3 헤드리스 Python이 analytic geometry(ellipsoid / lathe / torus / swept tube)만으로 생성. 외부 모델·스캔·이미지·텍스처·외부 파일 의존 0.
  - 구성: 큰 둥근 머리, 구리빛(#D2764A) 클레이 머리(스웁트 프린지 웨이브 + 크라운·사이드·백 컬 롤 + 비대칭 웨이브 앞·옆·뒤 락), 검은 타원 점 눈, 둥근 아치 눈썹, 작은 코, 곡선 미소, 납작한 분홍 블러시(얼굴 법선 정렬), 민트 A라인 코트(어깨·가슴·팔 윗부분, 바닥 절단, 작은 단추 2개), 크림 목도리 카울 2겹, 크림 니트 머리띠 링, 진주 귀걸이 2개.
  - 팔레트: clay_skin #F4D2BA, clay_blush #F2BFB1, clay_eye #2A1B1A, clay_brow_mouth #6B3427, clay_hair_copper #D2764A, clay_coat_mint #9CBFAD, clay_knit_cream #F1E4CB, clay_pearl #FFF7E8, clay_button #C9B38F. Principled BSDF 9슬롯, roughness 0.84~0.95, metallic 0, Specular IOR Level 0.5.
  - GLB 계약: extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer(uri 없음), images/textures 0, skins/animations/cameras 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0/indices, 단일 노드·메시 `clay_rena`, 9 material slots. GLB를 export한 뒤 스크립트가 계약 21개를 검사해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다(검사 실패 시 빌드 실패로 종료, 출력 GLB는 계약 미검증).
  - 좌표: Blender Z-up·정면 -Y → glTF export Y-up·정면 +Z, 흉상 전체 높이 1.2458 unit, 원점은 코트 절단면(z=0) 중심.
- **씬**: `stage3/scenes/teaser_clay_rena_scene.js` — 1920×1080 1컷, 3/4 클로즈 흉상(모델 yaw -0.26 rad, 카메라 `[0.34,0.70,2.72]` lookAt `[0,0.62,0]` fov 30), 웜 베이지 클리어 `[0.88,0.81,0.72,1]`.
  - Stage 11 설정: `hw.kit.clay({ toon:{bands:3,softness:0.50}, clay:{wrap:0.56,grain:0.08,grainScale:16,rim:0.15} })`, `postFX { aa:2, tonemap:"none", bloom:0, brightness:1.035, contrast:1.02, saturation:0.99, vignette:0.035, outline:{width:1,color:[0.2,0.13,0.1],threshold:0.08} }`, light `{dir:[-0.34,0.52,0.78], color:[1.0,0.975,0.945], intensity:1.06, ambient:0.62, shadow:false}`.
  - 키트 전용(`hw.tri`/`hw.reset` 0), RNG/시계 호출 0.

## 3. 실행·검증

```sh
cd ~/.local/share/opencode/worktree/e49238/teaser-clay
bash stage3/smoke_teaser_clay_rena.sh      # -> CLAY RENA SMOKE OK
```

- 스모크가 수행하는 것: Blender 빌드 2회 md5 일치·메타/README 존재·자체 검사 21개 통과 확인, 씬 정적 검사(키트 전용·RNG 0·경로/로그), `cargo build --release --bins --examples`, 자체 데몬 소켓에서 1080p 2회 렌더 md5 일치, `stage11_check dims`, 결과 로그(`TEASER CLAY RENA`, `TEASER FRAME`, `CLAY11_UNIFORM`, `CLAY11 toon=... clay=... wrap=0.56 grain=0.08 grainScale=16 rim=0.15`, `FINISH11 aa=2 outline=on ...`, waiver 2종), `artifacts/clay_rena` 복사.
- **실측 (최종, 2026-12-16)**:
  - GLB `rena_clay.glb`: 579,188 B, md5 `4cd02949d36679a3416a74fabdd746c3` (2회 빌드 동일), verts 14,124, tris 19,732, materials 9(primitives 9), height 1.2458 unit, Blender bbox min/max 메타 기록.
  - 1컷 PNG `stage3/artifacts/clay_rena/rena_clay_1080p.png`: 1920×1080, md5 `4a7f3f6e2783f6f1dae303bca035b4f3` (2회 렌더 동일), render_ms 116/113(검수 후 재스모크; 직전 실행 142/117 — 회차 변동), texture_bytes 16,588,800.
  - 스모크 결과: `CLAY RENA SMOKE OK` (모든 ok 항목 통과), `cargo build` 경고만.
- 레퍼런스 원본·커플 사진은 저장소에 복사·사용하지 않음. 엔진(`stage3/src/**`), 기존 자산·스모크·baseline 변경 0.

## 4. 레퍼런스 대비 자체 평가

- 맞는 점: 큰 둥근 머리·단순 점 눈·아치 눈썹·작은 코·곡선 미소·납작 블러시, 구리빛 클레이 웨이브 컬, 크림 머리띠·목도리·민트 코트·진주 귀걸이, 따뜻한 베이지 배경과 부드러운 조명 — 참조 1~4의 "단순한 클레이/비닐 인형" 방향에 들어옴.
- 단순화/한계: 참조 1·4의 미세한 클레이 지문·펠트 섬유 촉감·복잡한 옷 주름·장식(후드 끈·주머니·니트 짜임)은 생략. 머리카락은 단순 튜브 컬·웨이브 락, 머리띠는 토러스 링, 코트는 매끄러운 A라인 실루엣. 정적 단일 메시, 리그·표정 모프·애니메이션·텍스처 없음. 실시간 hwaro 클레이 셰이더라 경로추적급 소프트 섀도/간접광은 없음.
- 다음 후보: 사용자 승인 시 ① 정호 클레이 흉상 ② 레나/정호 표정·시선 변형(눈·입·눈썹 파츠 교체 또는 노드/모프) ③ 간단 소품·배경·투샷 ④ 20~24초 티저 스토리보드 재작성(Stage 12 갱신).

## 5. 변경 파일

- 신규: `stage3/tools/blender/build_clay_rena.py`, `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, `docs/design/teaser-clay-round1.md`.
- 산출물(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`.
- 미변경: `stage3/src/**`, 기존 `stage3/assets/**`, 기존 씬/스모크/baseline, `feat/ink-face` 워크트리.