# Stage 8 후보 설계안 (3세션 병렬 계획)

- 작성: 2026-12-15, 메인 주도 오케스트레이션(Code Mode planner 3세션)
- 기준: `main` `692a812` (Stage 7 완료)
- 용도: 후보 A/B/C 비교용. 최종 선택은 메인이 `docs/design/stage8-plan.md`에 확정한다.

## 후보 A glTF 완성도

### Stage 8 후보 A: CPU 스키닝 + CPU morph로 Khronos 표본 10/10 달성

현재 glb.rs는 노드 TRS 애니메이션을 CPU에서 평가해 Inst(pos/rot/scale) 목록을 만들고, engine.rs는 prim당 정적 vbuf를 그려 u.mvp/u.model만 갱신한다. skins/morph를 같은 CPU 경로에 얹어, pose 시점에 정점/노멀을 변형해 기존 vbuf를 write_buffer로 갱신하고 mesh.tris도 함께 갱신하면 새 파이프라인·스토리지 버퍼 없이 Fox와 AnimatedMorphCube를 렌더할 수 있다. 파서에 skins(JOINTS_0/WEIGHTS_0, inverseBindMatrices, node.skin)와 morph(targets POSITION/NORMAL 델타, mesh/node weights, animation weights SCALAR 채널)를 추가하고, 저자작 픽스처·음성 테스트·새 smoke_gltf8 및 기존 10종 재프로브로 검증한다. 기존 4씬 baseline과 GLTF7/EXT/HARD 스모크는 deform 없는 파일의 경로를 건드리지 않아 md5·동작을 유지한다.

**지금 해야 할 근거**
- Stage 7 실측 8/10 중 남은 2종이 정확히 skins(Fox)와 morph targets/weights(AnimatedMorphCube)의 로드 단계 명시적 거부다(docs/research/gltf-coverage.md).
- Fox는 1728정점·24조인트·3애니메이션, AnimatedMorphCube는 24정점·target 2개·weights SCALAR 1채널로 CPU 비용이 작아 현재 CPU 애니메이션 구조와 잘 맞는다.
- 새 GPU 파이프라인·바인드 그룹 없이 기존 vbuf/self-check 경로를 재사용하므로 회귀 표면이 작다.

**범위**
- glb.rs: skins 파싱(joints, inverseBindMatrices, skeleton, node.skin), JOINTS_0/WEIGHTS_0 접근자(u8/u16 정규화·비정규화, f32) 파싱, 최대 4 영향 수, 가중치 합 정규화·검증
- glb.rs: morph targets 파싱(POSITION/NORMAL VEC3 f32 델타, target TANGENT는 무시), target 수 상한, mesh.weights/node.weights 기본값, animation path 'weights' SCALAR 출력(LINEAR/STEP/CUBICSPLINE) 파싱·평가
- glb.rs: AnimData::pose가 세계 행렬에서 조인트 행렬(jointWorld * IBM)과 morph 가중치를 계산하고 Inst에 deform 정보를 실어 반환; 스킨드 노드의 자체 변환은 glTF 스펙대로 무시
- engine.rs: 포즈/로드 시 deform 있는 prim의 vbuf와 mesh.tris를 CPU 변형 결과로 갱신(flat-normal 무노멀 메시는 변형 후 면 노멀 재계산), 초기 model.nodes와 __hw.gltfPose 양쪽 적용
- 픽스처·음성 테스트·smoke_gltf8.sh/scenes/gltf8_scene.js 추가, gltf_coverage_probe.py 재프로브(10/10)와 기존 스모크 회귀
- 세부 설계·검수 문서(docs/design/stage8-plan.md, docs/review/stage8.md) 갱신

**비범위**
- JOINTS_1/WEIGHTS_1(4개 초과 영향), GPU 스키닝/모프 셰이더, 스토리지 버퍼 기반 조인트 팔레트
- sparse accessor, 외부 URI 버퍼/이미지, glTF extensions
- morph target TANGENT/COLOR 등 비POSITION/NORMAL 델타의 셰이딩 반영(파싱만 허용하고 무시)
- 스키닝 다중 인스턴스(같은 prim을 서로 다른 자세로 여러 노드가 그리는 경우)의 독립 버퍼 지원 — 차이 나면 명시적 에러
- 텍스처 예산·그림자 파이프라인 신규 기능, 4B 인덱스 패딩 규칙 변경

**변경 지점**
- `stage3/src/glb.rs` (12, 178-206, 210-266, 235-285): 상단 지원목록 주석 갱신; AnimPath에 Weights 추가; Sampler/Channel/Scene/Inst에 skin·morph·weights 필드와 deform 결과(조인트 행렬/가중치) 추가
- `stage3/src/glb.rs` (374-397 (build rejections), 438-505 (build 분기), 1074-1225 (load_animations), 1290-1468 (eval_generic/AnimData::pose), 1470-1520 (pose 반환), 1650-1758 (walk/walk_animated), 1761-1860 (build_prim)): 'skins' 거부 제거 및 load_skins 추가; morph targets 거부 제거·파싱; weights 채널 SCALAR 허용, target 수 기반 output 길이 검증(LINEAR/STEP=keys*targets, CUBICSPLINE=3*keys*targets); pose에서 조인트 세계행렬*IBM과 모프 가중치 계산; flat-normal 확장 시 JOINTS/WEIGHTS/모프 델타도 동일 인덱스로 재매핑; build_prim에 deform 기본값 적용(정적 morph)
- `stage3/src/glb.rs` (2296-2303, 2634-2705, 2846-2940): 기존 'skins/weights 거부' 단위 테스트를 긍정 파싱·평가 테스트로 교체/추가하고 음성 케이스(count/type/한도/비유한) 단위 테스트 추가
- `stage3/src/engine.rs` (683-711 (Mesh), 1848-1852 (GltfAsset), 2180-2255 (prelude gltf/pose), 4260-4360 (expected_center), 5159-5585 (load_glb_op), 5591-5675 (gltf_pose_op)): deform 적용 헬퍼 추가: prim 배열+Inst deform로 정점/노멀 변형, vbuf write_buffer, mesh.tris 재구성; load_glb_op에서 초기 포즈 deform 적용(업로드 루프 ~5310-5355, Mesh 등록 ~5400-5470); gltf_pose_op에서 포즈 후 deform 적용; mesh.tris 갱신으로 expected_center·그림자 world_bounds가 변형 형상을 따르게 함; SKIN/MORPH op_log 1줄 추가
- `stage3/src/engine.rs` (4430-4770 (do_render), 1060-1140 / 1620-1700 (기존 pipeline들)): 원칙적으로 렌더 루프·파이프라인 변경 없음(같은 vbuf를 읽으므로 스키닝/모프 결과가 색상·그림자 pass에 자동 반영). 필요한 경우에만 deform 캐시 키/로그 추가
- `stage3/tools/make_gltf_fixtures.py` (703-875 (음성 픽스처 생성기), 876-931 (main 출력 목록)): 저자작 gltf_skin*.glb, gltf_morph*.glb와 neg_skin_*/neg_morph_* 생성 함수 등록(stdlib만 사용, 결정적 바이트)
- `stage3/scenes/gltf8_scene.js (신규)` (전체): 스킨·모프 픽스처를 시간 t별로 pose(t,anim) 호출 후 draw, 기대 픽셀 유도용 로그 출력, 결정적
- `stage3/smoke_gltf8.sh (신규)` (전체): smoke_gltf7.sh 패턴을 복제해 build→daemon→픽스처 생성→프레임 렌더→md5 결정성·픽셀 검증, 자기 run/artifacts 네임스페이스만 사용
- `stage3/tools/gltf_coverage_probe.py` (151-318 (extract_features/compute_mesh_bbox/fit_scale), 326-350 (SCENE_TEMPLATE), 653-887 (main)): 요약 로그에 skins/morph/weights 카운트 보강(선택), 모프 기본 가중치로 bbox가 커지는 경우 프레이밍 보정; 표본 md5·URL·10종 목록은 불변
- `docs/design/stage8-plan.md, docs/review/stage8.md (신규)` (전체): 설계 결정·한도·검증 명령·실측 결과 기록

**구현 단계**
1. 1. 기준선 고정 및 읽기 전용 확인 — 구현 worker는 먼저 stage8 트리 clean(0)과 기존 smoke 결과·baseline md5를 기록한다. gltf7/gltfext/gltfhard 4씬 baseline md5와 GLTF7/EXT/HARD 로그를 저장해 회귀 지문으로 쓴다. [stage3/smoke.sh, stage3/regress.sh, stage3/smoke_gltf7.sh, stage3/smoke_gltfext.sh, stage3/smoke_gltfhard.sh]
2. 2. glb.rs 파서: skins — build에서 skins 거부 제거. load_skins로 각 skin의 joints(비어있지 않은 노드 인덱스 목록·중복/범위 검증), inverseBindMatrices(MAT4 f32, count==joints.len(); 미지정 시 identity 허용 여부는 결정 필요), node.skin 인덱스 검증·저장. Reader에 joints(u8/u16 비정규화)와 weights(f32 또는 normalized u8/u16) 디코더 추가. JOINTS_1/WEIGHTS_1는 명시적 'more than 4 influences' 에러. JOINTS_0 count==vertex count, 인덱스<joints.len(), WEIGHTS_0 count==vertex count, 유한·비음수·합>0 검증 후 정규화. IBM 수치 유한성 검증. 조인트 노드가 scene0에서 도달 불가하면 명시적 에러. [stage3/src/glb.rs]
3. 3. glb.rs 파서·평가기: morph targets/weights — build_prim에서 targets 거부 제거. 각 target의 POSITION/NORMAL VEC3 f32 count==vertex count 검증, 델타로 저장(TANGENT는 허용·무시), 메시 내 모든 primitive의 target 수 일치·상한(예: 32) 검증. mesh.weights/node.weights 길이 검증·기본값 저장. load_animations에서 target.path "weights"를 AnimPath::Weights로 허용하고 출력 SCALAR를 comps=1로 읽되, 채널 확정 시 target 노드 메시의 target 수로 LINEAR/STEP=keys*targets, CUBICSPLINE=3*keys*targets 길이 검증. eval_weights(time,times,out,interp,targets)->Vec<f32>를 eval_generic과 같은 Hermite/tangent 레이아웃으로 추가(정규화 없음, 유한성 검사). [stage3/src/glb.rs]
4. 4. glb.rs 자세 계산 및 Inst deform — AnimData::pose에서 이미 계산하는 worlds를 이용: 스킨드 노드의 inst는 자체 세계변환을 무시하고 pos=0,rot=0,scale=1로 내며, jointMatrices[i]=world(joint_i)*IBM[i]를 Inst에 담는다. 모프 가중치는 노드 weights(없으면 mesh.weights, 없으면 0)에서 시작해 선택 애니메이션의 weights 채널이 있으면 평가값으로 덮는다. 스킨드+모프 조합은 먼저 로컬에서 모프 변형 후 조인트 행렬로 스키닝. 정적(무애니메이션) morph는 build 시 기본 가중치 적용, 정적 skin은 rest pose 월드행렬*IBM로 1회 적용하거나 명시적 미지원 에러(오픈 질문). flat-normal 확장 경로에서는 확장된 각 정점(트라이앵글 코너)에 원본 인덱스의 JOINTS/WEIGHTS/모프 델타를 같은 순서로 복제한다(Fox가 NORMAL 없음 + 비인덱스 1728정점 경로). [stage3/src/glb.rs]
5. 5. engine.rs CPU 변형 적용 및 self-check/그림자 연동 — apply_gltf_deform(gpu, scene, mesh_ids, insts) 추가: 각 deform inst에 대해 prim base + targets*weights로 로컬 pos/nrm 계산 → skin 있으면 Σw_i*jointMatrix_i*pos 및 상단 3x3 변환 후 정규화 → base NORMAL이 없는 flat-normal prim은 변형된 pos로 페이스 노멀 재계산 → vbuf에 write_buffer(기존 COPY_DST 사용, 4B 배수 유지) → mesh.tris를 변형 결과로 재구성(스킨드는 월드 좌표로 삼각형 저장). 같은 prim이 서로 다른 deform로 두 번 그려지면 명시적 에러. load_glb_op에서 upload 후 초기 scene.nodes에 대해 1회 적용하고, gltf_pose_op에서 pose 후 매번 적용한다. 텍스처 예산·인덱스 패딩·파이프라인은 변경하지 않는다. 그림자는 기존 vbuf를 그대로 사용하므로 변형된 메시를 자동 반영하고 world_bounds도 갱신된 tris를 읽는다. [stage3/src/engine.rs]
6. 6. 단위 테스트 및 저자작 픽스처·음성 픽스처 — cargo 단위 테스트: skin 행렬 계산(회전·IBM), weights 정규화/u8 디코드, morph LINEAR/STEP/CUBICSPLINE 가중치 보간, count 불일치 거부. make_gltf_fixtures.py에 gltf_skin.glb(2본, 인덱스 quad, 명시 NORMAL, f32 weights), gltf_skin_flat.glb(NORMAL 없음, 비인덱스, u16 JOINTS + normalized u8 WEIGHTS — Fox 경로), gltf_morph.glb(target 2개 POSITION/NORMAL 델타, LINEAR weights+mesh/node weights 기본값), gltf_morph_cubic.glb(CUBICSPLINE weights), gltf_morph_skin.glb(선택 조합) 추가. 음성: neg_skin_joints1, neg_skin_bad_ibm_count, neg_skin_joint_oob, neg_skin_weight_negative, neg_skin_weights_count, neg_morph_target_count_mismatch, neg_morph_node_weights_len, neg_morph_delta_count, neg_morph_weights_scalar_count, neg_morph_weights_cubic_count, neg_morph_weights_no_targets, neg_morph_too_many_targets, neg_skin_multi_instance_conflict. [stage3/src/glb.rs, stage3/tools/make_gltf_fixtures.py]
7. 7. smoke_gltf8 및 프로브 재측정 — scenes/gltf8_scene.js와 smoke_gltf8.sh를 추가해 정면 카메라에서 skin t=0 vs t=0.5(관절 회전) 픽셀 차이·기대 영역, morph t=0 vs t=0.5(t=1) 실루엣/색 변화, CUBICSPLINE 중간값, u8 weights 동치, 결정성(md5 재렌더 2회 동일)을 검증한다. 이후 기존 smoke_gltf7/ext/hard와 4씬 baseline md5를 재실행하고, gltf_coverage_probe.py를 --no-build로 재실행해 10/10 coverage.json을 보존한다. [stage3/scenes/gltf8_scene.js, stage3/smoke_gltf8.sh, stage3/tools/gltf_coverage_probe.py]

**검증**
- Rust 단위 테스트(기존+신규 파서/평가/음성): cd stage3 && cargo test --release → exit 0, 기존 15개 + 신규 테스트 전부 passed, failed 0, skin/morph/weights 관련 테스트 이름이 출력에 존재
- Khronos 10종 재프로브: cargo build --release --bins --examples && python3 stage3/tools/gltf_coverage_probe.py --no-build → stage3/run/gltf_probe/coverage.json summary.render_ok==10, failed==[], Fox/AnimatedMorphCube 모두 job_status=done·result_status=done·frame_png_bytes>0·mp4_bytes>0; 표본 10종 md5가 조사 문서 기록값과 동일
- 저자작 skin/morph 스모크 및 결정성: sh stage3/smoke_gltf8.sh → exit 0, 'GLTF8 SMOKE OK', 각 프레임 PNG 픽셀이 기대 공식/영역 검증 통과, t=0 vs t=0.5 skin/morph 렌더가 지정 임계 이상 다름, 2회 렌더 PNG md5 동일, 호스트 로그에 SKIN/MORPH(개수/조인트/타깃 수) 1회 기록
- 음성 픽스처 거부: smoke_gltf8.sh의 negative 섹션에서 각 neg_*.glb를 create_session/submit하고 job error 확인 → 모든 neg 픽스처가 status=failed이고 기대 부분문자열(예: 'JOINTS_1', 'inverseBindMatrices', 'targets', 'weights')을 error에 포함하며 데몬이 살아있음
- 기존 스모크 및 4씬 baseline 회귀: sh stage3/smoke.sh; sh stage3/regress.sh; sh stage3/smoke_gltf7.sh; sh stage3/smoke_gltfext.sh; sh stage3/smoke_gltfhard.sh (스크립트 존재 확인, 정확한 baseline 비교 명령은 구현 worker가 regress.sh 내용으로 확정) → 각 스크립트 exit 0 및 'BASELINE OK (4)', 'GLTF SMOKE OK', 'GLTF7 SMOKE OK', 'GLTFEXT SMOKE OK', 'GLTFHARD SMOKE OK'류 기존 합격 문자열 유지; 4씬 baseline md5 4/4가 구현 전 기록값과 동일
- 읽기 전용 조사 상태: git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage8 status --porcelain | wc -l → 이번 계획 단계 조사 후 값 0 (구현 단계 종료 후에는 의도한 파일만 변경되고 untracked GLB/런 산출물이 tracked로 섞이지 않음)

**리스크**
- Fox는 NORMAL이 없고 비인덱스 정점 1728개라 flat-normal 확장 시 JOINTS/WEIGHTS/모프 델타 인덱스 재매핑이 틀리면 스킨이 깨진다 → build_prim 확장 루프에서 positions/normals/uv/joints/weights/morph delta를 같은 tri[k] 원본 인덱스로 복제하고, gltf_skin_flat 픽스처로 Fox와 동일한 경로를 고정 검증한다
- glTF 행렬·IBM·조인트 월드 행렬 곱 순서/열우선 관례 오류 → 기존 mat_mul/m4_apply 열우선 관례를 재사용하고, 단위 테스트에서 1본 회전+IBM 이동의 기대 정점 좌표를 수동 계산값과 비교한다
- vbuf만 갱신하고 mesh.tris를 갱신하지 않으면 expected_center self-check와 그림자 world_bounds가 rest 지오메트리 기준이 되어 AnimatedMorphCube/그림자에서 실패한다 → deform 적용 함수가 vbuf와 mesh.tris를 한 곳에서 함께 갱신하고, morph 프레임 self-check·그림자 테스트를 smoke_gltf8에 포함한다
- 같은 prim을 여러 노드가 다른 포즈로 그리면 공유 vbuf가 충돌한다 → 이번 범위는 prim당 단일 deform 인스턴스로 제한하고, pose 적용 시 충돌을 감지해 명시적 에러를 내며 neg_skin_multi_instance_conflict로 고정한다
- CUBICSPLINE weights의 키당 [in_tangent, value, out_tangent]×targets 레이아웃 오해 → load_animations에서 3*keys*targets 길이를 강제하고 eval_weights 테스트에서 중간값을 수식으로 검증한다
- 기존 정적/애니메이션 파일의 바이트 동일 렌더 회귀 → deform 정보가 없는 prim은 기존 업로드·드로우 경로를 그대로 통과시키고, 코드 분기는 skin/morph 존재 시에만 진입; GLTF7/EXT/HARD와 4씬 md5로 확인
- AnimatedMorphCube 초기 가중치/프로브 프레이밍으로 self-check가 실패할 수 있다 → 프로브의 초기 model.nodes는 pose(0,0) 가중치로 변형된 tris를 사용하고, 필요 시 gltf_coverage_probe.py의 bbox 계산에 target 델타 최대 범위를 반영(샘플 md5·URL 불변)한다
- CPU 변형 비용과 악성 입력(과도한 조인트/타깃 수·비유한 값) → MAX_VERTS/MORPH_TARGETS/JOINTS 상한과 모든 입력 유한성 검증, Fox 1728정점 기준 프레임당 수십 micro~ms 수준으로 예상(실측 필요)

**합격 기준**
- glTF 파서가 skins(JOINTS_0/WEIGHTS_0, IBM, node.skin)와 morph targets/weights(POSITION/NORMAL 델타, mesh/node weights, animation weights SCALAR LINEAR/STEP/CUBICSPLINE)를 지원하고, Fox·AnimatedMorphCube가 로드·렌더된다
- 데이터 흐름이 skin: GLB JSON→접근자/IBM/Skin 저장→pose에서 jointWorld*IBM 계산→CPU 정점 변환→vbuf/tris 갱신→기존 파이프라인 draw 및 self-check, morph: targets 델타/weights→채널 평가→base+Σw·delta→vbuf/tris 갱신으로 구현된다
- Khronos 10종 프로브가 render_ok=10이고 Fox·AnimatedMorphCube 모두 done·PNG/MP4 생성, 나머지 8종 기존 결과 유지
- 저자작 skin/morph 픽스처 스모크가 픽셀·결정성 검증을 통과하고 음성 픽스처 전부가 지정 에러로 거부된다
- 기존 4씬 baseline md5 불변 및 GLTF/GLTF7/GLTFEXT/GLTFHARD 스모크 기존 결과 유지, cargo test --release 전부 통과
- 새 셰이더·바인드 그룹·스토리지 버퍼를 추가하지 않고 기존 uniform/파이프라인 제약(동적 오프셋 정렬, 4B write 정렬, 128MiB 텍스처 예산, 그림자 맵 예산)을 변경하지 않는다

**규모/의존성**
- 규모: 약 1,200~1,600 LOC(glb.rs 400~550, engine.rs 200~300, 픽스처 200~300, smoke/scene 250~350, 프로브·문서 50~100). 중간 위험·중간 규모(구현 1~2일 상당). 신규 의존성 0, 네트워크 다운로드 0(기존 캐시 10종 사용).
- 의존성: 기존 Rust/wgpu 스택 및 stage3 crate (신규 crate 없음); Python 3 표준 라이브러리만(make_gltf_fixtures.py, gltf_coverage_probe.py 기존 방식); 기존 캐시 표본 stage7/stage3/run/gltf_probe/samples/ 10종(md5 고정, 읽기 전용)
- 열린 질문: JOINTS_1/WEIGHTS_1(정점당 5~8 영향)을 거부할지, 향후 지원 대상으로 남길지 — 권장: 이번 Stage 8은 명시적 거부; 무애니메이션 정적 skin/morph 파일의 정책 — 권장: morph 기본 weights는 로드 시 적용, 정적 skin은 rest pose로 1회 적용(또는 명시적 거부) 중 메인 결정; 같은 prim 다중 인스턴스에 서로 다른 deform를 허용할지 — 권장: 이번 범위는 거부(명시 에러); morph target TANGENT를 조용히 무시할지 명시적으로 거부할지 — AnimatedMorphCube 호환을 위해 권장: 허용·무시 문서화; 조인트/타깃 상한 수치(권장 조인트 128, 타깃 32)와 SKIN/MORPH 호스트 로그 필드 형식; stage3/src/main.rs, store.rs, docs/design/stage7-plan.md, docs/review/stage7.md, smoke_gltfext.sh 본문은 이번 조사에서 읽지 않음(미확인) — 구현 worker가 착수 전 확인 필요
- 조사 파일: stage3/src/glb.rs:12,178-285,374-520,760-1520,1650-1960,2296-2303,2634-2705,2846-2940 (읽음), stage3/src/engine.rs:22-180,660-830,900-1160,1830-1910,2180-2255,2380-2518,4260-4420,4420-4900,5159-5745 (읽음), stage3/tools/make_gltf_fixtures.py:19-62,703-875,876-931 (rg/일부 읽음), stage3/tools/gltf_coverage_probe.py:33-39,151-275,276-372,653-887 (rg/일부 읽음), stage3/scenes/gltf7_scene.js:1-91 (읽음), stage3/smoke_gltf7.sh:1-120 (헤더·초기 셋업 읽음), stage3/scenes/gltfext_scene.js,gltfhard_scene.js,mcp_demo_scene.js: pose/draw 패턴 일부 rg 확인, docs/research/gltf-coverage.md:전체 (읽음), 캐시 GLB 읽기 전용 JSON 파싱: .../stage7/stage3/run/gltf_probe/samples/Fox.glb (1728정점, JOINTS_0=VEC4 u16, WEIGHTS_0=VEC4 f32, IBM 24 MAT4, skin joints 노드2..25, 노드1 mesh0+skin0, 3애니메이션 각21채널 rotation20+translation1, NORMAL 없음, baseColorTexture), 캐시 GLB 읽기 전용 JSON 파싱: .../stage7/stage3/run/gltf_probe/samples/AnimatedMorphCube.glb (24정점, NORMAL/TANGENT/POSITION, targets 2개(NORMAL/POSITION/TANGENT 델타), mesh.weights [0,0], Square LINEAR, input 127 SCALAR, output 254 SCALAR=127키×2타깃, channel node0 path weights), git -C stage8 status --porcelain | wc -l = 0 (조사 시작 시 확인), 미확인(읽지 않음): stage3/src/main.rs, stage3/src/store.rs, docs/design/stage7-plan.md, docs/review/stage7.md, stage3/smoke_gltfext.sh 본문, stage3/smoke_gltfhard.sh 본문

## 후보 B 렌더 품질

### Stage 8 후보 B — 옵트인 GGX PBR + 최대 4 방향광 + 절차적 hemisphere IBL + BLEND 깊이 정렬

Stage 7의 근사 PBR(shininess 보간 Blinn-Phong)은 smoke_gltf7 픽셀 기대값에 고정돼 있어 기본 경로를 바꾸면 기존 스모크가 깨진다. 따라서 새 `hw.kit.pbr({brdf:"ggx", ibl, lights})` 옵트인 모드를 uniform 꼬리(336→480B, 기존 512B 슬롯 정렬 안에 들어감)와 WGSL 균일 분기로 추가해, 모드 0에서는 Stage 7 산술을 한 글자도 바꾸지 않는다. 범위는 Cook-Torrance GGX/Smith-Schlick-GGX/Schlick, 방향광 최대 4개(그림자 맵은 기존 주광 1개만), 큐브맵 없는 절차적 sky/ground hemisphere IBL + Karis EnvBRDF 근사, 그리고 PBR BLEND 드로우의 뷰공간 깊이 역순 정렬이다. 텍스처 기반 equirect/큐브맵 IBL, 다광 그림자, MASK 그림자 캐스팅은 비범위로 명시한다. 4씬 baseline과 smoke_gltf7는 옵트인 기본값으로 md5 불변, 새 smoke_pbr8.sh가 공식 기대 픽셀·정렬 불변성·성능 예산을 검증한다.

**지금 해야 할 근거**
- docs/review/stage7.md 한계 절: PBR 셰이딩이 근사(단일 방향광+앰비언트, 정식 BRDF/IBL/다중광원 없음), BLEND 정렬 없음, 비-OPAQUE 그림자 제외, normal은 파생 TBN — Stage 8의 직접 후속 항목이다.
- stage3/src/engine.rs:352-356 은 roughness에 shininess(128→4)를 선형 보간한 Blinn-Phong이라 금속/거친면 에너지 보존과 Fresnel 거동이 물리적으로 틀리다. Khronos 8/10 렌더 품질의 최대 병목이다.
- smoke_gltf7.sh:381-407 이 근사 공식 픽셀(MR 우 ~153 등)을 고정 검증하므로 기본 경로를 바꾸지 않고 옵트인 분기가 필요하다.
- engine.rs:545 UNIFORM_BYTES=336, engine.rs:1797-1798 slot_align(256 정렬 시 512) 이라 480B까지 버퍼 재할당/스트라이드 변경 없이 다광원+IBL 제어를 넣을 수 있다.
- engine.rs:4834-4857 이 PBR BLEND를 primitive 순서로 그리며 정렬이 없다. 정렬은 단일 BLEND 픽스처(gltf7 t=7)에는 영향이 없어 기존 md5를 지키면서 개선 가능하다.

**범위**
- S8-A 옵트인 GGX BRDF: 새 host op `hw.kit.pbr({brdf:"ggx", ibl:{intensity, sky, ground}, lights:[{dir,color,intensity}, ...]})`. 기본 OFF(모드 0 = Stage 7 근사 경로 비트 동일). WGSL에 `hw_pbr_shade_ggx` 별도 함수를 추가하고 `u.pbr3.x` 균일 분기로만 호출. Cook-Torrance GGX NDF(α=roughness²), Smith-Schlick-GGX 가시성, Schlick Fresnel F0=mix(0.04,base,metallic), 확산=(1-F)(1-metallic)base/π. occlusion은 주광 확산이 아니라 IBL/ambient 항에 적용(물리적으로 정합). MASK/BLEND/emissive/정규맵 로직은 기존 헬퍼 공유.
- S8-B 다중 방향광: 최대 4개. uniform 꼬리에 `pbr3: vec4<f32>`(x=모드 0/1, y=ibl_intensity, z=light_count, w 예약) + 고정 슬롯 4개(각 dir vec4 + color/intensity vec4 = 32B, 총 16+128=144B → 336+144=480B ≤ 기존 slot_align 512). 동적 uniform 배열 인덱싱 없이 4개 고정 필드로 언롤해 Naga/Metal 리스크를 없앤다. 그림자 맵은 기존 `hw.kit.light` 주광 1개만 유지(다광 그림자는 비범위).
- S8-C 절차적 hemisphere IBL-lite: sky(위)/ground(아래) 선형 radiance와 intensity만으로 확산 irradiance = mix(ground, sky, 0.5+0.5*n.y)와 스페큘러는 반사벡터 방향 hemisphere 색 × Karis EnvBRDF 근사(F0*envBRDF.x+envBRDF.y)로 계산. roughness에 따라 sky/ground 반사에 섞고 intensity 0이면 IBL 항 0. 새 텍스처/샘플러/바인드그룹/큐브맵 불필요, 결정론적 순수 산술. 진짜 환경맵 IBL은 비범위.
- S8-D PBR BLEND 정렬: 두 번째 루프(engine.rs:4834-4857)에서 draw 인덱스 목록을 뷰공간 깊이 내림차순(먼 것 먼저)으로 안정 정렬. 메쉬 로컬 AABB 중심을 model 행렬로 변환 후 view depth = dot(center_world - cam.eye, cam.fwd); total_cmp, 동률은 원래 draw 인덱스 오름차순 tie-break로 결정론 보장. 교차 면 내부 정렬은 비범위(문서화). 정렬은 PBR BLEND에 항상 적용하되 단일 프리미티브인 gltf7 t=7은 순서 변화 없음.
- S8-E 비OPAQUE 그림자 정책 명시: BLEND는 기존대로 깊이 패스 제외(engine.rs:4678-4682). MASK도 Stage 8에서는 제외 유지하고 glTF 편차로 문서화(구현 비용 대비 효과 낮음). 대신 새 스모크가 BLEND/MASK가 shadow_on 프레임의 깊이 맵에 기여하지 않음을 픽셀로 검증.
- S8-F 픽스처·스모크·문서: make_gltf_fixtures.py에 `gltf_pbr8_roughness.glb`(금속 roughness 4단 쿼드)와 `gltf_pbr8_blend2.glb`(서로 다른 색의 겹친 BLEND 쿼드 2개) 추가, scenes/pbr8_scene.js + smoke_pbr8.sh(2회 렌더 md5 동일, 공식 기대 픽셀, 정렬 순서 반전 md5 동일, 다광 5개 거부, 모드 OFF=Stage7 md5), README/한계/plan 갱신.

**비범위**
- 텍스처 기반 IBL: equirect/큐브맵 로더, HDR 이미지, BRDF LUT 텍스처 생성, skybox — 파일 포맷·바인드그룹·예산·결정론 리스크가 커서 Stage 9 이후.
- 방향광별 그림자 맵/다중 그림자: 기존 주광 1024² 단일 맵만. 2~4번 광원은 그림자 없음(문서화).
- MASK 알파 컷아웃의 그림자 캐스팅 및 BLEND contact shadow: 깊이 전용 패스에 텍스처 샘플링/UV 버퍼/추가 파이프라인이 필요해 제외(명시적 한계).
- glTF KHR_lights_punctual, KHR_materials_* 확장, point/spot 광원, IBL 사전필터 패스.
- 프래그먼트 단위 OIT/순서 독립 투명(per-pixel linked list, depth peeling), 교차 BLEND 삼각형 정렬.
- glTF cameras 사용, skins, morph targets, TEXCOORD_1+ (Stage 7 유지).
- 기존 4씬 baseline 재촬영(BLESS) 또는 smoke_gltf7 기대값 변경 — 금지.

**변경 지점**
- `stage3/src/engine.rs` (47-60 (U 구조체), 297-358 (hw_pbr_shade), 360-383 (fs3p/fs3p_shadow)): U 꼬리에 pbr3(vec4)와 고정 광원 슬롯 8×vec4(총 144B) 추가, 기존 함수 본문은 그대로 두고 hw_pbr_shade_ggx 별도 함수 및 균일 모드 분기만 추가
- `stage3/src/engine.rs` (545 (UNIFORM_BYTES), 1797-1798 (slot_align)): UNIFORM_BYTES 336→480; 기존 slot_align(=ceil(align) 정렬, Metal 512) 불변 확인용 debug_assert/log 추가
- `stage3/src/engine.rs` (1373-1465 (bgl_pbr/PBR 파이프라인 8종), 1467-1480 (fallback)): 파이프라인/바인드그룹은 변경 없음(셰이더 분기 재사용). 새 variant를 만들지 않는다
- `stage3/src/engine.rs` (2024-2033, 2155-2192 (prelude __light/hw.kit.light), 2300-2320 (host op 등록), 3736-3820 (light_op)): hw.kit.pbr host op + 상태 필드(모드, ibl, lights 최대 4) 추가, JS prelude 노출, 입력 검증(5개 이상·zero dir·범위 밖 거부), 상태 변경 시 1회 로그(PBR8 mode=ggx lights=N ibl=...)
- `stage3/src/engine.rs` (4500-4552 (per-draw uniform 기록)): pbr3/광원 슬롯 144B 기록. GGX OFF면 pbr3.x=0과 0 광원을 써 기존 336B 접두부와 동일 동작 유지
- `stage3/src/engine.rs` (4678-4682 (shadow 비-OPAQUE 제외), 4834-4857 (PBR BLEND 2차 루프)): 제외 유지; BLEND 인덱스 목록을 뷰공간 깊이 역순 안정 정렬 후 그 순서로 draw. 단일 draw면 기존 순서와 동일
- `stage3/src/glb.rs` (728-761 (alphaMode/Cutoff/doubleSided), 1827-1838 (needs_pbr)): 파서 변경 없음. 새 픽스처는 기존 PBR 선택 조건을 그대로 타도록 alphaMode/텍스처 슬롯으로 구성
- `stage3/smoke_gltf7.sh` (327 (PROBES), 381-407 (MR/occlusion 픽셀 기대)): 수정 금지. 옵트인 OFF로 기존 기대값/8프레임 md5가 그대로 PASS해야 함(회귀 게이트)
- `stage3/regress.sh` (162-168 (4씬 목록), 217-260 (baseline 비교), stage3/baseline/manifest.json): 수정 금지. 4씬 PNG md5 불변 검증(BASELINE OK (4))
- `stage3/tools/make_gltf_fixtures.py` (1-40 (헤더·공통 헬퍼), 말미 긍정 픽스처 생성부): gltf_pbr8_roughness.glb, gltf_pbr8_blend2.glb 생성 함수 추가(표준 라이브러리만, 결정론적 바이트)
- `stage3/scenes/gltf7_scene.js` (15-27 (STEPS), 1-14 (헤더 주석)): 수정 금지. 기존 t=0..7 픽스처 의미 유지
- `stage3/README.md` (14 (스모크 목록), 302-345 (Stage 7 PBR 절·한계)): Stage 8 절, hw.kit.pbr API·수식·한계(절차적 IBL, MASK/BLEND 그림자 제외, 교차 BLEND 미정렬) 추가

**구현 단계**
1. 1. 기준선 캡처(변경 전) — stage7 HEAD에서 smoke_gltf7.sh 출력 md5 8개와 regress.sh 결과를 run/stage8_before.log에 보존. UNIFORM_BYTES/slot_align 현재 값을 로그로 확인. [stage3/run/stage8_before.log(신규, ignored)]
2. 2. uniform 확장 + host op — U에 pbr3 + 광원 슬롯 8 vec4 추가(총 480B). Engine 상태에 Pbr8Cfg{mode, ibl:{intensity,sky,ground}, lights:Vec<LightDir>} 추가, hw.kit.pbr host op 검증·로그·prelude 등록. OFF 기본값. per-draw 기록에 144B 추가. [stage3/src/engine.rs]
3. 3. WGSL GGX + 절차적 IBL — hw_pbr_shade_ggx(in, vis) 추가: GGX D, Smith-Schlick-GGX G, Schlick F, 4광원 고정 슬롯 언롤 합산(빈 슬롯은 count로 스킵), hemisphere 확산 + Karis EnvBRDF 스페큘러, occlusion을 IBL에 적용. fs3p/fs3p_shadow는 `if (u.pbr3.x > 0.5)`일 때만 GGX 헬퍼 호출, 기존 경로는 그대로. MASK discard/alpha 반환 순서 유지. [stage3/src/engine.rs]
4. 4. BLEND 깊이 정렬 — 메쉬 로컬 AABB 중심(또는 중심 없으면 draw.pos)을 model로 변환, cam.eye/cam.fwd로 view depth 계산. BLEND draw 인덱스 Vec를 depth descending, total_cmp, tie=index ascending으로 정렬해 2차 루프에서 사용. 로그로 정렬된 인덱스 순서를 debug 빌드에서만 확인. [stage3/src/engine.rs]
5. 5. 픽스처·씬·스모크 — make_gltf_fixtures.py에 roughness 4단 쿼드 GLB와 겹친 BLEND 2쿼드 GLB 추가. pbr8_scene.js는 프레임별 probe(off=Stage7 대조, ggx roughness, 다광 2개, ibl, blend 정렬 정순/역순)를 렌더하고 사용 수치를 PBR8 로그로 남김. smoke_pbr8.sh는 python 공식으로 ±2~3/255 검증, 2회 md5, 5광원 거부, render_ms 비율 기록. [stage3/tools/make_gltf_fixtures.py, stage3/assets/gltf_pbr8_roughness.glb, stage3/assets/gltf_pbr8_blend2.glb, stage3/scenes/pbr8_scene.js, stage3/smoke_pbr8.sh]
6. 6. 단위테스트·문서 — Rust 단위테스트로 hw.kit.pbr 검증(광원 1..4 수용, 5 거부, zero dir 거부, ibl 범위)과 정렬 비교자(깊이 동률 tie-break, 단일 draw 불변) 추가. README/한계/stage8-plan 갱신, review는 검수 후. [stage3/src/engine.rs, stage3/README.md, docs/design/stage8-plan.md(신규)]

**검증**
- 워크트리 클린(조사 후): reviewer 실행: `git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage8 status --porcelain | wc -l` (이 하위에이전트는 shell 권한 거부로 실행 불가 — 미확인) → 출력 = 0
- 기존 4씬 baseline md5 불변: stage3에서 `cargo build --release --bins --examples && bash regress.sh` → 마지막 줄 `BASELINE OK (4)`; baseline/manifest.json 4씬(kit 120, gltf 48, postfx 120, texlight 24) 모든 PNG md5 일치
- Stage 7 PBR 스모크·기존 스모크 회귀 없음: `bash smoke_gltf7.sh`, `bash smoke_gltfext.sh`, `bash smoke_gltf.sh`, `bash smoke_gltfhard.sh`, `bash smoke.sh`, `bash smoke_scenefinish.sh`, `bash smoke_multitex.sh`, `bash smoke_postfx.sh`, `bash smoke_texlight.sh`, `bash tear/run.sh --node` → 전부 OK; smoke_gltf7 8/8 PNG md5가 1단계 before 로그와 동일하고 MR 우 ~153 등 기존 기대값 불변
- 단위테스트: `cargo test --release` → 기존 20 passed 유지 + 신규 테스트 모두 pass, 0 failed
- 새 PBR8 기능·픽셀·결정론: `bash smoke_pbr8.sh` (scenes/pbr8_scene.js, 320x240, ~10프레임, 2회 렌더) → 마지막 줄 `PBR8 SMOKE OK`; 2회 10/10 PNG md5 동일; GGX 기대 픽셀(구면/쿼드 공식) 각 채널 ±3/255; roughness 0.1→1.0에서 스페큘러 피크 단조 감소; 다광 2개 합산 = 단일광 합 공식 ±3; IBL sky≠ground에서 위/아래 법선 픽셀 차 ≥20/255, intensity 0이면 IBL 기여 0; GLTF_PBR8 로그 1회/변경
- BLEND 정렬 불변성·비OPAQUE 그림자 제외: smoke_pbr8.sh 내 정렬 probe 2프레임(near→far draw 순서 vs far→near 순서) + shadow on/off BLEND 수신면 프레임 → 두 프레임 디코드 픽셀 차 0 또는 PNG md5 동일(깊이 순서가 그리기 순서를 이김); 겹침 중심 픽셀이 두 표면 선형 합성 공식 ±3/255; shadow on/off에서 BLEND 커버 픽셀 동일(깊이 맵 미기여)
- 성능 예산: 같은 pbr8 씬에서 `brdf:"ggx"` 프레임과 모드 OFF(Stage 7 근사) 프레임의 result.json render_ms를 동일 실행에서 비교(320x240, 10프레임) → GGX render_ms ≤ 2.0 × 모드 OFF render_ms (동일 머신, 같은 프레임 수); 텍스처 예산 증가 0B(신규 픽스처 텍스처 제외)
- 입력 거부·로그: smoke_pbr8.sh에서 create_session으로 광원 5개·zero dir·범위 밖 intensity 요청 제출 → 각각 명시적 에러 응답, 호스트 프로세스 생존, 데몬 로그에 PBR8 로그가 설정 변경당 1회

**리스크**
- uniform 480B 추가로 slot_align이 512→1024로 커져 버퍼 스트라이드/크기 변경 → macOS Metal min_uniform_buffer_offset_alignment=256 가정(미확인, 실측 필요). 480≤512라 stride 불변 기대. 구현 시 slot_align assert/로그로 확인하고 기준선과 다르면 중단·보고.
- 균일 분기 추가가 기존 Stage 7 경로 산술을 미세 변경 → 기존 hw_pbr_shade 본문 무수정, 새 함수 별도 추가. OFF 프레임 md5가 before 로그와 같은지 smoke가 게이트. 실패 시 2회 조사 후 분기 형태 재설계(파이프라인 분리)로 전환.
- WGSL uniform 배열 동적 인덱싱이 Metal/Naga에서 컴파일 실패 → 광원 4슬롯을 고정 vec4 필드로 두고 언롤한 정적 인덱스만 사용(동적 인덱싱 없음).
- 정렬이 Khronos AlphaBlendModeTest 프로브 결과를 바꿔 Stage 7 8/10이 흔들림 → 프로브는 커버리지/비배경 기준이고 정렬은 렌더 결과 개선이므로 8/10 유지 기대(가정). 구현 후 gltf_coverage_probe.py 재실행, 8/10 미만이면 정렬을 opt-in 플래그로 격리.
- f32 정렬 비결정론/동률 → total_cmp + draw 인덱스 tie-break, 입력 순서 외 난수·시간 없음; 2회 렌더 md5로 검증.
- 절차적 IBL을 '진짜 IBL'로 오인 → docs/README에 hemisphere+Karis 근사라고 명시, 미검증·한계 절에 기재. 사용자가 텍스처 환경맵을 요구하면 범위 재승인.

**합격 기준**
- engine.rs 구조 특정: U 47-60, PBR 셰이더 297-358, 파이프라인/bgl 1373-1465, uniform 기록 4500-4552, shadow 제외 4678-4682, BLEND 루프 4834-4857, slot_align 1797-1798을 근거로 설계가 연결됨
- 기본 OFF에서 `bash regress.sh` → `BASELINE OK (4)` 및 smoke_gltf7.sh 8프레임 md5·기대 픽셀 불변
- GGX 픽셀이 Python 참조 공식과 ±3/255 이내, roughness 단조성·Fresnel 거동·다광 합산·IBL sky/ground 반응·intensity 0 기여 0 검증
- BLEND 정렬: 정순/역순 그리기 순서에서 동일 픽셀(md5), 겹침 합성 공식 ±3/255, 비OPAQUE 그림자 미기여 확인
- deterministic: 새 스모크 2회 렌더 전 프레임 md5 일치
- 성능: GGX render_ms ≤ 2.0× OFF render_ms(320x240 동일 실행 비교), 텍스처 예산 증가 0B
- 입력 검증: 광원 >4·zero dir·범위 밖 값 명시적 거부, PBR8 로그 변경당 1회
- 신규 산출물 파일 존재: assets/gltf_pbr8_roughness.glb, assets/gltf_pbr8_blend2.glb, scenes/pbr8_scene.js, smoke_pbr8.sh, docs/design/stage8-plan.md, 갱신된 README
- 조사 후 git status --porcelain 줄 수 = 0 (reviewer 실행 결과로만 주장)

**규모/의존성**
- 규모: engine.rs 약 200~280줄(WGSL GGX+IBL 80~110, uniform/광원 기록 35, host op 검증·prelude·로그 80, 정렬 30, 단위테스트 50), 픽스처 생성기 ~120줄, pbr8_scene.js ~120줄, smoke_pbr8.sh ~350줄, 문서 ~80줄. 합계 약 850~1000줄. worker 1명 순차 1~2일, 위험 중간(셰이더/정렬).
- 의존성: 새 Rust crate 없음 (기존 wgpu 31, jpeg-decoder, 기존 shader 모듈 재사용); 기존 python3 표준 라이브러리(make_gltf_fixtures.py, smoke 파싱); 기존 PNG/TEXTURE/GLTF 로그 형식 불변, 새 TEXTURE 업로드 없음(신규 GLB 픽스처 자체 텍스처 제외)
- 열린 질문: 승인: 새 API 이름/형태 `hw.kit.pbr({brdf:"ggx", ibl:{intensity, sky, ground}, lights:[...]})`를 그대로 써도 되는지, 아니면 `hw.kit.light` 확장(`lights` 배열)으로 통합할지.; 승인: Stage 8에서 진짜 텍스처/큐브맵 IBL을 제외하고 절차적 hemisphere IBL로 제한하는 범위 선택.; 승인: BLEND 정렬을 항상 켤지(단일 픽스처 md5 불변 전제) 또는 `hw.kit.pbr` 옵트인 안에만 가둘지.; 승인: MASK 그림자 캐스팅을 Stage 8 비범위로 둘지(현재 MASK/BLEND 모두 그림자 제외 유지).
- 조사 파일: stage3/src/engine.rs:46-60,257-383,536-559,667-703,741-779,860-896,1373-1480,1780-1815,2017-2033,2153-2195,2240-2320,3736-3820,4439-4465,4465-4555,4640-4900,5012-5050,5360-5450, stage3/src/glb.rs:106-170,720-770,800-865,1795-1865,2443-2563, stage3/src/main.rs:1-24,251-255,420,759-777,837, stage3/src/store.rs (존재 확인, TEXTURE_CAP_BYTES 참조), stage3/README.md:14,76-79,110,125,168,199-213,296-345, stage3/regress.sh:1-120,160-260, stage3/smoke_gltf7.sh:1-40,327,381-407, stage3/smoke_scenefinish.sh:1-90, stage3/smoke_multitex.sh:1-40, stage3/scenes/gltf7_scene.js:1-92, stage3/baseline/manifest.json (4씬 kit/gltf/postfx/texlight 항목), stage3/tools/make_gltf_fixtures.py:1-40, docs/design/stage7-plan.md 전편, docs/design/webgpu-daemon-design.md (Stage 8 로드맵 없음 확인), docs/review/stage7.md 전편(한계 절 포함), docs/design/stage5-plan.md / stage6-plan.md (존재 확인, 미정독), docs/review/stage5.md / stage6.md / stage6-hardening.md (존재 확인, 미정독), 확인 불가: git status --porcelain (하위에이전트 shell 권한 거부) — reviewer 실행 필요

## 후보 C 실사용 확장

### Stage 8 후보 C: 측정 기반 성능 정리, 실사용 텍스처/확장 최소 세트, MCP 실사용 경로 강화

Stage 7 완료 후 실사용에서 남은 비용은 프레임마다 반복되는 작업(journal 저장, CPU 임시 할당, readback 동기 대기, PNG 인코딩)과 glTF 이미지/확장 커버리지, MCP 폴링·문서의 낡은 안내다. 이 계획은 먼저 opt-in 성능 계측과 기준선을 만들고, 출력이 변하지 않는 최적화 3개(진행 journal 쓰기 제한, 프레임 scratch 재사용, MCP status long-poll·중복 connect 제거)만 적용한다. 텍스처는 새 의존성 0인 JPEG CMYK를 채택하고, WebP는 EXT_texture_webp와 함께 라이선스·빌드 확인을 전제로 포함하되 KTX2/Basis는 비용 대비 근거 부족으로 Stage 9로 미룬다. 확장은 전역 거부를 화이트리스트로 바꾸고 KHR_materials_emissive_strength와 KHR_texture_transform(TEXCOORD_0 한정)만 수용하며, TEXCOORD_1과 skins/morph는 건드리지 않는다. 마지막으로 기존 4씬 baseline·Khronos 8/10·GPL/THIRD-PARTY 고지를 유지한 채 MCP 도구 설명과 Stage 8 데모를 추가한다.

**지금 해야 할 근거**
- Stage 7로 렌더 품질은 8/10에 도달했지만 성능은 result.json의 render_ms/encode_ms 총합만 있고 프레임 내부(제출/readback/PNG/journal) 분해가 없어 어디를 최적화할지 측정 근거가 없다 (main.rs:416-418, 446).
- 프레임 경로에 명확한 저비용 낭비가 보인다: 진행 콜백이 매 프레임 jobs.json을 pretty JSON으로 atomic 재작성하고(main.rs:333-346, engine.rs:2826), do_render가 매 프레임 vertices/draws/uniform/row-copy Vec을 새로 만들며(engine.rs:4409-4438, 4500, 4651, 4968-4978), readback은 map_async 후 매 프레임 device.poll Wait로 CPU를 블로킹한다(engine.rs:4948-4979).
- 이미지 포맷은 JPEG CMYK를 jpeg-decoder가 디코드해도 엔진이 non-RGB24/L8로 명시적 거부하고(engine.rs:3421-3455), WebP/KTX2와 모든 extensions는 전역 거부다(glb.rs:383-384, 598-603). Khronos 10종에는 extensions가 0/10이지만(gltf-coverage.md:66-73) 실제 에셋의 texture transform/emissive strength 빈도는 별도 근거가 없어 최소 비용 확장부터 넣는 것이 맞다.
- MCP 공개 표면이 Stage 7 기능을 반영하지 못한다: hwaro_render 설명이 hw.canvas/hw.tri 같은 원시 op만 안내하고(mcp.rs:137-146), status 폴링은 100ms sleep 예제이며(mcp_client.rs:250-264) 매 호출이 ensure_daemon probe와 daemon_once로 unix socket을 2회 연결한다(mcp.rs:491-548). 실측에서도 hwaro_status 441ms가 렌더+인코딩 378ms보다 63ms 컸다(stage3/README.md:42-45).
- 저사양/다른 환경 검증 공백이 남아 있다: Apple M1/Metal만 실측, 128MiB 예산은 M1 16GB 기준이며 8GB 등은 미검증(docs/review/stage7.md 미검증·한계, docs/research/webgpu-lowspec-mac.md). 이번 범위의 bench는 같은 M1에서 회귀 수치를 고정하는 데 그치고 타 기기는 명시적으로 미검증으로 남긴다.

**범위**
- C1 성능: opt-in HWARO_PERF 계측(프레임 단계별 누적: submit/readback_wait/copy/png_encode), 고정 benchmark 도구(stage3/tools/bench_perf.py), 최적화 3개 — (1) jobs.json 진행 저장 throttle+종료 시 flush, (2) do_render 프레임 scratch 버퍼 재사용으로 할당 제거, (3) hwaro_status 선택적 wait_ms long-poll 및 MCP daemon 호출의 중복 connect 제거.
- C2 이미지: JPEG CMYK32→RGBA8 변환 추가(새 의존성 0, jpeg-decoder 기존 crate), EXT_texture_webp 기반 WebP 디코드(새 pure-Rust 디코더 1개, 라이선스 확인 전제), KTX2/Basis는 명시적 에러 유지 및 Stage 9 후보 문서화.
- C3 glTF 확장: extensionsUsed/Required 화이트리스트(허용: KHR_materials_emissive_strength, KHR_texture_transform, EXT_texture_webp), KHR_materials_emissive_strength(emissiveStrength>0)와 KHR_texture_transform(TEXCOORD_0만, offset/rotation/scale 적용) 지원, 알 수 없는 확장 및 허용 객체 밖 사용은 계속 명시적 거부.
- C4 MCP/문서: hwaro_render 도구 설명을 hw.kit/glTF/PBR까지 일관되게 갱신, wait_ms 사용 예시와 Stage 8 데모 씬(scenes/mcp_stage8_scene.js) 추가, README/stage3 README/THIRD-PARTY-NOTICES/AGENTS 상태 갱신.
- 공통: 기존 4씬 baseline md5, 기존 모든 스모크, Khronos 10종 8/10(Fox skins·AnimatedMorphCube morph 실패 유지), 옵트인 원칙(새 기능은 해당 기능을 쓰는 에셋에서만 동작)을 유지한다.

**비범위**
- KTX2/Basis Universal, Draco/meshopt 압축, external URI, sparse accessor, 비삼각형 primitive.
- TEXCOORD_1+ 및 다중 UV 세트: 모든 파이프라인의 정점 레이아웃/WGSL 입력을 바꿔야 하고 Khronos 10종 실패 2종(skins/morph)과 무관하며 실수요 근거가 없어 제외.
- skins(JOINTS_0/WEIGHTS_0), morph targets/weights 애니메이션: Stage 7의 실패 2종과 겹치지 않는 범위라는 조건에 따라 제외.
- 정식 metallic-roughness BRDF/IBL/다중광원, alpha BLEND 정렬, 그림자 PCF 개선, PNG 압축 방식 변경(출력 md5를 바꿈), ffmpeg 파이프라인 변경, GPU readback 이중 버퍼링/병렬 PNG 인코딩(결정론·자기검사 위험).
- 다른 OS/GPU(저사양·Intel Mac·Linux) 실측, 크로스플랫폼 배포 바이너리, CI 서비스 설정.

**변경 지점**
- `stage3/src/main.rs` (333-346): progress 콜백이 매 프레임 st.save_jobs()를 호출하는 부분을 throttle(10프레임 또는 250ms)로 바꾸고 job 종료·실패·취소 시 무조건 flush; HWARO_PERF 결과를 result.json 선택 필드로 기록.
- `stage3/src/main.rs` (377-446): render_ms/encode_ms/elapsed_ms 및 RENDER END 로그 형식 유지, opt-in perf 누적치만 추가.
- `stage3/src/store.rs` (save_jobs(), Params, Job): save_jobs 호출 빈도 제어용 helper(또는 dirty/force 인자)와 진행 저장 단위 테스트 추가; pretty JSON/atomic write 동작은 그대로.
- `stage3/src/engine.rs` (2825-2826, 4354, 4409-4438, 4500, 4651, 4968-4978, 5098-5108): do_render의 vertices/draws/uniform/row-copy/rgba 임시 Vec을 Engine 또는 Canvas 재사용 버퍼로 교체(바이트 동일); submit/readback poll/copy/png_encode 단계 타이머 추가(opt-in).
- `stage3/src/engine.rs` (3421-3459, 3463-3470): decode_jpeg에 CMYK32→RGB(A) 변환 arm 추가, decode_image에 WebP mime/확장 경로 추가; 기존 RGB24/L8 및 실패 메시지 호환 유지.
- `stage3/src/glb.rs` (383-384, 598-603, 663-668, 720-727): 전역 extensionsUsed/Required 거부를 알려진 확장 화이트리스트로 교체; image/webp는 EXT_texture_webp를 통해서만 허용(기존 image/webp mime 음성은 유지); KHR_texture_transform 검증(texCoord는 0만), KHR_materials_emissive_strength 파싱 및 factor>1 허용.
- `stage3/src/glb.rs` (974-975, 1698-1723, 1822): TEXCOORD_0 단일 UV 채널 구조를 유지한 채 텍스처별 transform 파라미터를 Prim/TexUse에 전달; TEXCOORD_1은 계속 명시적 거부.
- `stage3/src/mcp.rs` (134-146, 290-383, 491-558): hwaro_render 설명에 hw.kit/glTF/PBR 안내 추가; hwaro_status에 선택적 wait_ms(기본 0) 추가; ensure_daemon+daemon_once 중복 connect를 단일 connect+실패 시 재시도로 정리.
- `stage3/examples/mcp_client.rs` (250-264): hwaro_status 폴링에 wait_ms 옵션을 사용하는 경로를 추가해 폴 횟수/벽시간을 로그로 남김(기본 동작·산출물 md5 유지).
- `stage3/tools/bench_perf.py` (신규): 고정 씬(키트 120프레임 640x480 postfx/kit, glTF 8종 1프레임, MCP 48프레임)을 5회 실행해 result.json/daemon.log에서 render_ms·encode_ms·단계별 perf·peak RSS를 수집하고 기준선 JSON과 비교 출력.
- `stage3/tools/make_gltf_fixtures.py` (461-465, 561-570, 900-910): 고정 base64 상수 JPEG처럼 CMYK JPEG·WebP·KHR 확장 픽스처(작은 합성/고정 바이트)를 결정적으로 생성; 생성 출처·md5를 assets/README.md에 기록.
- `stage3/smoke_mcp.sh, stage3/scenes/mcp_demo_scene.js` (smoke_mcp.sh 전체, mcp_demo_scene.js:1-30): 기존 데모와 기대 md5는 유지하고 wait_ms 사용 경로만 검증; 별도 smoke_mcp8.sh와 scenes/mcp_stage8_scene.js로 Stage 8 데모(JPEG CMYK/PBR/확장) 추가.
- `README.md, stage3/README.md, THIRD-PARTY-NOTICES.md, AGENTS.md` (README.md:77-91,162-163,181; stage3/README.md:40-48,295-320; THIRD-PARTY-NOTICES.md:15-25): MCP 도구 설명·wait_ms·Stage 8 데모·성능 수치·한계(KTX2/TEXCOORD_1 유지)·새 의존 라이선스 고지 갱신.

**구현 단계**
1. 1. 기준선·계측 먼저 확정 — 구현 전 현재 M1에서 bench_perf.py 초안을 실행해 render_ms/encode_ms/elapsed_ms와 프레임당 비용을 저장한다. engine.rs do_render에 HWARO_PERF=1일 때만 켜지는 Instant 누적(submit 전 encoder 준비, queue.submit→poll 완료, row copy, encode_png)을 넣고 result.json의 선택 필드로 노출한다. 후보 병목 목록과 측정 수단을 문서화한다: (a) 매 프레임 progress 저장(main.rs:333-346, store.rs save_jobs), (b) do_render CPU 임시 할당·row copy(engine.rs:4409-4438,4500,4651,4968-4978), (c) 매 프레임 blocking readback poll(engine.rs:4948-4979), (d) sync PNG 인코딩(engine.rs:5098-5108), (e) 잡 종료 ffmpeg 서브프로세스(engine.rs:5686-5708), (f) 잡마다 Engine 재생성으로 glTF 텍스처 재디코드·재업로드(main.rs:348-356), (g) MCP status 폴링 100ms sleep+이중 connect(mcp_client.rs:250-264, mcp.rs:491-548). [stage3/src/engine.rs, stage3/src/main.rs, stage3/tools/bench_perf.py]
2. 2. 최적화 3개 적용(출력 불변) — (O1) 진행 저장 throttle: 10프레임마다 또는 250ms마다 1회만 save_jobs, job done/failed/canceled 직전 강제 flush; 예상 효과: 1200프레임 기준 journal write 1200→≤122회(가정: APFS에서 수백 ms대 절감, 짧은 48프레임 잡은 효과 작음). (O2) 프레임 scratch 재사용: Canvas/Engine에 vertices Vec<u8>, uniform scratch, rgba Vec, draws 임시 Vec을 보관해 clear 후 재사용; 바이트·순서·압축 설정은 그대로; 예상 효과: 프레임당 heap alloc (draws 수+4)회 제거, 640x480에서 1~3%·다수 draw/4K에서 더 큼(가정). (O3) MCP status long-poll: hwaro_status에 wait_ms(0..=5000, 기본 0) 추가해 데몬/프록시가 상태 변화까지 대기, daemon_call에서 ensure_daemon probe+daemon_once 이중 connect를 단일 connect로 축소; 예상 효과: 48프레임 데모의 hwaro_status 441ms→약 380ms대 및 폴 횟수 1회, 호출당 socket connect 2→1(가정). [stage3/src/main.rs, stage3/src/store.rs, stage3/src/engine.rs, stage3/src/mcp.rs, stage3/examples/mcp_client.rs]
3. 3. JPEG CMYK + WebP 최소 지원 — decode_jpeg에 jpeg-decoder의 CMYK32 arm을 추가해 Adobe/일반 CMYK 규약을 픽스처 픽셀로 검증하고 RGBA8로 변환한다(새 의존성 0). WebP는 후보 crate(image-webp, pure Rust)의 라이선스·빌드 확인 후 Cargo.toml/Cargo.lock에 1개 추가, decode_image에 image/webp를 연결하되 glb.rs에서 image/webp는 EXT_texture_webp 확장이 있는 texture만 허용한다(직접 mime은 기존 neg_webp_mime처럼 거부 유지). 업로드·예산·중복제거 규칙은 기존 PNG/JPEG와 동일(RGBA8, 같은 밉/예산 계산). KTX2는 명시적 에러 유지. [stage3/src/engine.rs, stage3/src/glb.rs, stage3/Cargo.toml, stage3/Cargo.lock, stage3/tools/make_gltf_fixtures.py]
4. 4. 소형 glTF 확장 화이트리스트 — glb.rs 전역 extensionsUsed/Required 거부를 허용 목록 기반으로 바꾼다(허용: KHR_materials_emissive_strength, KHR_texture_transform, EXT_texture_webp). KHR_materials_emissive_strength는 emissiveFactor에 multiplier를 곱해 uniform pbr1에 전달(범위 0 이상 유한수), KHR_texture_transform은 textureInfo.extensions에서 offset/rotation/scale을 검증해 TexUse에 저장하고 셰이더 또는 CPU UV 변환으로 적용(texCoord는 0만 허용, 다른 texCoord는 명시적 거부 유지). 허용 객체(재질 확장/텍스처 확장/textureInfo 확장) 밖의 extensions와 알 수 없는 이름은 계속 에러. [stage3/src/glb.rs, stage3/src/engine.rs]
5. 5. 픽스처·스모크·문서 — make_gltf_fixtures.py에 CMYK JPEG, EXT_texture_webp, emissive strength, texture transform 픽스처와 확장 음성(미지원 확장/잘못된 texCoord/허용 밖 위치)을 추가한다. smoke_image8.sh 또는 smoke_gltf8.sh로 픽셀·로그(TEXTURE format, GLTF_PBR)를 검증하고 기존 smoke_gltfext.sh의 neg_webp_mime를 포함한 음성 세트가 그대로 실패하는지 확인한다. mcp.rs 도구 설명을 hw.kit/gltf/PBR/Stage 8 예시로 갱신하고 scenes/mcp_stage8_scene.js + smoke_mcp8.sh를 추가한다. README/AGENTS/stage3 README/THIRD-PARTY-NOTICES/assets README에 수치·한계·라이선스를 반영하고 Khronos 재프로브는 8/10 동일을 docs/research/gltf-coverage.md에 기록한다. [stage3/tools/make_gltf_fixtures.py, stage3/smoke_gltf8.sh, stage3/smoke_mcp8.sh, stage3/scenes/mcp_stage8_scene.js, README.md, stage3/README.md, THIRD-PARTY-NOTICES.md, AGENTS.md]

**검증**
- 작업 트리 청결(조사 단계): git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage8 status --porcelain | wc -l → 출력 0. 조사 시작 시 0과 HEAD 692a812을 확인했고, 조사 중에는 읽기 도구만 사용해 같은 값이 유지되어야 한다.
- 기존 기능·baseline 불변: cd stage3 && cargo build --release --bins --examples && cargo test --release && bash regress.sh && for s in smoke.sh smoke_postfx.sh smoke_texlight.sh smoke_multitex.sh smoke_scenefinish.sh smoke_gltf.sh smoke_gltfext.sh smoke_gltfhard.sh smoke_gltf7.sh smoke_mcp.sh; do bash $s || exit 1; done → cargo test 0 failed(기존 20개+신규 통과), regress.sh가 정확히 'BASELINE OK (4)'이고 baseline/manifest.json 4씬 PNG md5 불변, 모든 스모크 마지막 줄 OK, smoke_mcp.sh가 'MCP SMOKE OK pass=10 fail=0' 및 기존 산출 MP4/PNG md5 유지.
- 성능 기준선 대비 개선 및 회귀 상한: python3 stage3/tools/bench_perf.py --runs 5 --out stage3/run/perf_stage8.json (구현 전 baseline JSON과 비교; HWARO_PERF=1로 단계별 누적 수집) → 고정 640x480 120프레임 씬의 render_ms 중앙값이 구현 전 대비 10% 이상 감소(가정 임계값, baseline 측정 후 확정), 어떤 고정 씬도 render_ms가 3% 초과 악화되지 않음, 모든 생성 PNG md5가 이전과 동일, 48프레임 잡에서 jobs.json 저장 횟수 로그 <= ceil(48/10)+2=7회(또는 250ms throttle 시 같은 상한) 및 mcp_client의 hwaro_status 폴 횟수 1회·wall_ms 중앙값이 441ms에서 감소.
- JPEG CMYK·WebP 렌더와 거부 경계: bash stage3/smoke_gltf8.sh (새 픽스처 렌더·음성 검사) 및 cargo test --release decode_jpeg_cmyk/webp 단위 테스트 → CMYK JPEG 픽스처 baseColor 픽셀이 기대 RGB 허용오차(예: ±8) 내이고 TEXTURE format=Rgba8UnormSrgb 로그 생성, EXT_texture_webp 픽스처가 RGBA8로 렌더, 확장 없는 image/webp mime와 KTX2는 여전히 명시적 에러, 새 스모크 마지막 줄 'GLTF8 SMOKE OK'.
- 확장 화이트리스트와 Khronos 커버리지 유지: cargo test --release && bash stage3/smoke_gltf7.sh && python3 stage3/tools/gltf_coverage_probe.py --no-build (캐시 사용) → emissive_strength/texture_transform 픽스처 픽셀·로그 검증 통과, 허용 밖 확장·texCoord!=0 음성이 모두 실패, Khronos 10종 요약이 covered 8, failed 2(Fox skins, AnimatedMorphCube morph targets/weights) 그대로.
- MCP 경로·문서·공개 고지: bash stage3/smoke_mcp8.sh && git diff --check && rg -n 'KTX2|TEXCOORD_1|WebP|CMYK|license|MIT|Apache' README.md stage3/README.md THIRD-PARTY-NOTICES.md → 새 MCP8 스모크 OK, 기존 smoke_mcp.sh pass=10 fail=0, THIRD-PARTY-NOTICES 표의 직접 의존 목록이 stage3/Cargo.toml과 일치하고 WebP crate 라이선스·저작권 고지가 추가되며 KTX2/TEXCOORD_1 미지원이 README와 stage3 README에 일관되게 남는다.

**리스크**
- 측정 없이 최적화해 엉뚱한 병목을 손댈 수 있음 → 1단계에서 HWARO_PERF 단계별 누적과 bench 기준선을 먼저 저장하고, 기대 효과가 확인되지 않은 항목은 적용하지 않는다. readback 병렬화·PNG 압축 변경은 측정상 지배적이고도 출력 동일성을 보장할 수 있을 때만 별도 후보로 올린다.
- 최적화가 결정론·baseline md5를 깨뜨릴 수 있음 → O1/O2/O3 모두 아티팩트 바이트를 바꾸지 않는 범위로 제한하고, PNG 압축 설정·draw 순서·ffmpeg 인자를 건드리지 않으며 regress.sh와 모든 스모크 md5로 확인한다.
- 확장 화이트리스트가 미지원 확장을 조용히 통과시킬 수 있음 → 허용 이름·허용 객체 표를 코드 상수로 두고, 알 수 없는 확장/허용 밖 위치/잘못된 texCoord를 모두 음성 테스트로 고정한다.
- WebP 디코더 crate 라이선스·유지보수·네이티브 빌드 이슈를 오프라인에서 확인하지 못함(가정) → 착수 첫 단계에서 crate LICENSE/Cargo metadata를 대조해 MIT/Apache/BSD 호환·pure Rust임을 확인한 뒤에만 추가한다. 부적합하면 WebP를 빼고 CMYK+확장만 낸다(중단 조건).
- CMYK 변환 규약(Adobe 반전 여부)이 틀리면 색이 반전될 수 있음 → CMYK32 샘플 픽스처를 두고 기대 RGB 허용오차 테스트를 먼저 작성하며, 규약 차이는 변환 함수 한 곳에서만 수정한다.
- Stage 8 범위가 커져 검수 부담이 커짐 → C1(성능+계측)과 C2/C3(이미지+확장)을 논리 커밋/단위로 분리하고, KTX2/TEXCOORD_1/readback 병렬화는 명시적으로 비범위로 둔다. 2회 연속 검증 실패 시 해당 하위 단위를 되돌리고 나머지만 제출한다.

**합격 기준**
- 조사 종료 시 git status --porcelain | wc -l == 0, HEAD == 692a812이며 조사 중 파일 수정·네트워크 다운로드·설치·커밋 0건.
- stage3/tools/bench_perf.py --runs 5가 고정 씬의 render_ms/encode_ms/HWARO_PERF 단계별 수치/peak RSS를 JSON으로 산출하고, 구현 전후 비교에서 120프레임 640x480 씬 render_ms 중앙값 ≥10% 감소, 어떤 고정 씬도 >3% 악화 없음, 모든 PNG md5 동일.
- jobs.json 저장이 프레임마다가 아니라 throttle되어 48프레임 잡에서 저장 호출 ≤7회이고 종료 상태에서 최신 frames_done이 디스크에 남는다(단위 테스트+로그).
- hwaro_status가 선택적 wait_ms를 수용(기본 0에서 기존 응답 동일)하고 smoke_mcp의 48프레임 잡에서 폴 1회·status wall_ms 감소, 기존 'MCP SMOKE OK pass=10 fail=0'와 산출물 md5 유지.
- CMYK JPEG와 EXT_texture_webp 픽스처가 render_ok이고 픽셀·TEXTURE 로그 검증을 통과하며, 확장 없는 image/webp와 KTX2는 명시적 에러로 남는다.
- KHR_materials_emissive_strength·KHR_texture_transform(texCoord 0) 픽스처 통과, 허용 밖/알 수 없는 확장과 texCoord 1은 거부, Khronos 10종은 8/10(Fox·AnimatedMorphCube 실패) 유지.
- regress.sh 'BASELINE OK (4)', cargo test 0 failed, 기존 스모크 10종 전부 OK, stage3/README·README·THIRD-PARTY-NOTICES·AGENTS가 실제 수치·의존성·한계와 일치.
- 산출물 파일: 수정/신규 소스(stage3/src/{engine,glb,main,mcp,store}.rs), stage3/Cargo.toml+Cargo.lock, stage3/tools/{bench_perf.py,make_gltf_fixtures.py}, 새 스모크/씬/픽스처, 갱신 문서와 측정 JSON(stage3/run/perf_stage8.json은 ignored 로그).

**규모/의존성**
- 규모: 약 700~1,050 LOC(engine.rs ~140, glb.rs ~180, main/store ~50, mcp/mcp_client ~80, WebP decode/tests ~120, fixtures ~100, bench/smoke 스크립트 ~200) + 문서 ~80줄. worker 1명 순차 구현 기준 중간 규모이며, WebP를 중단 조건으로 제외하면 약 550~800 LOC로 줄고 1회 구현+1회 검수 패스로 마무리 가능(가정).
- 의존성: 기존 직접 의존(변경 없음, 라이선스는 THIRD-PARTY-NOTICES.md:15-25): psychoscript =0.9.0 MIT, psychoscript-std =0.7.0 MIT, wgpu 31.0.1 MIT OR Apache-2.0, pollster 0.4 MIT OR Apache-2.0, png 0.18.1 MIT OR Apache-2.0, jpeg-decoder 0.3 MIT OR Apache-2.0, serde/serde_json 1 MIT OR Apache-2.0.; JPEG CMYK: 새 crate 0. 기존 jpeg-decoder 0.3에 CMYK32 PixelFormat이 노출된다는 전제(가정 — 오프라인 crate 소스 미확인). 디코드 비용은 RGB24와 같은 단일 패스+CPU 채널 변환, 업로드 비용은 RGBA8 동일, 구현 ~40-60 LOC+픽스처·단위테스트. 실사용 표본 10종의 CMYK 빈도는 0(미확인/근거 없음)이나 새 의존성 없이 결함 메시지를 기능으로 바꾸는 최저비용 항목.; WebP: 후보 image-webp(pure Rust, 라이선스 MIT OR Apache-2.0로 가정 — 착수 시 Cargo.lock/LICENSE 대조 필요). 대안 image crate(webp feature, 무겁고 전이 의존 증가) 또는 webp crate(libwebp C, BSD-3-Clause+네이티브 빌드). 디코드 비용은 PNG와 유사하거나 느릴 수 있고(가정), 업로드는 기존 RGBA8 그대로라 GPU 메모리 절감은 없음. glTF 표준상 EXT_texture_webp 확장이 필요해 파서 변경 ~100 LOC 포함, 합계 ~150-220 LOC. 새 crate 채택 시 THIRD-PARTY-NOTICES.md:15-25 표와 README.md:181에 라이선스·저작권 1행 추가.; KTX2: ktx2 컨테이너 + basis-universal 트랜스코더(각각 MIT/Apache-2.0, Apache-2.0으로 가정 — 오프라인 미확인, C++/네이티브 빌드 위험)가 필요. BC7/ASTC 등 압축 텍스처로 2048² 기준 16MiB→4MiB 수준 GPU 메모리·업로드 절감 가능(가정)하지만 M1 포맷 feature/트랜스코드 시간·밉 처리·예산 계산 변경으로 ~500+ LOC, Khronos 10종 확장 0/10(gltf-coverage.md:66-73)이라 이번 Stage에서는 채택하지 않음.; 확장(KHR_materials_emissive_strength, KHR_texture_transform, EXT_texture_webp)은 새 crate 0, 기존 serde_json 파서·기존 uniform/WGSL 수정만으로 처리. 라이선스 변경은 WebP crate 1건 외 없음.
- 열린 질문: WebP를 Stage 8에 포함할지, 아니면 CMYK만 넣고 WebP를 Stage 9로 미룰지: 권장안은 착수 시 image-webp 라이선스·pure-Rust 빌드를 확인하면 포함, 확인 실패 시 즉시 제외(중단 조건).; 성능 합격 임계값 10%/3%는 가정이다. 1단계 baseline 실측 후 실제 지배 병목이 journal이 아니면 O1 대신 계측된 항목으로 교체할지 메인이 확정한다.; hwaro_status wait_ms의 이름·최대값·기본값(0)이 기존 MCP 클라이언트 호환에 문제없는지 확정 필요(추가 필드는 응답 호환).; 새 데모 GIF/문서 이미지를 저장소에 추가할지 여부(기존 docs/images/mcp_gltf.gif는 유지, 새 산출물은 용량·라이선스 정책 확인 후 결정).
- 조사 파일: stage3/src/engine.rs:3391-3470(decode_png/jpeg/image, TEX_MAX_PX 3346), 4354-4438(do_render, 프레임 vertices/draws 할당), 4500/4651(per-draw uniform Vec), 4948-4979(copy/readback map_async+poll+row copy), 5098-5108(encode_png), 5686-5708(encode_mp4), 2825-2826(progress 콜백), 3346(TEX_MAX_PX), stage3/src/glb.rs:383-384(extensionsUsed/Required 전역 거부), 598-603(PNG/JPEG mime 제한), 663-668(texCoord 0만), 720-727(emissiveFactor 0..1), 974-975(uvs), 1698-1723(TEXCOORD_0 로딩), 1822(텍스처 슬롯 UV 필수), stage3/src/main.rs:333-346(매 프레임 save_jobs progress), 348-356(잡마다 Engine::new), 377-446(render_ms/encode_ms/elapsed_ms, RENDER END), 658(REQ op ms), stage3/src/mcp.rs:134-146(hwaro_render 설명 원시 op만), 233-280(tool_render), 290-383(tool_status/result), 491-524(daemon_call/daemon_once), 526-558(ensure_daemon 이중 connect+25ms sleep), stage3/src/store.rs:TEXTURE_CAP_BYTES=128MiB, Params/Job, save_jobs()(pretty JSON clone+atomic write), stage3/Cargo.toml:16-28(직접 의존성), THIRD-PARTY-NOTICES.md:15-25(직접 의존 표), third_party/psychoscript-LICENSE.txt 존재 확인, stage3/README.md:40-48(MCP 실측 wall_ms 441/378, step wall), 115-120(Stage 7 한계), 295-325(Stage 7 상세·미지원 목록), README.md:77-91(MCP 5툴·데모), 136-163(결정론·알려진 한계), 181(직접 의존 라이선스), docs/design/stage7-plan.md:1-71(Stage 7 범위·비범위·리스크), docs/review/stage7.md:52-62(최종 게이트·미검증·한계), docs/research/gltf-coverage.md:66-73(extensions/skins/morph/cameras 빈도), 113-116(확장 후순위), 153-191(Stage 7 재측정 8/10·남은 차단), stage3/smoke_mcp.sh:1-160(E2E 격리 root 2회·pass=10·mp4/PNG md5 검사), stage3/examples/mcp_client.rs:250-264(status 100ms 폴링), stage3/scenes/mcp_demo_scene.js:1-30(BoxTextured+BoxAnimated 데모), stage3/tools/make_gltf_fixtures.py:461-465,561-570,900-910(base64 고정 JPEG 픽스처 생성 방식), stage3/smoke_gltf7.sh:479-506, stage3/smoke_gltfext.sh:594(neg_webp_mime 음성), stage3/assets/README.md:60-70(픽스처 설명), stage3/baseline/manifest.json(4씬 PNG/MP4 md5 기준선), docs/research/headless-webgpu-landscape.md:35-45(MCP 3D 데몬 규모), docs/research/webgpu-lowspec-mac.md:1-20(저사양 macOS 제약)

