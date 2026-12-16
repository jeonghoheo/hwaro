# 검수 — 캐릭터 리그·CC0 소품 임포트 PoC + CC0 에셋 조사 (2026-12-15)

- 대상(delta): `stage3/tools/blender/build_teaser_character.py`, `stage3/assets/teaser/clay_test_character.glb`, `stage3/scenes/teaser_character_rig_scene.js`, `stage3/smoke_teaser_rig.sh`, `stage3/tools/blender/import_teaser_free_asset.py`, `stage3/assets/teaser/free_lantern.glb`, `stage3/scenes/teaser_free_asset_scene.js`, `stage3/smoke_teaser_free_asset.sh`, `stage3/assets/teaser/THIRD_PARTY.md`, `docs/research/teaser-assets-cc0-2026-12-15.md`, `docs/design/agent-pipeline-plan.md`, `docs/design/teaser-plan.md`
- 검수자: reviewer (`opencode-go/hy4-flash`), 읽기 전용. **1차 판정 검증됨 + 지적 1건(low)** → 메인이 수정 후 최종 검증.
- 구현: worker (`opencode-go/deepseek-v4.1-flash`), 조사: researcher (`opencode-go/deepseek-v4.1-flash`).

## 결론

1. **캐릭터 자산 호환성 PoC 검증됨**: Blender 5.3.0 헤드리스가 오리지널 클레이 테스트 캐릭터(5-bone skin, morph 2개 `smile`/`blink`, `wave` 1.5s 애니메이션 + weights 채널, 128×128 임베드 PNG)를 결정론 빌드 → hwaro `hw.kit.gltf` 로드·`pose(t, "wave")` 5프레임 렌더·2회 렌더 5/5 md5 일치. blink 가중치만 다른 t=2/t=4 프레임 md5가 달라 `pose()`의 morph weights 애니메이션 반영 확인.
2. **CC0 무료 소품 임포트 PoC 검증됨**: Poly Haven **Lantern_01**(작성자 Rajil Jose Macatangay, CC0) 1k glTF(KHR_materials_transmission + 외부 uri) → Blender 헤드리스 임포트·정리(확장 제거, 클레이 재질, sampler 9987→9729) → GLB 1,009,052 B(extensions 0, buffer 1 임베드, JPEG 1 임베드, 33,902 tris) → hwaro 3프레임 렌더·2회 렌더 3/3 md5 일치. `THIRD_PARTY.md`에 출처·원본 md5·수정 내역·결과물 md5 기록.
3. **CC0 후보·라이선스 조사**: `docs/research/teaser-assets-cc0-2026-12-15.md`(165줄) — Poly Haven CC0·후보 고유 16종(표 12 + 예비 신규 4)+대체 검색용 pine_tree_01, Kenney CC0, Quaternius QAL/CC0, ambientCG CC0, Noto Sans/Serif KR OFL 1.1(키릴+한글 메타데이터 확인, 실제 글리프 렌더는 미검증), 추천 5선. 기준일 2026-12-15, [확인]/[미확인] 분리.

## reviewer 지적 및 처리 (1건)

| # | 심각도 | 위치 | 문제 | 처리 |
|---|---|---|---|---|
| 1 | low | `docs/research/teaser-assets-cc0-2026-12-15.md:43` | "전 14개 후보 GET 200" 표기와 실제 열거(표 12종+예비 4종=고유 16종, 출처 17 URL) 불일치 | "본문 표 12종 + 예비 신규 4종 = 고유 16종 후보, 대체 검색용 pine_tree_01 포함 17개 URL GET 200 [확인]"으로 수정, 예비 후보 목록을 신규 4종으로 정리(중복 wooden_picnic_table 참고 표기) |

## 메인 최종 재검증 (worker 수정 후, 2026-12-15)

```text
$ cd .../teaser/stage3 && /usr/bin/time -p bash smoke_teaser_rig.sh
real 5.41
... TEASER RIG OK (exit 0; 5/5 md5 일치·5/5 distinct)

$ cd .../teaser/stage3 && /usr/bin/time -p bash smoke_teaser_free_asset.sh
real 3.67
... TEASER FREE ASSET OK (exit 0; 3/3 md5 일치·3/3 distinct)

$ bash smoke_teaser_asset.sh
TEASER ASSET OK (exit 0, 기존 파일 무변경)
```

- rig: frames md5 `d80c4a3320e0c9cc279a6cd1ba1f98ff`(`rig_rest`), `f2d033cea9323f77ece8d7b4a27919dc`(`rig_lift_a`), `9f62e6a53cfd5962487fc5ff619f7865`(`rig_up`, blink=1), `69d74f9a913079f648783e385996745f`(`rig_down`), `daf6cc0f3f02b0e6fac2f657f6ea67ce`(`rig_up_morph_b`, blink=0); `result.json` render_ms=132, encode_ms=68, mp4_bytes=25433, fps=24/1, status=done. GLB md5 `17c11ec89a1d527874d5a55fb40238f0`, 122,676 B, 1,892 tris, 954 verts, skins 1(joints 5), animations 1(`wave`, channels 16, paths translation/rotation/scale/weights), morph targets 2, images 1(`image/png`, bufferView), extensionsUsed/Required 0, buffers 1(uri 없음), samplers minFilter 9987.
- free: frames md5 `61562010c46a63b9ce36bb11962d8394`, `56d7867b9bbf30ccc3b7a62c90d7ce6b`, `dfb102a8247a8201e7101b5259ce8ef2`; `result.json` render_ms=151, encode_ms=75, mp4_bytes=41299, fps=24/1, status=done. GLB md5 `01cad277a5d5d24dc28a7121807d7b5c`, 1,009,052 B, 33,902 tris, 20,693 verts, materials 2, images 1(`image/jpeg`, bufferView), extensionsUsed/Required 0, buffers 1(uri 없음), skins/animations 0, samplers 9729/9729.
- 메인이 PNG를 직접 열어 시각 확인: rig t0/t2/t4 — 스트라이프 니트(틸/크림/적갈색)·웃는 얼굴, 팔 포즈 변화, t2(눈 감음 blink)와 t4(눈 뜸)의 morph 차이. free_lantern 3장 — 겨울 밤·눈 바닥/마운드 위 놋쇠 랜턴과 앰버 유리, 3샷 구도·각도 다름.
- `grep -c` 토큰: 두 신규 스모크 모두 외부 interpreter 0·jq 0. `git diff --check` clean. 엔진 `stage3/src/**`·기존 스모크/씬/에셋/툴 수정 0(기존 미커밋 `M stage3/Cargo.toml`만 유지), 커밋 0, 원본 사진 미사용.
- 메모: free GLB는 1024×1024 JPEG + sampler 9987(밉맵)에서 첫/두 번째 작업 frame0이 7픽셀 다르게 렌더돼 sampler를 9729 LINEAR로 변경해 회피. 엔진 측 밉맵 비결정성 원인은 미진단.

## 미검증 / 남은 항목

- Geometry Nodes 산출물 export, 다중 애니메이션 클립/블렌딩(`loop`/`poseBlend`), 1080p 렌더, M1 8GB 환경 물리 시뮬레이션(계획상 미도입), 최종 정호·레나 캐릭터 에셋 품질.
- 무료 에셋 최종 선정·대량 반입, 폰트 실제 키릴+한글 글리프 렌더, Quaternius 개별 팩 라이선스 라벨, Freesound 개별 사운드 라이선스.
- Stage 10(컨택트시트·MCP width/height/result·카메라 up·glTF loop/poseBlend), 기존 스모크/python-free 마이그레이션 Phase 2·3은 미착수.
