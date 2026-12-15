# Stage 8 설계 — glTF skins + morph targets/weights (Khronos 10/10)

- 기준: `main` `692a812` (Stage 7 완료, GPL-3.0-or-later, public)
- 상태: 2026-12-15 확정·검수 합격(`docs/review/stage8.md`). 후보 3안 비교(`docs/design/stage8-options.md`) 후 **후보 A 채택**.
- 근거: Stage 7 Khronos 실표본 8/10, 남은 실패 2종이 정확히 skins(Fox)와 morph targets/weights(AnimatedMorphCube)다.
- 접근: **CPU 스키닝 + CPU morph**. 기존 CPU 포즈(`AnimData::pose`)와 기존 정점 버퍼·파이프라인을 재사용한다.
  새 WGSL/파이프라인/바인드 그룹/스토리지 버퍼/외부 크레이트를 추가하지 않는다.

## 1. 목표와 합격 기준

1. Khronos 대표 GLB 10종 재프로브가 **10/10**(`coverage.json` `render_ok=10`, `failed=[]`), Fox·AnimatedMorphCube가
   `status=done`/`result_status=done`/`frame_png_bytes>0`/`mp4_bytes>0`.
2. 저자작 skins/morph 스모크 `smoke_gltf8.sh`가 2회 렌더 md5 일치·기대 픽셀·로그·음성 거부를 모두 통과한다.
3. 기존 규약 유지: 기존 4씬 `BASELINE OK (4)`, `GLTF`·`GLTF7`·`GLTFEXT`·`GLTFHARD` 및 나머지 스모크 전부 OK,
   `cargo test --release` 전부 통과(기존 20개+신규), 새 의존성 0.
4. deform 데이터가 없는 기존 glTF 파일은 기존 경로·기존 md5·기존 로그가 변하지 않는다.

## 2. 범위

### S8-A skins 파서·검증 (`stage3/src/glb.rs`)
- 최상위 `skins` 배열 허용. 각 skin: `joints`(비어 있지 않은 노드 인덱스 목록, 범위·중복 검증),
  `inverseBindMatrices`(선택, MAT4 f32 count==joints.len(), 유한성 검증; 생략 시 단위행렬), `skeleton`(선택, 노드 인덱스).
- `node.skin` 인덱스 검증·저장. 조인트 노드는 scene 0에서 도달 가능해야 한다(아니면 명시적 에러).
- 정점 속성: `JOINTS_0`(VEC4, u8/u16 비정규화)와 `WEIGHTS_0`(VEC4, f32 또는 normalized u8/u16)만 지원.
  둘은 함께 존재해야 하며 count==정점 수, 조인트 인덱스 < joints.len(), 가중치 유한·비음수·합>0(정규화).
  `JOINTS_1`/`WEIGHTS_1`(정점당 5개 이상 영향)은 명시적 에러.
- 한도: skin당 조인트 `MAX_SKIN_JOINTS=128`.
- flat-normal 확장(비인덱스/인덱스 → 트라이앵글 코너 정점) 시 JOINTS/WEIGHTS도 원본 인덱스 기준으로 함께 복제한다.

### S8-B morph 파서·평가 (`stage3/src/glb.rs`)
- primitive `targets` 허용: `POSITION`/`NORMAL` VEC3 f32 델타(count==정점 수)를 적용한다.
  `TANGENT` 델타는 **허용·무시**(AnimatedMorphCube 호환, 문서화). 그 외 target 속성은 명시적 에러.
  정적 노드 스케일이 구워질 때 원본 NORMAL과 morph NORMAL 델타는 동일한 역전치 스케일 보정을
  공유하고 최종 정규화는 `compute_deform`에서 1회만 한다(스케일된 morph 노멀 방향 고정).
- 메시 내 모든 primitive의 target 수는 같아야 하고 `MAX_MORPH_TARGETS=32` 이하.
- 가중치 기본값: `node.weights` > `mesh.weights` > 0. 길이 불일치·비유한 값·음수는 에러.
- 애니메이션 `target.path=="weights"`: 출력 SCALAR, interpolation LINEAR/STEP/CUBICSPLINE.
  채널 대상 노드의 mesh target 수 `T`에 대해 LINEAR/STEP=`keys*T`, CUBICSPLINE=`keys*T*3` 길이 검증.
  CUBICSPLINE은 키마다 `[in_tangent(T), value(T), out_tangent(T)]` 레이아웃으로 Hermite 평가한다(정규화 없음).
- weights 채널이 morph targets 없는 노드를 가리키면 명시적 에러(기존 `neg_anim_weights`는 계속 거부되어야 한다).

### S8-C 자세 계산(정적·애니메이션·조합) (`stage3/src/glb.rs`)
- glTF 열벡터·열우선 관례. 기존 `mat_mul`/`m4_apply` 헬퍼를 재사용한다.
- 스킨드 노드: glTF 스펙대로 노드 자체의 월드 변환을 무시하고 월드 공간 스킨 결과를 낸다
  (`Inst`은 pos=0, rot=0, scale=1 + deform 정보). 조인트 행렬 `jointMatrix_i = world(joint_i) * IBM_i`.
- 모프: 로컬 정점/노멀에 `base + Σ weight_i * delta_i`를 적용. 스킨드+모프 조합은 **로컬 모프 먼저 → 조인트 스킨 나중**.
- 노멀: 모프 델타 합산 후, 스킨은 조인트 행렬 상단 3×3의 역전치(가능하면)로 변환하고 정규화한다.
  NORMAL이 없는 flat-normal 메시는 변형된 위치로 면 노멀을 재계산한다. 단위테스트로 90° X축 스킨
  (+Z 노멀 기대값), 비균일 스케일 조인트 역전치, morph NORMAL 델타 방향, flat-normal 재계산,
  scale=2 정적 morph 노멀을 명시 검증한다.
- 정적 파일(애니메이션 없음): 로드 시 rest pose(기본 노드 TRS)로 스킨 1회 적용, 기본 모프 weights 적용.
  기존 `pose(t)`는 정적 파일에서 시간을 무시하므로 그대로 정적 결과를 반환한다.
- 애니메이션 파일: 로드 시 초기 자세(t=0/animation 0)에 준하는 deform를 vbuf에 적용하고,
  `pose(t, anim?)` 호출마다 deform를 다시 적용한다. 기존 `duration`/`animations`/`pose` 계약 유지.
- 같은 prim이 deform 상태로 여러 노드 인스턴스에 그려지는 경우는 명시적 에러(공유 vbuf 충돌 방지).
  deform가 없는 기존 다중 인스턴스는 영향 없음.

### S8-D 엔진 CPU deform 적용 (`stage3/src/engine.rs`)
- `apply_gltf_deform` 헬퍼: insts의 deform 정보로 각 prim의 로컬 모프→스킨(또는 정적) 결과를 계산해
  기존 `vbuf`에 `write_buffer`(기존 COPY_DST, pos+normal 6 f32 레이아웃 유지)하고
  `mesh.tris`(Tri3; 위치·노멀)를 함께 갱신한다. Mesh의 `size`/`material`/`uvbuf`/`pbr`/인덱스 버퍼는 불변.
- `load_glb_op`: 초기 노드 자세가 deform를 가지면 업로드 직후 1회 적용.
- `gltf_pose_op`: pose 결과로 deform 적용 후 노드 배열 반환. 같은 prim 다중 deform는 에러.
- `expected_center`/`world_bounds`/그림자 깊이 패스는 갱신된 `tris`와 `vbuf`를 그대로 읽으므로 별도 waiver 없이 변형 후 형상을 따른다.
- 로그(기존 로그 불변, 해당 기능 있을 때만 추가):
  - `GLTF_SKIN path=... skins=S joints=J skinned_prims=P max_influences=4`
  - `GLTF_MORPH path=... morph_prims=P targets=T weight_channels=C`
- JS API: `hw.kit.gltf(path)` 기존 반환 형태 유지(스킨/모프 추가 필수 아님). `pose(t, anim?)`로 morph weights 채널도 함께 평가.

### S8-E 픽스처·스모크·문서
- `stage3/tools/make_gltf_fixtures.py` 긍정 픽스처(결정적, stdlib만):
  `gltf_skin.glb`(2본 인덱스 quad, NORMAL 있음, f32 weights),
  `gltf_skin_flat.glb`(NORMAL 없음·비인덱스, u16 JOINTS + normalized u8 WEIGHTS — Fox 경로),
  `gltf_morph.glb`(target 2개 POSITION/NORMAL 델타 — weights [1,1]에서 +Z 노멀이 normalize([1,1,1])로 기울고 +0.4 x/y 이동, LINEAR weights, mesh/node weights 기본값),
  `gltf_morph_cubic.glb`(CUBICSPLINE weights),
  `gltf_morph_skin.glb`(스킨+모프 결합, 로컬 모프→스킨 순서 검증).
- 음성 픽스처 10종:
  `neg_skin_joints1.glb`, `neg_skin_bad_ibm_count.glb`, `neg_skin_joint_oob.glb`,
  `neg_skin_weight_negative.glb`, `neg_skin_weights_count.glb`, `neg_morph_target_count_mismatch.glb`,
  `neg_morph_weights_scalar_count.glb`, `neg_morph_weights_cubic_count.glb`,
  `neg_morph_node_weights_len.glb`, `neg_skin_multi_instance_conflict.glb`.
- `stage3/scenes/gltf8_scene.js` + `stage3/smoke_gltf8.sh`:
  전용 run/gltf8·artifacts/gltf8 네임스페이스, 자체 데몬/소켓, shutdown 보장, 2회 렌더 전 프레임 PNG md5 일치(9프레임),
  프레임별 light 명시(0..7 ambient-only, 8 directional intensity 1/ambient 0.25),
  skin t=0/회전 후 픽셀 차·기대 위치, morph t=0/t=1·CUBICSPLINE 중간값, flat-normal/u8 weights 동치, 결합 픽스처,
  t=8 모프 노멀 lambert 기대 픽셀(±허용오차) 대조, `GLTF_SKIN`/`GLTF_MORPH` 로그, 음성 10종 지정 에러·데몬 생존,
  마지막 줄 `GLTF8 SMOKE OK`.
- `stage3/tools/gltf_coverage_probe.py`: Stage 8 재프로브 10/10. 구현 중 확인된 프로브 하네스 보정: 자동 프레이밍
  `fit_scale = 1.6/(max_extent*node_scale_max)`로 노드 TRS 최대 스케일을 반영한다(AnimatedMorphCube의 노드 scale 100이
  `hw.kit.draw` scale 0..1000 한도를 넘지 않도록. 표본·URL·md5·10종 목록 불변).
- 문서: `docs/research/gltf-coverage.md`에 Stage 8 재측정 10/10 기록, `stage3/assets/README.md` 픽스처 표(md5),
  `stage3/README.md` Stage 8 절·스모크 목록, `README.md` 현황/한계/문서 링크, `AGENTS.md` 현재 상태.
  `docs/review/stage8.md`는 검수 후 작성.
- 기존 `smoke_gltfext.sh`의 `neg_anim_weights`는 morph 없는 노드 대상이라 계속 거부(기대 부분문자열 `weights` 유지).

## 3. 비범위(명시적 에러 또는 문서화된 한계)
- `JOINTS_1`/`WEIGHTS_1`(4개 초과 영향), GPU 스키닝/모프 셰이더·스토리지 버퍼.
- sparse accessor, 외부 URI 버퍼/이미지, glTF extensions, morph TANGENT/COLOR/TEXCOORD 델타의 셰이딩 반영.
- 같은 prim의 서로 다른 deform 다중 인스턴스(명시적 에러), TEXCOORD_1+, KTX2/WebP, JPEG CMYK.
- 정식 PBR/IBL/다광원, alpha 정렬, 비OPAQUE 그림자(Stage 9 이후 후보; 후보 B/C 계획은 `stage8-options.md`에 보존).
- 성능 최적화(CPU deform는 Fox 1728정점·AnimatedMorphCube 24정점 규모에서 동작 확인, 대규모 벤치 미검증).

## 4. 구현 순서
1. 기준선 기록: W8 클린, 기존 4씬 baseline·Stage 7 스모크 md5 저장.
2. `glb.rs`: 데이터 모델/파서 → skins 검증 → morph targets/weights → pose/정적 deform 계산 → 단위 테스트.
3. `engine.rs`: deform 정보 전달·초기/pose 적용·vbuf/tris 갱신·로그 → 통합.
4. 픽스처 생성기(긍정 5 + 음성 10) → `gltf8_scene.js` → `smoke_gltf8.sh` → 반복 실행.
5. Khronos 캐시 표본(ignored `stage3/run/gltf_probe/samples/`)으로 재프로브 10/10 확인.
6. 전체 회귀 게이트 + 검수(reviewer, 최대 2패스) + 문서 갱신.

## 5. 검증 명령(합격 기준)
- `cd stage3 && cargo test --release` → failed 0, 기존 20 + 신규 테스트 pass.
- `bash stage3/smoke_gltf8.sh` → `GLTF8 SMOKE OK`(2회 md5·픽셀·로그·음성 10종 포함).
- `python3 stage3/tools/gltf_coverage_probe.py` → `render_ok=10`, `failed=[]`(Fox·AnimatedMorphCube done, PNG/MP4 생성).
- `bash stage3/regress.sh` → `BASELINE OK (4)`.
- 기존 스모크: `smoke_gltf7.sh`(`GLTF7 SMOKE OK`), `smoke_gltfext.sh`(`GLTFEXT SMOKE OK`, 음성 9/9),
  `smoke_gltfhard.sh`, `smoke_gltf.sh`, `smoke.sh`, `smoke_postfx.sh`, `smoke_texlight.sh`,
  `smoke_multitex.sh`, `smoke_scenefinish.sh`, `smoke_mcp.sh`(선택 회귀), `bash tear/run.sh --node`.
- `git diff --check` clean. 산출물 로그는 ignored `stage3/run/stage8_gate/`.

## 6. 리스크와 완화
- Fox는 NORMAL 없음·비인덱스 1728정점 → flat-normal 확장 시 JOINTS/WEIGHTS/델타를 같은 원본 인덱스로 복제, `gltf_skin_flat`으로 고정 검증.
- 행렬 곱/열우선/IBM 순서 오류 → 기존 헬퍼 재사용 + 1본 회전·IBM 이동 단위 테스트로 수동 계산 대조.
- vbuf만 갱신하고 tris 미갱신 → self-check/그림자 world bounds 실패 → 한 헬퍼에서 vbuf와 tris를 함께 갱신.
- 공유 prim 다중 deform 충돌 → 명시적 에러 + 음성 픽스처.
- CUBICSPLINE weights 레이아웃 → `3*keys*T` 길이 강제 + 중간값 수식 단위 테스트.
- 기존 렌더 md5 회귀 → deform 없는 prim은 기존 업로드·드로우·로그 경로 그대로, 기존 스모크로 게이트.
- AnimatedMorphCube 프로브 프레이밍 → pose(0) 기본 weights 기준 tris로 self-check; 필요 시 프로브 bbox 보정.
- 악성 입력 → 조인트/타깃 상한, 유한성·음수·count 검증, 모든 실패는 명시적 메시지.
