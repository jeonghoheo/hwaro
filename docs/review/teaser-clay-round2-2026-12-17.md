# 검수 — 티저 클레이 캐릭터 2차: 레나 클레이 흉상 POC 라운드2 (2026-12-17)

- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay` (브랜치 `feat/teaser-clay`, 기준 `main` `f05f6c7`, 미커밋)
- 검수자: reviewer (읽기 전용, Code Mode `agent()`, 에이전트 기본 모델). Blender/스모크 재실행은 셸 제한으로 불가 → **정적 검수 + 기존 스모크 산출물·로그·GLB/PNG 실측 대조 + 메인 실측 인용**.
- 대상 델타: `docs/design/teaser-clay-round2.md`, `stage3/tools/blender/build_clay_rena.py`, `stage3/assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, `stage3/artifacts/clay_rena/**`. 1차 문서·리뷰는 역사 기록으로 보존.

## 판정

- reviewer: **검증됨** — high/medium 0, low 1건.
- reviewer 확인 요지: 문서 주장(팔레트 hex/roughness·치수·bbox 높이 1.29575≈1.2958)과 코드·build_meta 일치; GLB 계약(단일 buffer 임베드, images 2×PNG 1024×1024 RGB8, textures 2, normalTexture 전용·재질 7개, materials 12, nodes 1, meshes 1, skins/animations/cameras/extensions 0, 12 baseColorFactor 일치); 눈 5겹 앞면 겹침(0.0012/0.0010/0.0010, 하이라이트 +0.0008)·눈썹 #824A36·단추 z 0.405/0.315·내부 롤/목/카울 좌표 일치; headband 파트/상수 없음, `np.random`/시계/외부 데이터 0, 정수 해시 노이즈·PNG writer·texture dedupe(재매핑) 로직 확인, 25검사 전부 true; 씬 키트 전용·RNG/시계 0·clay grain 0.055·카메라/포즈 일치; 스모크 `SELF_PATH` 루트/스테이지3 실행 안전·자기 namespace만 사용·checks=25_all_pass·로그 패턴·TEXTURE 2건·외부 인터프리터 토큰 0; `git status` 추적 diff 0·신규 untracked만; PNG 1920×1080 육안 확인(머리띠 없음·헤이즐/그린 눈 5겹·눈썹 분리·가시 목·단추 2개 완전 노출·클레이/펠트 촉감).

| # | 심각도 | 위치 | 내용 | 조치 |
|---|---|---|---|---|
| 1 | low | `stage3/tools/blender/build_clay_rena.py:764` ↔ `docs/design/teaser-clay-round2.md:23` | 눈썹 z만 절대값 `1.028`로 고정되어 `HEAD_LIFT`에 종속되지 않음 — 같은 블록의 다른 얼굴 파트는 모두 `+HEAD_LIFT`를 쓰고 문서는 brows를 +0.050 이동 파트로 열거. 현재 `HEAD_LIFT=0.050`에서는 좌표·렌더 정상(시각 결함 없음). | `bz = 0.978 + HEAD_LIFT + 0.016*sin(pi*u) + 0.004*u`로 바꿔 현재 좌표(1.028)를 유지한 채 `HEAD_LIFT` 종속으로 만들고 재빌드·재스모크로 실측 갱신 |

## 메인 조치 및 최종 재검증 (2026-12-17)

- low 1건 수정: `bz = 0.978 + HEAD_LIFT + 0.016 * math.sin(math.pi * u) + 0.004 * u` (`HEAD_LIFT=0.050`에서 기존 절대값 1.028과 동일 → 산출 GLB·PNG 바이트 동일).
- 수정 후 `bash stage3/smoke_teaser_clay_rena.sh` 재실행 → **`CLAY RENA SMOKE OK`**:
  - GLB 빌드 2회 md5 동일 `da4c492d90bcd73befcc9074f28dd654`, 5,955,548 B, checks=25_all_pass, images=2/textures=2.
  - PNG 2회 렌더 md5 동일 `346a5e18ad5e1b8c854602f2f641057f`, dims 1920×1080, render_ms 228/218(최종; 회차 변동 — 직전 171/141, 그 전 150/142), texture_bytes 27,773,608, mp4 62,171 B.
  - result.json 로그: `GLTF images=2 textures=2`, `GLTF_PBR ... prims=12 pbr_prims=7 jpeg_images=0 textures=2`, `TEXTURE #image0/#image1`, `CLAY11 ... grain=0.055 ...`, `FINISH11 aa=2 outline=on`, waiver 2종.
- `cd stage3 && bash regress.sh` → **`BASELINE OK (4)`**; `git diff --check` → exit 0(clean).
- 최종 md5:
  - `stage3/assets/teaser/clay/rena_clay.glb` → `da4c492d90bcd73befcc9074f28dd654`
  - `stage3/assets/teaser/clay/build_meta.json` → `cbd0a17082c93a16a54ee456f79e3bf1`
  - `stage3/artifacts/clay_rena/rena_clay_1080p.png` → `346a5e18ad5e1b8c854602f2f641057f`
- 메인 최종 PNG 직접 열람: 머리띠 없음(크라운 클린), 흰자+올리브 림+헤이즐/그린 홍채+따뜻한 갈색 동공+진주 하이라이트의 5겹 눈, 눈과 분리된 따뜻한 클레이 브라운 아치 눈썹, 턱과 스카프 사이에 보이는 짧고 두꺼운 목과 내부 크림 롤, 민트 코트 단추 2개 모두 완전 노출(z 0.405/0.315), 피부 클레이 지문/그레인과 머리·코트·스카프의 펠트 섬유 촉감, 3/4 구도·여백 정상.
- `git status --short` 신규 untracked 8항목(파일 10개)만: `docs/design/teaser-clay-round1.md`, `docs/design/teaser-clay-round2.md`, `docs/review/teaser-clay-round1-2026-12-16.md`, `docs/review/teaser-clay-round2-2026-12-17.md`, `stage3/assets/teaser/clay/`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, `stage3/tools/blender/build_clay_rena.py`. 엔진(`stage3/src/**`)·Cargo·기존 자산/씬/스모크/baseline·`docs/review` 기존 문서·메모리·다른 워크트리 변경 0, 커밋·푸시 0, 레퍼런스/커플 사진 복사 0.

## 미검증·한계

- reviewer는 셸 제한으로 Blender 빌드·스모크를 직접 재실행하지 못함(메인 실측 인용 + 기존 스모크 산출물 대조). 임베드 PNG 픽셀 통계는 독립 디코드하지 않았고 IHDR·빌드 로그로 확인.
- 시각 심미 판정은 사용자 몫. 노멀맵은 전역 지배축 평면 UV 공유 맵(1024² 2장)이라 지문이 손끝·뺨 등에 국소 배치된 것이 아니고, 실제 섬유 메시·보풀 실이 없다. PBR clay 경로는 metallic-roughness/roughness를 무시하며 실시간 hwaro 셰이더라 경로추적급 소프트 섀도/간접광은 없다. 비백색 normalTexture 경로는 이번 자산 1종에서 검증됐고 일반 자산 조합은 범위 밖이다.