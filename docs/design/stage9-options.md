# Stage 9 후보 설계안 (3세션 병렬 계획)

- 작성: 2026-12-15, 메인 주도 오케스트레이션 (Code Mode planner 3세션, opencode-go/deepseek-v4.1-flash)
- 기준: `main` `b0d08da` (Stage 8 완료)
- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/stage9`, 브랜치 `feat/stage9`
- 용도: 후보 A/B/C 비교용. 최종 선택은 메인이 `docs/design/stage9-plan.md`에 확정한다.
- 계보: 후보 A = `stage8-options.md` 후보 B(렌더 품질) 계승 · 후보 B = `stage8-options.md` 후보 C(성능·포맷·MCP 확장) 계승 · 후보 C = 신규(에이전트 씬 저작·애니메이션·산출물 완성도)

## 후보 A Stage 9 옵트인 GGX PBR·4광원·절차적 IBL·BLEND 정렬·MASK 그림자

Stage 7의 근사 PBR을 opt-in hw.kit.pbr 경로로 확장한다. 기존 336B uniform 꼬리에 144B(pbr3+ibl_sky+ibl_ground+추가 방향광 3슬롯, 총 480B≤512 stride)를 붙여 GGX Cook-Torrance·Smith-Schlick-GGX·Schlick, hw.kit.light 주광+추가 3광원(총 4), sky/ground hemisphere 절차적 IBL+Karis EnvBRDF 근사를 별도 WGSL 헬퍼로 넣고 모드 0에서는 기존 산술을 건드리지 않는다. PBR BLEND는 옵트인 뷰 깊이 역순 안정 정렬, MASK는 옵트인으로 깊이 패스 컷아웃 캐스팅을 켠다. 픽스처·smoke_pbr9.sh·음성 5종으로 픽셀·정렬·로그·성능을 검증하고 기존 4씬/GLTF7/GLTF8 md5와 Khronos 10/10을 회귀 게이트로 고정한다.

**지금 해야 할 근거**
- Stage 7 한계가 그대로 남아 있다: 근사 PBR(단일 방향광+앰비언트, 정식 BRDF/IBL/다광원 없음)·BLEND 정렬 없음·비-OPAQUE 그림자 제외 (docs/review/stage7.md:58-59, docs/review/stage8.md:57). Stage 8 검수도 이 한계의 승계를 명시(docs/review/stage8.md:57)하고 후보 B를 보존했다(docs/design/stage8-options.md:86-104).
- 현재 hw_pbr_shade는 roughness로 shininess(128→4)를 보간한 Blinn-Phong에 단일 u.light만 합산한다(stage3/src/engine.rs:297-356). metallic=1에서도 정반사가 pow(N·H) 근사라 금속 energy/Fresnel 거동이 물리적으로 틀리다. smoke_gltf7이 이 공식을 픽셀로 고정하므로(stage3/smoke_gltf7.sh:286-310,327) 기본 경로 변경 금지·옵트인 분기가 필수다.
- uniform 확장 여지: UNIFORM_BYTES=336(stage3/src/engine.rs:545), slot_align은 device alignment로 반올림(stage3/src/engine.rs:1798). 480B까지 256 정렬 시 512 stride 유지가 기대되어 바인드그룹/스트라이드 변경을 최소화한다(docs/design/stage8-options.md:96,101).
- PBR 파이프라인 8종과 bgl_pbr·group2 shadow는 이미 존재(stage3/src/engine.rs:891,1409-1465). 새 바인드그룹·텍스처 없이 셰이더 산술과 host op만 확장하면 된다.
- BLEND 2차 루프가 primitive 순서 그대로 draw한다(stage3/src/engine.rs:4834-4857). 정렬 키로 쓸 local_bounds/world_bounds와 Camera.eye/fwd가 이미 있다(stage3/src/engine.rs:761-770,2496-2560).
- Stage 8 deform은 vbuf와 mesh.tris를 함께 갱신해(stage3/src/engine.rs:5161-5229,5224-5225) 정렬·world_bounds가 변형 형상을 자동 반영한다. deform 경로 변경 없이 PBR 품질 확장이 가능하다.
- 비-OPAQUE 깊이 패스 제외는 alpha_mode>0.5 한 줄 분기(stage3/src/engine.rs:4678-4683)라 MASK만 옵트인으로 통과시키기 쉽고, 깊이 유니폼은 mvp만 쓰도록 0으로 채워진다(stage3/src/engine.rs:4646-4655) → MASK 컷오프/알파 필드만 추가 기록하면 된다.
- glTF에서 factor-only metallic/roughness는 needs_pbr=false로 legacy 경로를 탄다(stage3/src/glb.rs:2941-2947) → 새 픽스처는 MR 텍스처 또는 alphaMode로 PBR 경로를 강제해야 검증이 유효하다.
- PBR mesh는 expected_center에서 sampled=true로 자체검사가 coverage만 요구한다(stage3/src/engine.rs:4262-4352). GGX 픽셀 변화가 자체검사 waiver를 새로 만들지 않는다(alpha는 기존 PBR_ALPHA_WAIVER, stage3/src/engine.rs:4444-4452).

**범위**
- D1 옵트인 설정 표면: host op hw.kit.pbr({brdf, ibl:{intensity, sky, ground}, lights, sortBlend, maskShadow}) + JS prelude 래퍼 + State.pbr_cfg(기본 OFF) + 검증/로그. 새 바인드그룹·텍스처·예산 증가는 0.
- D2 uniform 336→480B: U 꼬리에 pbr3 vec4(x=0 legacy/1 ggx, y=ibl_intensity, z=total_light_count, w 예약), ibl_sky vec4(rgb), ibl_ground vec4(rgb), 추가 방향광 3슬롯(dir vec4 + color/intensity vec4) = 144B. hw.kit.light가 주광 슬롯 0(그림자 유일), pbr.lights는 추가 최대 3개 → 총 최대 4 방향광.
- D3 WGSL: hw_pbr_shade는 현행 그대로 두고 hw_pbr_shade_ggx 별도 추가. Cook-Torrance GGX, Smith-Schlick-GGX(k=(r+1)^2/8), Schlick Fresnel F0=mix(0.04,base,metallic), 확산=(1-F)(1-metallic)base/π, 주광+추가광 3개 언롤 합산(주광만 vis 적용, roughness는 0.04 이상으로 clamp해 0/0 방지). IBL: 확산 irradiance=mix(ground,sky,0.5+0.5*n.y)*ibl_intensity, 스페큘러=반사벡터 hemisphere 색*Karis EnvBRDF 근사. occlusion은 ambient/IBL에만 적용, IBL intensity 0이면 IBL 기여 0, u.light.ambient는 별도 확산 ambient 항으로 유지.
- D3b fs3p/fs3p_shadow에서 u.pbr3.x>0.5일 때만 ggx 헬퍼 호출. 2회 검증 실패 시 fs3p_ggx/fs3p_ggx_shadow 별도 entry + PBR 파이프라인 8종 추가로 전환.
- D4 BLEND 깊이 정렬 옵트인: sortBlend=true일 때 alpha_mode>1.5 PBR draw 인덱스를 뷰 깊이 dot(center_world-cam.eye, cam.fwd) 내림차순(total_cmp), 동률은 draw 인덱스 오름차순 tie-break로 그린다. center_world는 local_bounds 중심×m4_model(d.pos,d.rot,d.scale*mesh.size). 기본 false.
- D5 MASK 그림자 캐스팅 옵트인: maskShadow=true일 때 alpha_mode≈1 PBR mesh만 깊이 전용 MASK 파이프라인(vs_shadow_mask+fs_shadow_mask)으로 alpha=pbr2.y*baseTex.a < pbr0.w discard. BLEND는 기존대로 제외, OPAQUE는 기존 depth 파이프라인 유지, PCF 3×3·1024²·bias 의미 불변(PCF 5×5는 비범위).
- D6 픽스처·장면·스모크·문서: make_gltf_fixtures.py에 gltf_pbr9_roughness.glb(MR 텍스처 대역: 금속/유전체×roughness 4단), gltf_pbr9_blend2.glb(겹친 BLEND 쿼드 2장), gltf_pbr9_mask_shadow.glb(절반 cutout MASK 쿼드) 추가; scenes/pbr9_scene.js, smoke_pbr9.sh(+음성 5종), docs/design/stage9-plan.md, docs/review/stage9.md, README/stage3 README/assets README 갱신.

**비범위**
- 텍스처/큐브맵/equirect/BRDF LUT 기반 IBL, HDR 환경맵, skybox, 사전필터 패스 — 새 텍스처·샘플러·바인드그룹·예산 증가 금지. 절차적 hemisphere+Karis 근사만.
- 방향광별 그림자 맵·CSM·다광 그림자: 그림자 맵은 기존 주광 1장만. 추가 광원 3개는 그림자 없음(문서화).
- BLEND contact shadow/그림자 캐스팅, PCF 5×5 이상, 가변 커널, bias 자동화 — 기존 3×3 PCF 유지.
- glTF KHR_lights_punctual, KHR_materials_*, point/spot 광원, OIT/depth peeling, 교차 BLEND 삼각형 정렬, 프래그먼트 단위 정렬.
- skins/morph(Stage 8 완료), JPEG CMYK/WebP/KTX2/extensions/TEXCOORD_1+(Stage 8 후보 C), MCP 표면 확장.
- 기존 4씬 baseline 재촬영(BLESS), smoke_gltf7 기대값·gltf7_scene.js·smoke_gltf8 기대값 변경, glb.rs 파서 변경(신규 픽스처는 기존 형식만 사용).
- 성능 최적화(journal throttle, scratch 재사용 등)와 다른 GPU/OS 실측.

**변경 지점**
- stage3/src/engine.rs:47-59 (U 구조체 말미 pbr2 뒤): pbr3 vec4, ibl_sky vec4, ibl_ground vec4, ext_light0..2 각 dir vec4+col vec4 추가(정적 필드, 동적 배열 인덱싱 없음). total 480B.
- stage3/src/engine.rs:545 (UNIFORM_BYTES): 336→480. 1798 slot_align 계산 불변; Gpu init에서 1회 PBR9_UNIFORM bytes=480 slot_align=<n> ualign=<n> 로그. 1030 bgl3 min_binding_size는 상수 참조로 자동 반영.
- stage3/src/engine.rs:297-358 (hw_pbr_shade 본문 무수정), 361-383 (fs3p/fs3p_shadow): if (u.pbr3.x > 0.5) 최상위 균일 분기로 hw_pbr_shade_ggx 호출. 신규 헬퍼는 샘플링/TBN/alpha/MASK discard 순서를 기존과 동일하게 상단 배치, GGX·4광원·IBL 산술만 추가.
- stage3/src/engine.rs:669-702 (PbrState/Mesh.pbr) 변경 없음. State에 PbrCfg 추가(Light 옆 750-758 부근): mode, ibl_intensity, ibl_sky, ibl_ground, lights[≤3], sort_blend, mask_shadow, last_cfg 로그 키.
- stage3/src/engine.rs:3739-3818 (light_op 패턴): pbr_op 추가 — opts object 필수, brdf∈{undefined/legacy/ggx}, ibl.intensity 0..=8, sky/ground 각 채널 유한·0..=8, lights 배열 ≤3(초과 시 'at most 3 additional lights (4 total with hw.kit.light)' 명시 에러), 각 dir 비영(≥1e-6)·intensity 0..=8·color 유효, sortBlend/maskShadow boolean. 전부 검증 후 1회 커밋, 거부 시 부분 갱신 없음. 설정 변경 시 PBR9 mode=.. lights_total=.. ibl=.. sort_blend=.. mask_shadow=.. 로그 1회.
- stage3/src/engine.rs:2300-2320 host op 등록에 pbr 추가. 2026-2033 __light 패턴을 본뜬 __pbr JS 상태와 prelude 2155-2193 부근 hw.kit.pbr 래퍼 추가(미지정 필드는 기존값 유지, 잘못된 값은 host 검증으로 전달).
- stage3/src/engine.rs:4490-4558 per-draw uniform 기록: 기존 pbr0/1/2 뒤 144B 추가. cfg OFF면 전부 0(legacy 산술 비트 동일). GGX ON이면 pbr3.x=1, y=ibl_intensity, z=1+lights.len(), ibl_sky/ground, 추가광 슬롯(빈 슬롯 0).
- stage3/src/engine.rs:4746-4753 (파이프라인 선택·draw) 및 4834-4857 (BLEND 2차 루프): sortBlend=true이면 PBR BLEND 인덱스 목록을 위 정렬 키로 정렬해 그 순서대로 set_bind_group(0, ubind, i*slot_align)와 draw. false면 현행 순서. f32 total_cmp+인덱스 tie-break로 결정론.
- stage3/src/engine.rs:1409-1465 파이프라인 팩토리 및 Gpu 구조체(869-876): MASK 깊이 파이프라인 pipeline_shadow_pbr_mask 1종 추가(layout [bgl3, bgl_pbr], entry vs_shadow_mask/fs_shadow_mask, pipeline_shadow 1314-1343 패턴).
- stage3/src/engine.rs:4622-4655 (shadow uniform) 및 4678-4683 (깊이 패스 루프): maskShadow=true이고 mesh.pbr.alpha_mode≈1일 때만 shadow 유니폼에 pbr0.w(cutoff)·pbr2.y(base alpha)를 기록하고, 깊이 패스에서 pipeline_shadow_pbr_mask로 vbuf+uvbuf+pbr.bind를 바인딩해 draw. BLEND(>1.5)와 OPAQUE는 기존 경로 유지.
- stage3/src/glb.rs:2910-2947: 변경 없음. 새 픽스처는 metallicRoughness 텍스처(needs_pbr=true) 또는 alphaMode BLEND/MASK로 PBR 경로 진입(uv 자동 0 채움 확인).
- stage3/tools/make_gltf_fixtures.py:88-129,478-560,629-700,1403-1443 (make_png_rgba/make_single_quad/make_pbr_mr 패턴): make_pbr9_roughness/blend2/mask_shadow 함수와 main 등록부 추가(stdlib만, 결정적 바이트).
- stage3/scenes/pbr9_scene.js (신규): 프레임별로 pbr OFF 대조, GGX 단일광, 추가광 2개, IBL sky≠ground, IBL intensity 0, roughness 4단, BLEND 정순/역순 2프레임, shadow on/off BLEND, maskShadow on/off MASK 프레임을 렌더하고 콘솔에 프레임 의미·파라미터 기록. Math.random/시계 없음.
- stage3/smoke_pbr9.sh (신규): smoke_gltf8.sh(1-30,179,328-330,457) 패턴 복제 — 격리 root, 픽스처 재생성, 2회 렌더 md5 비교, Python 공식 픽셀 검증, 음성 스크립트 제출·에러 문자열·데몬 생존, render_ms 비교, 마지막 줄 PBR9 SMOKE OK. 자기 run/artifacts 네임스페이스만 정리.
- stage3/smoke_gltf7.sh:286-310,327,534 및 stage3/smoke_gltf8.sh:328-330,457, stage3/regress.sh:4-5,319, stage3/baseline/manifest.json: 수정 금지 회귀 게이트. docs/design/stage9-plan.md, docs/review/stage9.md 신규; stage3/README.md:306-345 뒤 Stage 9 절, assets/README.md, README.md 한계 절 갱신.

**구현 단계**
1. 1) 기준선 고정(변경 전): stage3에서 cargo build --release --bins --examples 후 bash regress.sh, smoke_gltf7/8/ext/hard/gltf/scenefinish/smoke/postfx/texlight/multitex/mcp, tear/run.sh --node, python3 tools/gltf_coverage_probe.py --no-build 실행. 로그와 GLTF7 8개·GLTF8 9개 PNG md5를 run/stage9_before/에 보존. [검증: BASELINE OK (4), 각 SMOKE OK, coverage.json render_ok=10, before md5 17줄 존재]
2. 2) D1+D2 uniform/상태/host op: U 꼬리 144B, UNIFORM_BYTES=480, PbrCfg 기본 OFF, pbr_op 검증·로그, host 등록·prelude, per-draw 144B 기록, PBR9_UNIFORM 로그. [검증: cargo test --release failed 0; regress BASELINE OK (4); smoke_gltf7/gltf8 md5 before와 17/17 동일; bytes=480 slot_align 로그]
3. 3) D3 GGX+다광+IBL WGSL: hw_pbr_shade 본문 무수정, hw_pbr_shade_ggx 추가, fs3p/fs3p_shadow 균일 분기. 2회 실패 시 파이프라인 분리로 전환·재검증, 그래도 실패면 중단·보고. [검증: cargo test --release; OFF에서 smoke_gltf7/8 md5 불변; pbr_op 단위테스트]
4. 4) D4 BLEND 정렬 + D5 MASK 그림자: 정렬 비교자 단위테스트(동률 tie-break·단일 draw 불변), MASK 깊이 파이프라인·shadow U 필드·깊이 루프 분기. [검증: cargo test 신규 pass; OFF에서 regress·smoke_gltf7/8 md5 불변]
5. 5) D6 픽스처·씬·스모크: make_gltf_fixtures.py 3종 추가(md5 고정, assets/README 기재), pbr9_scene.js·smoke_pbr9.sh 작성(양성 프레임 + 음성 5종: lights 추가 4개, zero dir, intensity 9, drop negative sky, brdf/타입 오류). [검증: bash smoke_pbr9.sh exit 0, PBR9 SMOKE OK, 2회 전 프레임 md5 동일, 공식 픽셀 ±3/255, 음성 전부 지정 에러·데몬 생존]
6. 6) 회귀·성능·문서: 1단계 스모크 전체 재실행, Khronos --no-build 재프로브(캐시 존재 전제; 없으면 다운로드 금지로 중단·미검증 보고), render_ms 3회 측정, docs/design/stage9-plan.md·docs/review/stage9.md·README 갱신, git diff --check. [검증: BASELINE OK (4), 17 md5 동일, render_ok=10 failed=[], GGX/OFF 중앙값 비 ≤2.0, 텍스처 예산 증가 0B, 문서 존재]

**검증**
- 작업트리 클린: git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage9 status --porcelain | wc -l → 조사 단계 종료 시 0, 구현 종료 시 의도한 파일만 변경. (이번 planner는 git 실행 권한 거부로 미실행)
- Rust: cd stage3 && cargo test --release → exit 0, failed 0. 기존 25 passed 유지 + 신규 pbr 설정 검증/정렬 비교자/MASK 정책 테스트 pass, 출력에 신규 테스트 이름 존재.
- 기존 baseline: cd stage3 && cargo build --release --bins --examples && bash regress.sh → 마지막 줄 BASELINE OK (4), baseline/manifest.json 4씬 PNG md5 전부 일치.
- GLTF7/GLTF8 회귀: bash smoke_gltf7.sh && bash smoke_gltf8.sh → GLTF7 SMOKE OK, GLTF8 SMOKE OK. GLTF7 8프레임 md5가 1단계 before와 8/8 동일, GLTF8 9프레임 md5가 docs/review/stage8.md:39 값(t0/t2 607e886e45e88ebde9eb44766f075946, t1/t3 6fa89fdd200ddb8673cbed9cdc1a4654, t4 a7ece30f45539aecd6bb8085dd5fd2b3, t5 84d425f01f4a856e035cc40a323d551c, t6 1b514e5989377b3419170b988fb094df, t7 99cd20607c5704785376488641f2c9dd, t8 05154114be786fefc7db1f136789d278)과 9/9 동일.
- 기타 스모크: bash smoke_gltfext.sh && bash smoke_gltfhard.sh && bash smoke_gltf.sh && bash smoke_scenefinish.sh && bash smoke.sh && bash smoke_postfx.sh && bash smoke_texlight.sh && bash smoke_multitex.sh && bash smoke_mcp.sh && bash tear/run.sh --node → 각 OK 문자열(GLTFEXT/GLTFHARD/GLTF/SCENEFINISH/KIT/POSTFX/TEXLIGHT/MULTITEX/MCP/TEAR CONTRACT OK (7)) 유지.
- Khronos 재프로브: cd stage3 && python3 tools/gltf_coverage_probe.py --no-build → stdout '== SUMMARY total=10 render_ok=10 failed=0', coverage.json summary.render_ok==10·failed==[], 표본 md5가 docs/research/gltf-coverage.md 표와 동일(캐시 samples/ 존재 확인; 없으면 다운로드 금지로 중단·미검증).
- 새 기능: stage3에서 bash smoke_pbr9.sh → exit 0, 마지막 줄 PBR9 SMOKE OK. 2회 렌더 전 프레임 md5 동일; GGX 단일광 픽셀이 Python 참조 GGX 공식과 채널 ±3/255; roughness 0.1→0.35→0.65→1.0 스페큘러 피크 단조 감소; 추가광 2개 합산이 단일광×2 공식 ±3/255; IBL sky/ground 상이 시 위/아래 법선 픽셀 차 ≥20/255, ibl.intensity=0에서 IBL 대조 프레임 픽셀 차 0; OFF 프레임은 Stage 7 근사 공식 유지.
- BLEND 정렬·MASK 그림자: gltf_pbr9_blend2.glb 정순 draw 프레임과 역순 draw 프레임 PNG md5 동일(정렬이 순서를 지배), 겹침 중심 픽셀 합성 공식 ±3/255; shadow on/off에서 BLEND 커버 픽셀 차 0(깊이 맵 미기여); maskShadow=false/true에서 cutout 아래 바닥 픽셀이 false는 lit 유지·true는 shadowed로 변하며 true 프레임 cutout vs 불투명 영역 픽셀 차 ≥20/255.
- 입력 검증·로그: 음성 스크립트 5종 제출 → 각각 status=failed이고 error에 'at most 3 additional lights', 'zero vector', 'within 0..=8', 'sky' 등 지정 부분문자열 포함, 데몬 생존; 정상 로그에 PBR9_UNIFORM 1줄, PBR9 설정 로그는 변경당 1줄, GLTF_PBR/GLTF_SKIN/GLTF_MORPH 형식 불변.
- 성능·예산: 동일 실행·320x240·8프레임 pbr9_scene에서 3회 반복 GGX+4광원+IBL 잡과 PBR OFF(legacy) 잡의 result.json render_ms 중앙값 비 ≤2.0; 신규 텍스처 업로드로 인한 texture_bytes 증가 0B(GLB 픽스처 자체 임베드 제외), SHADOW_BYTES 변경 0, PBR9_UNIFORM 로그 slot_align이 변경 전과 동일(기대 512).
- 산출물 존재: stage3/assets/gltf_pbr9_roughness.glb, gltf_pbr9_blend2.glb, gltf_pbr9_mask_shadow.glb, stage3/scenes/pbr9_scene.js, stage3/smoke_pbr9.sh, docs/design/stage9-plan.md, docs/review/stage9.md, 갱신된 README.md·stage3/README.md·stage3/assets/README.md, git diff --check clean.

**리스크**
- uniform 480B로 slot_align이 커지면(256 정렬 시 512 stride 가정) 버퍼 재할당·스트라이드 변경 위험: PBR9_UNIFORM 로그로 확인. 기준선과 다르면 중단·보고하고 144B 축소 또는 PBR 전용 바인딩으로 전환 검토.
- fs3p/fs3p_shadow의 u.pbr3.x 균일 분기에서 textureSample/dpdx가 Naga/Metal 검증에 걸릴 수 있음: 1차 시도, 실패 2회 시 fs3p_ggx/fs3p_ggx_shadow 별도 entry + 동일 bgl의 PBR 파이프라인 8종 추가로 전환. 그래도 실패하면 중단·보고.
- hw_pbr_shade 본문 리팩터링 유혹: OFF 산술 비트 동일을 지키기 위해 본문 무수정, GGX는 복제 헬퍼 추가(샘플링/TBN/alpha 순서 동일). OFF md5 게이트가 회귀 시 즉시 잡는다.
- GGX 수식 오류(α=roughness², k=(r+1)²/8, F/(4·N·L·N·V) 정규화, Karis EnvBRDF 부호/계수): Python 참조 구현을 셰이더와 독립 작성해 ±3/255로 고정하고 단위테스트로 상수 확인. roughness 0에서 0/0 방지 위해 roughness clamp(0.04) 문서화.
- 정렬 키 f32 동률·비결정론: total_cmp+draw 인덱스 tie-break, 난수·시간 없음, 2회 렌더 md5. deform된 BLEND 메쉬는 mesh.tris 갱신(stage3/src/engine.rs:5225)으로 중심이 변형 형상을 따르지만 단일 prim 중심 근사 한계는 문서화.
- MASK 깊이 패스에서 shadow 유니폼에 pbr0.w/pbr2.y를 기록하도록 변경: OPAQUE shadow 프레임 산술에는 쓰이지 않지만 유니폼 내용이 바뀌므로 shadow on 기존 스모크(scenefinish/gltf7/gltf8) 전부 재실행. 회귀 시 MASK 전용 별도 uniform 쓰기로 격리.
- 새 픽스처 임베드 PNG·GLB 바이트 md5 고정 필요: python stdlib만 사용(난수·타임스탬프 금지), 생성 후 md5를 assets/README에 기록하고 smoke가 재생성 md5 불변 검사.
- Khronos 캐시 부재 시 네트워크 다운로드 필요: 다운로드 금지 제약상 samples/ 10종 캐시가 없으면 프로브를 중단하고 미검증으로 보고(기본 OFF이므로 코드 회귀와 무관 명시).
- 성능 비 ≤2.0은 소형 씬에서 render_ms가 짧아 노이즈 가능: 8프레임 잡 render_ms 3회 중앙값 비교, 320×240 고정. 실패 시 최적화 1회 후 여전히 초과면 예산 보고·승인 요청(임의 완화 금지).

**합격 기준**
- hw.kit.pbr가 opt-in으로 동작하고 호출하지 않은 잡은 확장 uniform 필드가 모두 0/미사용이며, 기본 OFF에서 bash regress.sh → BASELINE OK (4), smoke_gltf7 8/8 PNG md5·smoke_gltf8 9/9 PNG md5가 변경 전/Stage 8 기록값과 동일.
- GGX BRDF·최대 4 방향광(주광 1+추가 3, 4초과 명시적 거부)·절차적 hemisphere IBL·Karis EnvBRDF가 구현되고, smoke_pbr9.sh가 Python 참조 공식 ±3/255·roughness 단조·광원 합산·IBL sky/ground 반응·IBL intensity 0 기여 0을 검증하며 2회 렌더 전 프레임 md5 동일.
- sortBlend=true에서 정순/역순 draw 두 프레임 md5 동일, 겹침 합성 픽셀 공식 ±3/255, BLEND는 shadow on/off에서 깊이 맵에 기여하지 않는다(커버 픽셀 차 0).
- maskShadow=true opt-in에서만 MASK cutout이 그림자를 캐스팅하고 off에서는 기존처럼 제외, maskShadow=false 프레임은 변경 전과 픽셀 동일; PCF 3×3·shadow map 1024²·예산 불변.
- uniform 480B는 PBR9_UNIFORM 로그로 bytes·slot_align이 기록되고 slot_align이 기존 값(기대 512)과 같으며, 텍스처 예산 128MiB·SHADOW_BYTES 증가 0B.
- 입력 검증 음성 5종이 각각 지정 에러로 잡 실패하고 데몬 생존, PBR9 설정 로그는 변경당 1회, PBR9_UNIFORM 1회만 기록.
- 성능: pbr9_scene 320×240 8프레임 GGX(4광원+IBL) render_ms 중앙값 ≤ 2.0× legacy(OFF) 중앙값(3회 반복, 동일 실행).
- 회귀: cargo test --release failed 0(기존 25 유지+신규 pass), 기존 스모크 전부 OK, Khronos coverage.json render_ok=10 failed=[] (캐시 존재 시), git diff --check clean.
- 산출물 파일이 모두 존재하고 README/stage3 README/assets README/docs/design/stage9-plan.md/docs/review/stage9.md가 구현·수식·한계·실측 수치로 갱신된다.

**규모/의존성**
- 규모: 약 700~950 LOC: engine.rs WGSL GGX/IBL + uniform/host op/prelude/정렬/MASK 파이프라인 ~350-500, 픽스처 생성기 ~120-160, pbr9_scene.js ~120-160, smoke_pbr9.sh ~250-320, 문서 ~80-120. 난이도 중상(셰이더 수치·정렬·그림자), worker 1명 순차 1.5~2.5일 상당.
- 의존성: 새 Rust crate 0(기존 wgpu 31·serde·jpeg-decoder 등), 새 외부 바이너리 0, Python3 표준 라이브러리만 사용. 네트워크·다운로드 0: Khronos 재프로브는 기존 캐시 stage3/run/gltf_probe/samples/ 10종(md5 고정)만 사용하며 캐시가 없으면 중단·미검증. 라이선스 변경 없음(GPL-3.0-or-later 유지, THIRD-PARTY-NOTICES 변경 없음). 중단 조건: 새 의존성이 필요한 설계로 우회하게 되거나 캐시·권한 부재 시.
- 열린 질문:
  - 다광 API 의미: pbr.lights를 '추가 광원 최대 3개(주광 hw.kit.light와 합계 4)'로 해석해 option B의 '4슬롯+5개 거부'를 '3슬롯+추가 4개 거부'로 수정 제안. 대안은 lights 배열에 주광까지 4개를 넣고 hw.kit.light는 그림자 방향 전용으로 분리(그림자·조명 방향 불일치 위험). 권장: 현 설계(합계 4).
  - sortBlend·maskShadow 기본값: 둘 다 false, hw.kit.pbr 호출 시 명시 true일 때만 켜는 것을 권장. 대안은 brdf:ggx일 때 자동 true. 옵트인 원칙과 gltf7 md5 보장을 위해 권장안.
  - 그림자 품질 범위: MASK 컷아웃 캐스팅만 옵트인 포함, PCF 5×5/가변 커널은 비범위. PCF 개선 실측 근거가 필요하면 별도 과제.
  - uniform 정렬 실측: M1 Metal의 min_uniform_buffer_offset_alignment와 336B 기준 현재 slot_align 실측값 미저장. 480B에서 slot_align 불변이면 진행, 변하면 중단·보고.
  - 텍스처 기반 IBL 제외 유지: 절차적 hemisphere+Karis 근사로 제한, equirect/큐브맵/BRDF LUT는 Stage 10 이후. Khronos probe는 옵트인을 켜지 않으므로 외부 표본 품질 향상은 자동 적용되지 않음 — probe를 GGX로 재측정할지 별도 판단 필요.
  - IBL ambient 항 정의: GGX 모드에서 u.light.ambient를 별도 확산 ambient(base*(1-metallic)*light.rgb*ambient*occ)로 유지하고 IBL과 가산. 대안은 ambient를 IBL로 흡수(기본 0.25가 IBL off에서도 빛을 더해 테스트 단순성 저하). 권장: 별도 유지.
- 조사 파일: docs/design/stage8-options.md:86-150 (후보 B; stale line 번호 재확인용); docs/design/webgpu-daemon-design.md:전체 117줄 (§5 로드맵·§10 OpenCode 표면); docs/review/stage7.md:전체 62줄 (58-59 한계); docs/review/stage8.md:전체 60줄 (27-39 게이트·md5, 57 한계); README.md:전체 183줄, stage3/README.md:1-50,300-429; stage3/src/engine.rs:35-90,155-400,535-560,660-800,1020-1040,1373-1480,1785-1805,2020-2040,2145-2200,2295-2335,2496-2570,2653-2685,3739-3830,4262-4352,4354-4480,4490-4565,4622-4690,4746-4753,4830-4862,4985-5055,5161-5230,5470-5525,5590-5625,5692-5780; stage3/src/glb.rs:2910-2958,838-870; stage3/tools/make_gltf_fixtures.py:88,129,478,525,561-700,1403-1443 (rg 확인); stage3/tools/gltf_coverage_probe.py:34,39,77-99,514,595-598,671,748-749,852-871 (rg 확인); docs/research/gltf-coverage.md:133-155,190-202; stage3/smoke_gltf7.sh:286-310,327-341,381-407,463-512,534-539; stage3/smoke_gltf8.sh:179,254-278,328-330,457; stage3/regress.sh:4-19,33,159-170,186-196,247-319; git 명령 실행 권한 거부로 git status 확인 불가 (shell Permission denied)
- 미확인: git status --porcelain 실행 결과(셸 권한 거부) — 작업 중 파일 쓰기는 하지 않았으나 git 기준 클린 여부는 reviewer 확인 필요.; Apple M1 Metal의 실제 min_uniform_buffer_offset_alignment와 336B 기준 현재 slot_align 값 — 코드 계산식(engine.rs:1798)만 확인.; 성능 실측 수치(GGX/OFF render_ms, 4광원+IBL 비용) — 구현 후 측정 필요.; pbr9_scene 픽스처의 정확한 픽셀 좌표/값과 Python 참조 공식 대조 — 픽스처 생성·렌더 후 확정 필요.; stage3/assets/README.md, stage3/scenes/gltf7_scene.js, gltf8_scene.js 본문 전체 미독(일부 rg/README 설명만 확인), smoke_scenefinish.sh 본문 미독.; stage3/src/main.rs, store.rs, mcp.rs, Cargo.toml 본문 미독(존재·역할만 README/리뷰로 확인).; Khronos 캐시 samples/ 10종의 현재 물리적 존재 여부 미확인(ls 미실행, probe --no-build 실행 시 확인 필요).

## 후보 B Stage 9: 측정 기반 성능·포맷/확장·MCP 실사용

Stage 8(10/10, skins/morph CPU) 위에서 실사용 병목과 호환성 공백을 먼저 측정하고 고친다. (1) opt-in HWARO_PERF 프레임 단계 계측과 고정 bench_perf.py로 기준선을 먼저 저장하고, (2) 측정에서 유효성이 확인된 바이트 불변 최적화 3개(jobs.json 진행 저장 throttle, do_render 프레임 scratch 재사용, MCP status wait_ms long-poll+중복 connect 제거)만 적용하며, (3) JPEG CMYK(jpeg-decoder CMYK32, 새 crate 0)와 EXT_texture_webp(로컬 캐시 crate 라이선스·pure-Rust 확인 전제, 실패 시 제외), (4) glTF 확장 화이트리스트(KHR_materials_emissive_strength, KHR_texture_transform TEXCOORD_0 한정, EXT_texture_webp)를 최소 세트로 받고 KTX2는 근거 부족으로 비범위 유지, (5) MCP 공개 설명·wait_ms·Stage 9 데모/스모크·문서를 갱신한다. 낡은 '8/10 유지·skins/morph 제외' 전제는 현재 10/10 유지로 교체하고 기존 4씬 baseline·모든 스모크·10종 프로브·결정론을 불변 게이트로 둔다.

**지금 해야 할 근거**
- Stage 8 완료로 Khronos 10종이 10/10이고 테스트 25 passed·GLTF8/기존 스모크·BASELINE OK(4)가 게이트다(docs/review/stage8.md:17,26-36; docs/research/gltf-coverage.md:193-202). 후보 C 원안의 '8/10 유지, skins/morph 제외' 전제(docs/design/stage8-options.md:175,191,244)는 낡았고, 남은 미지원 목록이 정확히 WebP/KTX2·JPEG CMYK·extensions다(docs/review/stage8.md:59). 성능·포맷·MCP 확장은 후보 C로 보존됐다(docs/review/stage8.md:60).
- 성능 분해가 없다: result.json은 render_ms/encode_ms/elapsed_ms 총합만 기록한다(stage3/src/main.rs:377-418,446). engine.rs에는 HWARO_PERF/perf 계측이 전혀 없고(tools/도 gltf_coverage_probe.py·make_gltf_fixtures.py 2개뿐), 프레임 내부(제출/readback/PNG/journal)를 나눠 볼 수단이 없다.
- 프레임/잡마다 저비용 낭비가 코드에 그대로 있다: progress 콜백이 매 프레임 store.save_jobs()를 호출하고(stage3/src/main.rs:333-343), save_jobs는 매번 전체 jobs를 clone해 pretty JSON을 atomic 재작성한다(stage3/src/store.rs:225-229,160-163). do_render는 매 프레임 vertices/uniform/shadow/HDR Vec과 rgba Vec을 새로 만들고(stage3/src/engine.rs:4409,4500,4651,4867,4963-4982), readback은 map_async 후 device.poll Wait로 매 프레임 블로킹한다(stage3/src/engine.rs:4963-4972).
- MCP 실사용 공백: hwaro_render 설명이 hw.canvas/hw.tri 같은 원시 op만 안내하고 hwaro_status 스키마에 대기가 없다(stage3/src/mcp.rs:137-147,152-156). hwaro_status는 100ms sleep 폴링(stage3/examples/mcp_client.rs:243-274)이고 daemon_call→ensure_daemon probe(UnixStream::connect)와 daemon_once가 호출마다 소켓을 2회 연결한다(stage3/src/mcp.rs:491-495,526-535,511-524). 실측에서 hwaro_status 441ms가 hwaro_result 378ms보다 컸다(stage3/README.md:40-45).
- 포맷/확장 거부선이 명확히 남아 있다: JPEG는 RGB24/L8만(stage3/src/engine.rs:3419-3459), decode_image는 png/jpeg만(stage3/src/engine.rs:3463-3470), image mime은 png/jpeg만(stage3/src/glb.rs:693-714), extensionsUsed/Required와 객체별 extensions를 전역 거부하고(stage3/src/glb.rs:431-445,633-638), texCoord 1·extension을 모두 거부하며(stage3/src/glb.rs:762-780), emissiveFactor는 0..1만 받는다(stage3/src/glb.rs:818-837). Khronos 10종 extensionsUsed/Required는 0/0이다(docs/research/gltf-coverage.md:68).
- 문서 표면이 낡았다: docs/design/webgpu-daemon-design.md §5 로드맵에 Stage 9 행이 없고(60-73), §10은 OpenCode/MCP를 1등 표면으로 못박지만(106-117) README 도구 표와 한계는 Stage 8 이전 표현을 포함한다(README.md:77-85,162-169; stage3/README.md:40-45,321-324).

**범위**
- B1 측정 먼저: HWARO_PERF=1 opt-in 프레임 단계 누적(encoder/uniform prep, submit, readback poll+row copy, PNG encode, progress/journal 저장, mp4 encode) + stage3/tools/bench_perf.py 고정 씬(예: kit 120f 640x480, gltf 48f, gltf8 9f, mcp 48f) 5회 반복 수집(render_ms/encode_ms/elapsed_ms/단계별 ms/peak RSS/jobs.json save 횟수), 기준선 JSON 저장. 기본(HWARO_PERF 미설정) 동작·result.json 필드·로그 형식은 불변.
- B2 바이트 불변 최적화 3개(측정 게이트 통과분만): (O1) progress journal 저장 throttle(10프레임 또는 250ms 중 선택, done/failed/canceled 시 강제 flush), (O2) do_render 프레임 scratch Vec(vertices/uniform/shadow/HDR/row/rgba/draws) 재사용, (O3) hwaro_status 선택적 wait_ms(0..=5000, 기본 0) long-poll과 daemon_call의 중복 connect 제거(생존 데몬이면 connect 1회). 어느 것도 측정상 대상 비중이 기준 미만이면 적용하지 않고 결과만 보고.
- B3 이미지: JPEG CMYK32→RGBA8 변환 arm 추가(jpeg-decoder 기존 crate, 새 의존성 0; stage3/src/engine.rs:3421-3460). EXT_texture_webp는 로컬 캐시 crate(image-webp) 라이선스·pure-Rust·오프라인 빌드를 착수 전 확인한 경우에만 채택하고 decode_image에 image/webp 경로 추가(stage3/src/engine.rs:3463-3470), 실패 시 WebP와 EXT_texture_webp를 함께 제외(중단 조건). KTX2/Basis는 명시적 에러 유지 및 비범위 근거 문서화.
- B4 glTF 확장 최소 화이트리스트: 전역 거부(stage3/src/glb.rs:431-445)를 이름 화이트리스트(KHR_materials_emissive_strength, KHR_texture_transform, EXT_texture_webp)로 바꾸되 객체 스코프(재질 확장/텍스처 확장/textureInfo 확장) 밖·미지원 이름·잘못된 texCoord는 계속 명시적 에러. emissive_strength는 emissiveFactor에 곱해 pbr1.xyz로 전달(stage3/src/glb.rs:818-837, stage3/src/engine.rs:4535-4552), texture_transform은 TEXCOORD_0 한정으로 슬롯별 uniform tail에 실어 PBR 샘플링/파생 TBN에 적용(stage3/src/engine.rs:47-60,276-358,545,1798).
- B5 MCP 표면·데모·문서: hwaro_render 설명을 hw.kit/gltf(스킨·모프 포함)/PBR 근사·한계로 갱신, hwaro_status wait_ms 스키마·전달(stage3/src/mcp.rs:137-156,290-312), 새 Stage 9 데모 씬+smoke_mcp9.sh, 새 glTF 포맷/확장 스모크(smoke_gltf9.sh+씬/픽스처), README/stage3 README/THIRD-PARTY-NOTICES/AGENTS/gltf-coverage/design plan 갱신(10/10 유지 명시).

**비범위**
- KTX2/Basis Universal·Draco/meshopt·sparse accessor·external URI·비삼각형 primitive: 10종 표본 extensions 0/0(docs/research/gltf-coverage.md:68)이고 KTX2는 컨테이너+트랜스코더 의존으로 비용 대비 실수요 근거가 없어 명시적 에러 유지(결정 근거만 문서화).
- TEXCOORD_1+ 다중 UV, JOINTS_1/WEIGHTS_1 5+ 영향, 새 셰이더 파이프라인/바인드그룹, GPU 스키닝: 기존 정점 레이아웃·파이프라인을 건드리지 않고 수요 근거 없음.
- 정식 GGX PBR/IBL/다광원·BLEND 깊이 정렬·MASK 그림자 캐스팅(Stage 8 후보 B 영역, docs/design/stage8-options.md:86-171), PNG 압축/ffmpeg 인자 변경, readback 비동기 이중 버퍼링/병렬 PNG 인코딩(결정론·자체검사 리스크).
- 컨택트시트/Rune 결과 카드 UI 산출물은 이 후보에서 다루지 않는다(설계 §10에서 위젯 미지원으로 경로+통계 강등 확정, docs/design/webgpu-daemon-design.md:116). 현 GIF 갱신도 선택 사항이며 용량·라이선스 결정 전에는 파일을 추가하지 않는다.
- 기존 4씬 baseline md5/stage3/baseline/manifest.json 재촬영, 기존 스모크 기대값·문자열·산출물 md5 변경, HWARO_PERF 기본 ON, 다른 OS/GPU(저사양·Intel·Linux) 실측.

**변경 지점**
- stage3/src/engine.rs:20,1878-1915,4354-4420,4963-4982,5098-5107,5773-5786 — Progress/Engine에 opt-in PerfStats(Instant 누적: prep/uniform, submit, poll+row copy, png_encode) 추가, HWARO_PERF=1일 때만 기록하고 ScriptReport로 노출; 기본 경로 연산·로그 불변.
- stage3/src/main.rs:333-343,345-353,377-418,443,466,495 — progress 콜백의 save_jobs를 throttle(예: 10프레임/250ms)+종료·실패·취소 시 강제 flush로 바꾸고, HWARO_PERF=1일 때만 result.json 선택 필드 perf와 PERF 로그(단계별 ms, saves)를 추가.
- stage3/src/store.rs:160-163,225-229 — save_jobs 빈도 제어용 dirty/force 헬퍼 또는 throttle 헬퍼와 단위 테스트 추가; pretty JSON/atomic write/schema는 그대로.
- stage3/src/engine.rs:4409,4455,4500,4651,4867,4948-4982 — Canvas/Engine 재사용 scratch(vertices, uniform bytes, shadow bytes, HDR bytes, rows/rgba, draws 임시 Vec)로 clear 후 재사용; 생성 순서·바이트·write_buffer 순서를 동일하게 유지.
- stage3/src/mcp.rs:137-147,152-156,290-312,491-509,511-524,526-564 — hwaro_render 설명 갱신, hwaro_status에 wait_ms 정수(0..=5000, 기본 0) 스키마·전달; daemon_call을 단일 connect 우선, 실패 시에만 ensure_daemon(probe/spawn)+재시도 1회로 재구성.
- stage3/src/main.rs:262-266,676-697,811-821 — status op이 선택적 wait_ms를 받아 연결 스레드에서 bounded sleep로 상태 변화(터미널/프레임 진행/타임아웃)까지 대기 후 동일 JSON 반환; 기본 wait_ms=0은 현재 즉시 응답과 동일. store 뮤텍스는 대기 중 잡지 않음.
- stage3/examples/mcp_client.rs:243-274 — hwaro_status 호출에 wait_ms 사용 경로 추가 및 polls/connect 수 로깅; 기존 통과 문자열(pass=10 fail=0)과 48프레임 MP4/PNG md5 유지.
- stage3/src/engine.rs:3391-3460,3463-3471,3346 — decode_jpeg에 jpeg_decoder::PixelFormat::CMYK32 arm 추가(CMYK→RGB/RGBA 변환 1개 함수, 유한성/길이 검사, 기존 RGB24/L8 에러 메시지 유지); decode_image에 image/webp arm 추가(채택 시)와 KTX2/미지원 mime 명시적 에러 유지.
- stage3/src/glb.rs:16-17,431-445,633-638,693-725,732-760,762-792,804-837 — 전역 extensionsUsed/Required 검증을 상수 화이트리스트로 교체; image/webp를 EXT_texture_webp를 통한 texture에서만 허용(코어 mime 불변 유지), KHR_texture_transform/KHR_materials_emissive_strength를 허용 객체에서만 파싱; TexUse(stage3/src/glb.rs:106-109)에 tex transform 옵션, Material/Prim(120-135,173-205)에 emissiveStrength 반영.
- stage3/src/engine.rs:47-60,112,276-358,545,1798,4535-4552,5487-5497,5515 — KHR_texture_transform 적용 시에만 쓰는 슬롯별 UV 변환 uniform tail(5슬롯×2 vec4=160B, UNIFORM_BYTES 336→496≤512 슬롯 정렬 유지)과 uniform 분기; 변환 없으면 기존 식·샘플 좌표 그대로. emissiveStrength는 PbrState.emissive에 CPU에서 곱해 pbr1.xyz로 전달(새 파이프라인 0).
- stage3/src/engine.rs:5258-5310,3595-3629 — 변환/중복제거·디코드·업로드 경로는 기존 (image,sampler,srgb) 키와 Rgba8Unorm/Srgb·밉·예산 계산을 그대로 타도록 WebP/CMYK 결과를 RGBA8로 공급; TEXTURE 로그 형식 불변.
- stage3/tools/make_gltf_fixtures.py:461-465,525-570,1261-1265 — CMYK JPEG base64 고정 상수, WebP 고정 바이트, KHR_materials_emissive_strength/KHR_texture_transform(offset/rotation/scale) 픽스처와 음성(미지원 확장 KHR_draco, 허용 밖 객체 확장, texCoord≠0, 코어 image/webp, KTX2 mime) 결정적 생성; 기존 neg_webp_mime 계열과 md5 유지.
- stage3/tools/bench_perf.py (신규), stage3/scenes/gltf9_scene.js (신규), stage3/smoke_gltf9.sh (신규), stage3/scenes/mcp_stage9_scene.js (신규), stage3/smoke_mcp9.sh (신규) — 고정 벤치 5회 수집·before/after 비교, 포맷/확장 픽셀·음성·결정론(2회 md5) 검증, MCP wait_ms/설명/데모 검증; 기존 smoke_mcp.sh·smoke_gltfext.sh·smoke_gltf8.sh·regress.sh는 수정 금지.
- README.md:77-85,162-169, stage3/README.md:40-45,91-135,306-400, THIRD-PARTY-NOTICES.md, AGENTS.md, docs/research/gltf-coverage.md:68,193-202, docs/design/webgpu-daemon-design.md:60-73,106-117, docs/design/stage9-plan.md(신규), docs/review/stage9.md(검수 후) — 도구 설명·wait_ms·Stage 9 절·성능 실측 수치·한계(KTX2/TEXCOORD_1/JOINTS_1 유지)·10/10 유지·WebP 라이선스 고지(채택 시)·로드맵 Stage 9 행 반영.

**구현 단계**
1. 1. 기준선 고정(변경 전): reviewer가 clean worktree 0과 기존 게이트 결과를 기록하고, 구현 worker는 먼저 기본 OFF 계측(HWARO_PERF)과 bench_perf.py 초안을 추가해 수정 전 기준선을 run/perf_stage9_before.json에 저장한다(고정 씬 3~4종×5회, 640x480 120프레임 포함). 검증: HWARO_PERF 미설정 상태에서 regress.sh BASELINE OK (4), 기존 스모크·probe 10/10·result.json 필드 기존과 동일.
2. 2. 측정 게이트 확정: before JSON에서 단계별 비중과 jobs.json save 횟수·MCP status wall/polls를 계산해 O1/O2/O3 각각의 적용 여부와 수치 임계(예: 대상 단계 비중 ≥5%일 때만 적용, 적용 시 해당 단계 중앙값 ≥20% 감소, 전체 render_ms ≥8% 감소 또는 비악화)를 docs/design/stage9-plan.md에 고정한다. 검증: plan 문서에 before 실측 수치와 확정 임계가 명시됨.
3. 3. O1 journal throttle: store.rs에 throttle 헬퍼+단위 테스트, main.rs progress 콜백을 10프레임/250ms 저장+종료·실패·취소 강제 flush로 변경. 검증: 48프레임 잡에서 jobs.json save 호출 ≤7회(로그), 최종 디스크 jobs.json frames_done==48, tear/run.sh --node TEAR CONTRACT OK (7) 및 기존 스모크 산출 md5 불변. 회귀 시 O1만 revert.
4. 4. O3 MCP wait_ms+단일 connect: main.rs status op bounded wait(연결 스레드, store 뮤텍스 비점유), mcp.rs 스키마/wait 전달/daemon_call 재구성, mcp_client에 wait_ms 경로와 connects 로그. 검증: wait_ms 생략 응답이 기존과 동일 스키마·값, 48프레임 잡 wait_ms=5000에서 polls ≤2(목표 1), 호출당 connect 2→1, smoke_mcp.sh pass=10 fail=0 및 MP4 md5 aad847… 불변.
5. 5. O2 프레임 scratch 재사용: do_render의 임시 Vec을 재사용 버퍼로 교체(바이트·순서 동일). 검증: cargo test 0 failed, regress.sh BASELINE OK (4), smoke_gltf8/gltf7/gltfext/postfx 등 PNG md5 불변, bench before/after prep 단계 비악화·기준 충족; 이득 없거나 복잡도로 회귀 시 O2만 revert.
6. 6. JPEG CMYK: decode_jpeg에 CMYK32 arm+단위 테스트+CMYK 픽스처를 추가해 기대 RGB(허용오차 ±8/255)와 TEXTURE format=Rgba8UnormSrgb 로그를 검증하고 기존 RGB/L8·오류 메시지 불변 확인. 검증: cargo test 통과, smoke_gltf9.sh CMYK 절 통과, 기존 smoke_gltf7 JPEG 픽셀 불변.
7. 7. WebP 전제 확인 후 선택 적용: 로컬 캐시 image-webp crate의 Cargo.toml/LICENSE(허용 라이선스·pure Rust·네이티브 빌드 없음)와 오프라인 빌드를 확인; 통과 시에만 Cargo.toml/Cargo.lock/THIRD-PARTY-NOTICES/디코더/픽스처를 추가하고 EXT_texture_webp 픽스처 렌더·코어 image/webp 음성 유지·smoke_gltfext 음성 9/9 유지를 검증. 실패 시 중단 조건으로 WebP+EXT_texture_webp 전체 제외.
8. 8. 확장 화이트리스트+emissive_strength+texture_transform: glb.rs 스코프 허용 목록과 파싱, engine.rs 슬롯별 transform uniform tail(336→496≤512)·emissive 반영, 픽스처·음성·단위 테스트 추가. 검증: smoke_gltf9.sh가 'GLTF9 SMOKE OK'(픽셀 ±3/255·2회 md5 일치·음성 전건 지정 에러·데몬 생존), 기존 스모크·BASELINE OK (4)·probe 10/10 유지.
9. 9. MCP 표면/문서/데모: mcp.rs 설명 갱신, mcp_stage9_scene.js+smoke_mcp9.sh 추가, README/stage3 README/AGENTS/THIRD-PARTY/gltf-coverage/design §5·§10 갱신. 검증: smoke_mcp9.sh 'MCP STAGE9 OK', smoke_mcp.sh pass=10 fail=0·md5 불변, docs에 KTX2/TEXCOORD_1 유지와 10/10이 일관되게 기재, git diff --check clean.
10. 10. 최종 게이트: cargo test --release(기존 25+신규, 0 failed), 전체 스모크/tear/regress, probe 10/10, bench after JSON과 before 비교, plan/review 문서 기록. reviewer가 git status --porcelain | wc -l=0을 확인하고 실패 시 하위 단위별 revert.

**검증**
- 조사 단계 청결(이번 planner): git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage9 status --porcelain | wc -l → 0. 이 세션은 shell 권한 거부로 미실행(읽기 도구만 사용).
- 빌드/단위: cd stage3 && cargo build --release --bins --examples && cargo test --release → exit 0, failed 0, 기존 25 passed + 신규(CMYK/확장 파싱·음성/storage throttle/MCP wait-passthrough) 이름 출력 존재.
- 기존 회귀: bash regress.sh → 마지막 줄 'BASELINE OK (4)'; smoke.sh, smoke_postfx.sh, smoke_texlight.sh, smoke_multitex.sh, smoke_scenefinish.sh, smoke_gltf.sh, smoke_gltfext.sh(9/9 negatives), smoke_gltfhard.sh, smoke_gltf7.sh(GLTF7 SMOKE OK, 8프레임 md5 불변), smoke_gltf8.sh(GLTF8 SMOKE OK, 9/9 md5 불변), smoke_mcp.sh(MCP SMOKE OK pass=10 fail=0, MP4 md5 aad847a858c42ead5cfe277df2d9ea18·78,573B), bash tear/run.sh --node(TEAR CONTRACT OK (7)) 전부 exit 0.
- Khronos 유지: python3 stage3/tools/gltf_coverage_probe.py --no-build → SUMMARY total=10 render_ok=10 failed=0, 표본 10종 md5·URL 불변(수정 없음).
- 성능 before/after: python3 stage3/tools/bench_perf.py --runs 5 --out stage3/run/perf_stage9_after.json → 고정 씬 모두 중앙값 render_ms 악화 ≤3%, 목표 씬(640x480 120f) render_ms 중앙값 감소 임계는 2단계에서 before 실측 후 확정(초안 ≥8%), 적용 최적화의 대상 단계 중앙값 ≥20% 감소, 전 산출 PNG md5 before/after 동일.
- O1 측정: 48프레임 잡 로그에서 jobs.json save 호출 ≤7회(10프레임 throttle) 또는 ≤floor(elapsed/250)+2회(시간 throttle), 디스크 jobs.json 최종 frames_done=48, tear recovery 계약 통과.
- O3 측정: wait_ms 생략 시 status 응답 스키마·값이 기존과 동일; 48프레임 MCP 데모에서 polls ≤2(목표 1) 및 daemon_call당 connect 1회(로그), hwaro_status wall_ms가 before보다 감소하고 hwaro_result 378ms 기준 이하; smoke_mcp 통과 문자열·md5 불변.
- 포맷/확장: bash stage3/smoke_gltf9.sh → 마지막 줄 'GLTF9 SMOKE OK'; CMYK 픽셀 ±8/255, WebP(채택 시)와 KHR 확장 픽셀 ±3/255, KHR_texture_transform offset/rotation/scale 정면/회전 픽셀 검증, 2회 렌더 PNG md5 일치; 음성 전건(미지원 확장, 허용 밖 객체, texCoord≠0, 코어 image/webp, KTX2) 지정 부분문자열 에러·데몬 생존.
- MCP 표면/문서: bash stage3/smoke_mcp9.sh → 'MCP STAGE9 OK'; hwaro_render 설명에 hw.kit/gltf/skins/morph/PBR 근사 문구 존재·hwaro_status inputSchema에 wait_ms 존재(rg로 확인); git diff --check clean.

**리스크**
- 측정 없이 최적화하면 잘못된 병목을 손댈 수 있음 → 1단계에서 HWARO_PERF·bench before JSON을 먼저 저장하고 2단계에서 항목별 적용 여부·임계를 plan에 고정; 대상 비중 미달이면 미적용. readback 병렬화·PNG 압축 변경은 출력 불변 보장이 불가해 비범위.
- O1 throttle이 kill -9 복구나 진행 표시를 깨뜨릴 수 있음 → done/failed/canceled 경로 강제 flush(stage3/src/main.rs:443,466,495)와 종료 상태 저장 단위 테스트, tear의 crash/recovery 계약으로 확인; in-memory status/job_lookup은 그대로 즉시 응답. 진행 유실 허용 범위(최대 10프레임)를 문서화하고 계약 실패 시 O1만 revert.
- O2 scratch 재사용이 바이트/정렬을 바꾸거나 borrow/aliasing 오류를 낼 수 있음 → clear+extend 방식으로 기존과 동일 시퀀스·write_buffer 순서 유지, do_render 범위 안에서만 재사용, regress/스모크 PNG md5 불변 게이트. 2회 연속 실패 시 다른 최적화로 대체하지 말고 중단·보고.
- O3 long-poll이 연결 스레드나 종료를 막을 수 있음 → 연결당 스레드 구조(stage3/src/main.rs:262-266)를 이용하되 sleep 중 store 뮤텍스 비점유, wait_ms 상한 5000ms, 타임아웃 시 현재 상태 반환, 기본 0은 기존 즉시 동작. MCP 클라이언트 응답 지연/타임아웃 실측 후 상한 조정.
- WebP crate 라이선스·전이 의존·pure-Rust 여부를 작업 트리에서 확인 못 함(로컬 cargo 캐시에 image-webp-0.2.4/0.2.5 .crate 존재만 확인) → 착수 첫 단계에서 LICENSE/Cargo.toml·cargo metadata를 오프라인 대조해 GPL-3.0-or-later와 호환(MIT/Apache 등) 및 네이티브 빌드 없음 확인 시에만 추가; 불충족/미확인 시 WebP와 EXT_texture_webp를 함께 제외(중단 조건)하고 CMYK+나머지 확장만 낸다.
- CMYK 변환 규약(Adobe 반전·Black 채널 처리) 오류 → CMYK 픽스처 기대 RGB를 먼저 고정해 ±8/255로 검증하고 변환은 단일 함수에만 둠. 실패 시 규약 차이를 테스트로 확인 후 1회 수정, 2회 실패 시 CMYK만 제외하고 보고.
- 확장 화이트리스트가 미지원 확장을 통과시키거나 객체 스코프가 새거나 기존 거부 테스트를 깨뜨릴 수 있음 → 허용 (확장,객체) 표를 코드 상수로 두고 미지원 이름·허용 밖 객체·texCoord≠0·코어 image/webp·KTX2를 음성으로 고정; 기존 smoke_gltfext 9/9와 glb 단위 테스트(3420-3421 등) 유지.
- KHR_texture_transform용 uniform 증가로 슬롯 정렬이 바뀌거나 기존 PBR 산술이 변할 수 있음 → 336+160=496B≤512 가정을 착수 시 assert/로그로 확인(stage3/src/engine.rs:545,1798), 변환 없는 에셋은 uniform 분기로 기존 식·샘플 좌표 그대로 두고 smoke_gltf7 픽셀·baseline md5로 게이트. 정렬이 달라지면 확장을 중단하고 보고.
- 범위 과다(성능+포맷+확장+MCP) → 5개 델리버러블을 독립 되돌림 단위로 커밋/검증하고, 각 단계 실패는 해당 단위만 revert 후 나머지 제출; 2회 연속 동일 접근 실패 시 중단·대안 보고.

**합격 기준**
- 조사 단계 파일 변경 0: reviewer 실행 git -C …/stage9 status --porcelain | wc -l → 0(이 planner는 미검증·사유 기재).
- HWARO_PERF=1에서만 프레임 단계별 누적(제출/readback/PNG/journal 등)과 bench_perf.py 5회 측정 JSON이 산출되고, 기본 HWARO_PERF 미설정에서는 result.json·로그·산출물이 기존과 동일.
- O1: 48프레임 잡 jobs.json 저장 호출 ≤7회이고 디스크 최종 frames_done=48; done/failed/canceled 시 최신 상태 저장; tear recovery 계약 통과; PNG/MP4 md5 불변.
- O2: 적용 시 모든 기존 스모크·regress BASELINE OK (4) PNG md5 before/after 동일, 고정 씬 render_ms 악화 ≤3%, 측정 대상 단계 중앙값 감소가 2단계 확정 임계 이상; 미달 시 미적용 보고.
- O3: hwaro_status wait_ms(0..=5000, 기본 0) 추가 후 기본 응답 동일, 48프레임 데모 polls ≤2(목표 1) 및 connect 2→1, smoke_mcp pass=10 fail=0·MP4 md5 불변, wait_ms wall_ms가 before 실측보다 감소.
- JPEG CMYK 픽스처가 렌더되고 기대 RGB ±8/255 및 TEXTURE format=Rgba8UnormSrgb 로그 통과; RGB24/L8 기존 동작·smoke_gltf7 픽셀 불변.
- WebP는 라이선스/오프라인 빌드 확인을 통과한 경우에만 EXT_texture_webp 픽스처 렌더·코어 image/webp 거부 유지·THIRD-PARTY 고지 추가; 확인 실패 시 WebP/EXT_texture_webp 제외 상태로 나머지 기준 충족.
- KHR_materials_emissive_strength·KHR_texture_transform(texCoord 0) 픽스처 통과(±3/255), 미지원 확장·허용 밖 객체·texCoord 1·KTX2는 명시적 에러, 새 smoke_gltf9 마지막 줄 'GLTF9 SMOKE OK', 2회 md5 일치.
- Khronos 10종은 10/10 유지(render_ok=10, failed=[]); 기존 4씬 BASELINE OK (4), cargo test 0 failed(25+신규), 기존 스모크 전부 OK, git diff --check clean.
- 산출물 파일 존재: stage3/tools/bench_perf.py, stage3/scenes/gltf9_scene.js, stage3/smoke_gltf9.sh, stage3/scenes/mcp_stage9_scene.js, stage3/smoke_mcp9.sh, stage3/assets 신규 픽스처(또는 생성기 재생성 동일 md5), docs/design/stage9-plan.md, 갱신 README.md·stage3/README.md·THIRD-PARTY-NOTICES.md·AGENTS.md·docs/research/gltf-coverage.md.

**규모/의존성**
- 규모: 약 900~1,300 LOC(예상): engine.rs ~200-260(계측·scratch·CMYK/WebP·transform uniform/shader·emissive), glb.rs ~200-260(화이트리스트·확장 파싱·mime/texInfo), main/store ~70-90(throttle·wait_ms), mcp/mcp_client ~90-130, fixtures ~150-200, bench_perf.py ~250-300, 신규 scene/smoke ~200-300, 문서 ~80-120. WebP 제외 시 ~700-1,000 LOC. 난이도 중간~높음, worker 1명 기준 2~4일 상당.
- 의존성: 기존 직접 의존 변경 없음: psychoscript =0.9.0(MIT), psychoscript-std =0.7.0(MIT), wgpu 31.0.1(MIT OR Apache-2.0), pollster 0.4, png 0.18.1, jpeg-decoder 0.3, serde/serde_json 1(THIRD-PARTY-NOTICES.md:15-25; stage3/Cargo.toml:16-28). JPEG CMYK는 기존 jpeg-decoder 0.3.2의 PixelFormat::CMYK32를 그대로 사용(로컬 cargo 캐시 소스에서 CMYK32 variant 확인 — 작업 트리 외부 근거, 빌드 시 Cargo.lock 고정 0.3 계열 확인). WebP는 로컬 cargo 캐시에 image-webp-0.2.4/0.2.5 .crate가 있으나 작업 트리 밖이며 라이선스·전이 의존·pure Rust 여부 미확인: 착수 전 오프라인 Cargo metadata/LICENSE 대조로 MIT/Apache/BSD 등 GPL-3과 호환·네이티브 빌드 없음·다운로드 0 확인 후에만 stage3/Cargo.toml+Cargo.lock에 1개 추가하고 THIRD-PARTY-NOTICES.md에 라이선스/저작권 1행 추가. 대안: image crate(무거운 전이 의존)/webp crate(C 빌드) — 부적합 시 중단 조건으로 WebP+EXT_texture_webp 제외. KTX2는 ktx2+basis-universal 트랜스코더(C++/네이티브·오프라인 미확인)와 예산/밉/플랫폼 feature 변경이 필요해 비범위. Python은 표준 라이브러리만(make_gltf_fixtures/bench_perf), ffmpeg/ffprobe는 기존 외부 도구 그대로. 네트워크 다운로드·설치 0.
- 열린 질문:
  - WebP 포함 여부: 권장 — 착수 전 image-webp 라이선스·pure-Rust·오프라인 빌드 확인 통과 시 포함, 실패 시 즉시 WebP+EXT_texture_webp 제외하고 CMYK+나머지 확장만 진행(중단 조건). 메인 승인 필요.
  - 성능 수치 임계 확정: 권장 규칙 — before 실측에서 O1/O2/O3 대상 비중 ≥5%일 때만 적용, 적용 항목 대상 단계 중앙값 ≥20% 감소, 고정 씬 render_ms 악화 ≤3%, 목표 640x480 120f 씬 render_ms 중앙값 ≥8% 감소(초안; before 실측 후 stage9-plan에서 확정).
  - MCP wait_ms 계약: 권장 — 이름 wait_ms, 정수 0..=5000ms, 기본 0(기존 즉시 응답과 동일), status op과 hwaro_status에만 제공, 타임아웃 시 현재 상태 반환. 기존 클라이언트 호환 확인 포함.
  - 새 의존성/고지 정책: image-webp 채택 시 GPL-3.0-or-later 프로젝트와의 호환성 및 THIRD-PARTY-NOTICES·README 라이선스 기재를 승인하는지.
  - 산출물/네이밍: 새 파일명 smoke_gltf9.sh·smoke_mcp9.sh·scenes/gltf9_scene.js·scenes/mcp_stage9_scene.js·tools/bench_perf.py와 기존 GIF 유지(새 GIF/문서 이미지 추가는 보류)를 승인하는지.
  - KTX2를 Stage 9에서 명시적 에러 유지로 확정하는지(근거: 10종 extensions 0/0, docs/research/gltf-coverage.md:68).
- 조사 파일: docs/design/stage8-options.md:1-255(후보 C 173-255 포함 전문), docs/design/webgpu-daemon-design.md:60-82,106-125, docs/review/stage7.md:55-62, docs/review/stage8.md:1-60, docs/research/gltf-coverage.md:60-76,190-215; README.md:71-95,160-178; stage3/README.md:1-400(특히 14-45,91-135,306-400); THIRD-PARTY-NOTICES.md 전문; stage3/Cargo.toml:1-29; stage3/Cargo.lock 내 webp/jpeg 검색(웹프 디코더 없음 확인); stage3/src/main.rs:1-60,200-260,300-460,545-665,676-730,800-840; stage3/src/store.rs:1-80,195-238; stage3/src/engine.rs:20,40-70,100-160,273-385,536-560,655-760,772-800,830-930,1878-1915,2800-2840,3346,3391-3471,3595-3630,4354-4420,4480-4560,4620-4700,4775-4867,4940-4990,5090-5115,5230-5515,5770-5810; stage3/src/glb.rs:1-35,100-215,420-445,625-645,690-870,3420-3421,3441-3445; stage3/src/mcp.rs:134-190,285-345,485-592; stage3/examples/mcp_client.rs:240-275; stage3/tools/make_gltf_fixtures.py(함수·상수 grep: 461-465,525-570,1261-1265), stage3/tools/gltf_coverage_probe.py(구조 grep), stage3/smoke_mcp.sh(체크 grep 110-121,183-212,278-279), stage3/smoke_gltfext.sh:23-25,594, stage3/smoke_gltf8.sh:63-64, stage3/regress.sh:145-148,319; 작업 트리 외부 보조 확인: ~/.cargo/registry/src/.../jpeg-decoder-0.3.2/src/decoder.rs:41-51(CMYK32), ~/.cargo/registry/cache 내 image-webp-0.2.4/0.2.5 .crate 존재(라이선스 미확인)
- 미확인: shell 권한 거부(Permission denied: shell)로 git status/HEAD 확인, cargo build/test, 스모크, 벤치, 프로브를 실행하지 못함 — 성능 baseline 수치·빌드/테스트 통과는 전부 미검증.; image-webp 라이선스·전이 의존·pure-Rust 여부는 오프라인에서 확인하지 못함(로컬 .crate 존재만 확인).; hw_pbr_shade+uniform tail 확장(336→496B)이 slot_align 512를 유지하는지 실측 미확인(Metal 256 정렬 가정).; JPEG CMYK 실제 픽셀값/Adobe 반전 규약은 픽스처·실측 전까지 미확인.; tear/run.sh 계약 본문, smoke_gltf7.sh 본문, scenes/*.js 본문, docs/design/stage9 관련 이전 plan 문서(stage4~6)는 정독하지 않음.; Khronos 10종 프로브는 이번 세션에서 재실행하지 않았고 Stage 8 기록(docs/review/stage8.md:17,36; docs/research/gltf-coverage.md:193-202)을 인용했다.

## 후보 C Stage 9 후보 C — 씬 저작·애니메이션·산출물 완성도

hwaro 소비자는 OpenCode 세션의 에이전트다. 현재 코드는 설계 §0/§1이 약속한 컨택트시트가 전혀 없고, glTF 애니메이션은 단일 클립을 시간 클램프로만 샘플해 스킨/모프 CPU deform와 함께 크로스페이드할 수단이 없으며, hw.kit.camera의 up 옵션은 문서에만 있고 실제로는 하드코딩된 (0,1,0)을 쓰며, MCP 표면은 해상도·컨택트시트 요청과 결과의 로그/프레임/실패 정보를 에이전트에게 돌려주지 못한다. 이 계획은 4개 델리버러블(S9-A 컨택트시트, S9-B glTF 루프/구간·poseBlend, S9-C 카메라 up, S9-D MCP 저작/결과/오류 표면)로 이 실사용 갭을 닫는다. 모두 옵트인·신규 의존성 0·기존 4씬 baseline과 모든 스모크 md5 불변을 전제로 하며, CPU deform는 단일 패스로 유지하고 결정론은 2회 렌더 md5로 검증한다.

**지금 해야 할 근거**
- 설계 §0/§1은 에이전트 반환 아티팩트로 '컨택트시트'를 명시하지만 구현이 0건이다(docs/design/webgpu-daemon-design.md:10, :15, :116). stage3/src 전수 검색에서 contact/sheet 관련 코드 0, result.json은 mp4·frames·js_log 등만 담고(main.rs:406-424), hwaro_result 설명은 PNG 경로를 약속하지만(mcp.rs:163) 실제 응답에도 프레임 경로·시트 정보가 없다(mcp.rs:363-381).
- MCP 1등 표면이 씬 저작 치수를 노출하지 않는다: hwaro_render는 script/seed/frames/fps/session만 받고(mcp.rs:137-146), frames/fps만 params로 전달한다(mcp.rs:241). stage3/README.md:26-27은 'MCP hwaro_render는 640x480 기본값 유지, 320x240은 소켓 params로만'이라고 한계를 적고 있으며, 데몬 Params/ParamsOverride에는 이미 width/height가 있다(store.rs:31-40, 75-90).
- MCP 결과/오류 피드백이 에이전트 디버깅에 부족하다: tools_call은 Err일 때만 isError=true로 두고(mcp.rs:213-227), failed 잡도 hwaro_result가 ok:false를 Ok 페이로드로 돌려 'poll hwaro_status' 안내를 내며(mcp.rs:322-330), 성공 응답에 result.json의 js_log(main.rs:421)·frame 경로·texture_bytes가 없다(mcp.rs:363-381). hwaro_render 스크립트 설명도 원시 op만 안내한다(mcp.rs:142).
- glTF 애니메이션은 단일 클립 전용이다: Scene::pose(anim_idx,time)(glb.rs:326-329)와 AnimData::pose(glb.rs:2210-2245)가 한 클립만 샘플하고 시간은 키 범위 밖에서 클램프된다(glb.rs:2093-2097). JS API pose(time,animation)도 단일 클립이며(engine.rs:2240-2243), 호스트 gltfPose는 인덱스/이름 하나만 받고(engine.rs:5692-5755) pose 직후 apply_gltf_deform으로 공유 vbuf를 덮어쓴다(engine.rs:5755, 5161; docs/review/stage8.md:57). 그래서 스킨/모프 장면은 JS에서 두 자세를 블렌딩할 수 없고, mcp_demo_scene.js도 duration을 직접 나눠 루프를 수동 구현한다(mcp_demo_scene.js:7, 86-87).
- hw.kit.camera의 up 옵션은 문서에 있지만(stage3/README.md:75) 프렐루드가 up을 전달하지 않고(engine.rs:2105-2115), 호스트 카메라는 v3(0,1,0)을 하드코딩한다(engine.rs:2869-2874). 위에서 내려다보거나 롤한 카메라 연출이 불가능하고, 값을 줘도 조용히 무시된다.
- 최소 변경으로 닫을 수 있는 근거: PNG 디코드/인코드 경로와 png 0.18.1 의존성이 이미 존재하고(engine.rs:3391-3421, 5098-5107; Cargo.toml:23), 프레임 파일명 계약(frame_%04d.png)이 encode_mp4에 고정돼 있으며(engine.rs:5055-5064, 5789-5790), 기존 gltf_anim.glb에 Move/Spin/Pulse 3클립이 이미 있어(make_gltf_fixtures.py:297-299, 368-383) 블렌드 검증에 새 자산이 필요 없다.
- 기존 게이트 보존 근거: 옵트인은 신규 필드/인자 기본값으로, baseline은 4씬 PNG md5 manifest(regress.sh:141-149, baseline/manifest.json)로, 스모크 합격 문자열은 smoke_mcp.sh:10,110 및 docs/review/stage8.md 최종 게이트 표로 고정돼 있다.

**범위**
- S9-A 컨택트시트(옵트인): Params/ParamsOverride/Job에 contact_sheet 설정 추가(기본 없음=비활성), 렌더 완료 후 frame_%04d.png에서 결정적 선택(타일 수 T=min(tiles,frames), 인덱스 idx_k=floor(k*(frames-1)/(T-1)), T=1이면 0) 후 최근접 이웃 축소·행우선 그리드 합성해 artifacts/<job>/contact_sheet.png 생성. 신규 모듈 stage3/src/sheet.rs, 결과 JSON/Job/MCP result에 경로·치수·선택 프레임·bytes 기록. 텍스트 라벨 없음(폰트 의존성 회피).
- S9-B glTF 애니메이션 재생 저작: glb.rs의 AnimData::pose를 '클립 로컬 자세 샘플링'과 'world/deform Inst 구성'으로 분리하고 다중 클립 poseBlend를 추가(가중 평균: translation/scale/morph weights 선형, rotation은 클립 순서대로 최단경로 가중 nlerp 후 정규화; 가중치 합 정규화, 1..=8 클립, 단일 클립은 기존 pose와 동일 경로). engine.rs에 __hw.gltfPoseBlend 호스트 op를 추가하고 deform는 기존 apply_gltf_deform 1회만 적용. JS 프렐루드 pose(t, anim?, {loop: clamp|repeat|pingpong, start, end})와 poseBlend(clips) 및 wrapTime 헬퍼를 제공하되, 옵트인 없는 기존 pose 호출은 인자·동작 비트 동일.
- S9-C hw.kit.camera up 옵션 구현: 프렐루드에서 up을 전달하고 카메라 op가 [finite vec3] up(기본 [0,1,0])을 검증·적용. view 행렬과 Camera basis(fwd/right/up)에 동일 up을 사용해 analytic self-check 일관성 유지, 시선과 평행/영벡터/비유한 up은 명시적 에러. 기본 경로 산술 순서를 유지해 baseline md5 불변.
- S9-D MCP 저작·결과·오류 표면 완성: hwaro_render 스키마에 width/height(1..4096)와 contact_sheet {tiles 1..32, tile_width 16..512, cols 1..8} 추가 및 설명을 hw.kit/*(gltf pose/poseBlend 포함)로 갱신. hwaro_result에 frames_dir/artifacts_dir/frame_pattern('frame_%04d.png')/png_count/contact_sheet(+exists)/js_log_lines/js_log_tail(마지막 20줄)/texture_bytes 추가, failed 잡은 ok:false·isError=true로 종결 오류를 그대로 반환하고 'poll' 안내 제거. README/stage3 README/AGENTS/docs/design/stage9-plan.md 갱신.
- 공통 가드: 신규 Rust/Python 의존성 0, 기존 4씬 baseline md5·기존 스모크(GL7/GL8/EXT/HARD/MCP 등)·tear 7계약 불변, 새 기능은 요청/옵트인 시에만 동작, 새 스모크는 자기 run/artifacts 네임스페이스만 사용.

**비범위**
- 렌더 품질: GGX/PBR/IBL/다광원/그림자 개선, BLEND 깊이 정렬, MASK 그림자(후보 A 소관).
- 성능·포맷·확장: readback/할당/journal/폴링/connect 최적화, wait_ms long-poll, bench_perf, JPEG CMYK/WebP/KTX2, extensions 화이트리스트, TEXCOORD_1+(후보 B 소관; 구 stage8-options 후보 C의 C1~C3는 채택하지 않음).
- glTF 스키닝/모프 파서 확장, GPU 스키닝, JOINTS_1/WEIGHTS_1, sparse, 외부 URI, morph TANGENT 셰이딩.
- 새 프리미티브(cylinder/cone/torus), 절차적 텍스처/데이터 URI 텍스처, 재질 알파/BLEND, 비균일 스케일, 직교 카메라, 카메라 up 외 추가 카메라 옵션, 트윈 타임라인/지연/시퀀스.
- 컨택트시트 텍스트/프레임 번호 라벨(폰트·래스터라이저 의존성), 컨택트시트 기본 ON, GIF/썸네일 생성, MP4 외 신규 미디어 포맷.
- 기존 4씬 baseline 재촬영(BLESS), 기존 스모크 기대값/합격 문자열 변경, main 렌더 루프/파이프라인/uniform 구조 변경.

**변경 지점**
- stage3/src/store.rs:31-40 (Params): contact_sheet: Option<ContactSheetCfg> + serde(default) 추가; ContactSheetCfg{tiles:u32(default 12), tile_width:u32(default 160), cols:Option<u32>} 및 Default 구현.
- stage3/src/store.rs:57-70 (Params::validate): contact_sheet 검증 — tiles 1..=32, tile_width 16..=512, cols 1..=8, 실제 시트 치수(<=4096)와 메모리 상한 검사, 위반 시 'contact sheet: ...' 포함 bad_params.
- stage3/src/store.rs:75-90 (ParamsOverride::merged): contact_sheet: Option<ContactSheetCfg> 추가·병합(override 있으면 교체, 없으면 세션 값 유지); stage3/src/store.rs:115-136 (Job): #[serde(default)] contact_sheet: Option<String> 추가(구 jobs.json 호환).
- stage3/src/sheet.rs (신규): make_contact_sheet(out_dir, frames, cfg) -> SheetInfo{path,bytes,width,height,tile_width,tile_height,cols,rows,tiles,frame_indices,ms}. 선택 인덱스·최근접 샘플링·배경 [16,16,16,255]·그리드 배치·png 인코딩(엔진 encode_png와 동일 설정). 순수 함수 단위테스트(선택 인덱스 경계, 1프레임, tiles>frames, 축소 매핑, 콜스 초과 시트 검증) 포함.
- stage3/src/main.rs:1-15 모듈 선언에 mod sheet; stage3/src/main.rs:385-425: MP4 probe 통과 후 elapsed_ms 이전에 params.contact_sheet가 Some이면 sheet::make_contact_sheet 실행(실패 시 fail_job), result.json(406-424)에 contact_sheet 객체와 frame_pattern('frame_%04d.png') 조건부 기록, Job 갱신(432-443)에 contact_sheet 경로 저장.
- stage3/src/engine.rs:5055-5064, 5789-5790: 프레임 파일명/MP4 패턴 계약 확인(변경 없음). stage3/src/engine.rs:3391-3421 decode_png, 5098-5107 encode_png를 pub(crate)로 노출하거나 sheet.rs에서 동일 png crate 호출로 재사용(중복 시 함수 하나로 통일).
- stage3/src/glb.rs:292-330 (AnimData/Scene): ClipRef{anim:usize,time:f32,weight:f32}와 Scene::pose_blend/clips 검증(비어있음·>8·비유한·음수 가중치·합<=0·인덱스 범위·morph weights 길이 불일치 에러). Scene::pose 단일 클립 경로는 유지.
- stage3/src/glb.rs:2210-2318 (AnimData::pose): 채널 샘플링 루프(2217-2240)와 world/Inst/deform 구성(2241-2316)을 헬퍼로 분리해 pose와 blend가 공유; blend는 노드별 translation=Σw·t, scale=Σw·s, rotation=클립 순서 최단경로 가중 nlerp 후 정규화, morph weights=Σw·w(정규화); 단일 클립은 기존 pose로 위임(비트 동일); check_deform_instances 유지.
- stage3/src/glb.rs:3841 부근 단위테스트 모듈: 단일 클립 pose_blend==pose, 가중 평균(translation/scale/morph), 반대 부호 쿼터니언 nlerp, 가중치 정규화·검증 에러, 스킨+모프 블렌드 deform, 행렬 노드 처리 테스트 추가.
- stage3/src/engine.rs:2240-2255 (PRELUDE gltf): pose(time,animation,opts) 래퍼(옵트인 opts일 때만 JS에서 loop/start/end 시간 래핑; 기본 호출은 기존과 동일 인자), wrapTime(animation,time,opts), poseBlend(clips) 추가; 정적 파일 poseBlend는 명시적 Error.
- stage3/src/engine.rs:2312-2314 (Hw::globals): __hw.gltfPoseBlend 등록; stage3/src/engine.rs:5692-5770 (gltfPose/공통 노드 Val 생성): 핸들·클립 배열 검증(각 clip animation 인덱스/이름, time finite, weight finite>=0), Scene::pose_blend 호출, apply_gltf_deform 1회(engine.rs:5161, 5755 경로 재사용), 노드 Val은 gltfPose와 동일 헬퍼로 반환.
- stage3/src/engine.rs:2105-2115 (PRELUDE camera): opts.up이 있으면 전달; stage3/src/engine.rs:2848-2887 (camera_op): up=opt_vec3(기본 (0,1,0)), fwd×up 크기^2<1e-8이면 'hw: kit.camera up must not be parallel to the view direction' 에러, view=m4_look_at(pos,lookAt,up), right/up basis를 동일 up으로 계산(기본 (0,1,0)일 때 기존 산술 순서 동일).
- stage3/src/mcp.rs:134-190 (tool_defs/initialize): hwaro_render properties에 width/height(1..4096), contact_sheet 객체 추가, script 설명을 hw.kit/*·gltf pose/poseBlend로 갱신; hwaro_result 설명을 실제 반환 필드와 일치; initialize instructions 갱신.
- stage3/src/mcp.rs:233-280 (tool_render): params 전달 루프(241)에 width/height/contact_sheet 포함; 응답에 요청 contact_sheet·해상도 에코.
- stage3/src/mcp.rs:290-381 (tool_status/tool_result): failed 잡은 ok:false·error·frames_done/total·note 'job failed (terminal)' 반환; 성공 응답에 frames_dir/artifacts_dir, frame_pattern, png_count, contact_sheet(+exists, result.json에서 파싱·파일 존재 확인), js_log_lines, js_log_tail(마지막 20줄), texture_bytes 추가.
- stage3/src/mcp.rs:213-227 (tools_call): isError를 Result Err뿐 아니라 payload.ok==false일 때도 true로 설정(성공 호출 영향 없음 확인).
- stage3/scenes/stage9_scene.js (신규): 카메라 up(top-down/rolled) 픽셀 probe, pose repeat/pingpong/range 시간 검증, poseBlend 단일·TRS·스킨(gltf_skin Rotate)·모프(gltf_morph Morph) 중간값, 음성 인자(범위 밖/가중치 음수·합 0/클립 9개) 케이스 로그. 기존 scenes/*.js는 수정 금지.
- stage3/smoke_stage9.sh (신규): 자기 run/stage9·artifacts/stage9 네임스페이스, 빌드→데몬→2회 렌더 md5→컨택트시트 활성/비활성·치수·타일 픽셀 대조·부적합 설정 거부→애니메이션/카메라 픽셀·로그 검증→Python stdio로 hwarod mcp 스키마/결과/실패 isError 검증→마지막 줄 STAGE9 SMOKE OK.
- README.md:69-83, 125-133, 157-172; stage3/README.md:13-16, 19-48, 73-84, 377-436; AGENTS.md 현재 상태; docs/design/stage9-plan.md(신규), docs/review/stage9.md(검수 후): API·MCP 인자/반환·한계(라벨 없음, 컨택트시트 옵트인, nlerp 정의, up 검증) 갱신.

**구현 단계**
1. 1. 기준선 고정(변경 전): 트리 clean(0)과 HEAD b0d08da 확인, stage3에서 cargo test --release(현재 25 passed)·regress.sh(BASELINE OK (4))·기존 스모크·smoke_mcp MP4 md5(aad847a858c42ead5cfe277df2d9ea18, 78573B)·smoke_gltf7/8 프레임 md5를 ignored 로그(stage3/run/stage9_before.log)로 저장. 검증: 저장된 수치가 문서(stage3/README.md:41, docs/review/stage8.md 최종 게이트)와 일치.
2. 2. S9-A 컨택트시트: store.rs 설정/검증/Job, sheet.rs 구현+단위테스트, main.rs 렌더 후 생성·result.json/Job 기록, mcp.rs 결과 노출. 검증: cargo test 신규 sheet 테스트 pass, smoke_stage9.sh의 컨택트시트 절에서 활성 2회 contact_sheet.png md5 일치·치수/bytes/선택 인덱스·타일 픽셀 공식 대조, 비활성 잡 무파일, 부적합 설정 거부.
3. 3. S9-B 애니메이션: glb.rs pose 샘플/구성 분리+pose_blend+단위테스트, engine.rs gltfPoseBlend op+프렐루드 래퍼. 검증: cargo test의 blend 단위테스트 pass; smoke_stage9.sh에서 기존 pose 호출 프레임 md5 불변, repeat/pingpong/range 래핑 시간과 pose 로그 일치, 단일 클립 poseBlend==pose PNG md5, skin/morph 중간 자세 픽셀 공식 대조, 잘못된 클립 에러+데몬 생존.
4. 4. S9-C 카메라 up: 프렐루드 전달+host 검증/basis. 검증: smoke_stage9.sh에서 up=[0,0,-1] top-down 픽셀 기대 일치, 평행/영벡터 up 명시 에러, 기존 카메라 씬 baseline md5 불변.
5. 5. S9-D MCP 표면: mcp.rs 스키마/전달/결과/실패 isError, 문서 갱신. 검증: smoke_stage9.sh의 stdio MCP 절이 tools/list 스키마·설명, width=320/height=240 렌더 결과·PNG 치수, contact_sheet 결과/존재, 실패 잡 isError=true·error 문자열, js_log_tail/frames_dir 반환을 검사; 기존 smoke_mcp.sh는 'MCP SMOKE OK pass=10 fail=0'과 기존 MP4 md5 유지.
6. 6. 전체 회귀·문서: cargo test --release, regress.sh, 기존 스모크 전부, tear --node, 캐시 있으면 Khronos 재프로브 10/10, git diff --check, README/stage3 README/AGENTS/stage9-plan 갱신 후 reviewer 검수. 검증: 각 명령 exit 0 및 지정 합격 문자열, 산출물 파일 존재, reviewer 실행 clipboard 없는 git status 0.

**검증**
- 작업 트리 청결(조사 단계, reviewer 실행): git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage9 status --porcelain | wc -l → 0, HEAD b0d08da. 이 planner는 마지막 셸 재확인 권한이 거부되어 verdict=미검증으로 보고(초기 확인값 0, 쓰기 0회).
- 빌드·단위테스트: cd stage3 && cargo build --release --bins --examples && cargo test --release → exit 0, failed 0, 기존 25개+신규(sheet 선택/축소/그리드, pose_blend 단일·가중평균·nlerp·검증에러·skin/morph, camera up 검증) 모두 pass.
- 새 스모크: bash stage3/smoke_stage9.sh → 마지막 줄 'STAGE9 SMOKE OK'; 2회 렌더의 씬 PNG 전 프레임 md5 일치 및 contact_sheet.png md5 일치; 시트 치수/bytes/result.json·MCP 필드 일치, 타일 픽셀이 선택 프레임의 최근접 매핑 공식과 일치(±0), 기본 비활성 잡은 contact_sheet.png 부존재; pose repeat/pingpong/range 로그가 기대 시간·pose 로그와 일치; poseBlend 단일 클립==pose PNG md5 동일, skin Rotate 0/1 0.5/0.5→45°·morph Morph 0/1 0.5/0.5→shift (0.2,0.2) 기대 영역/픽셀 통과; 카메라 up top-down/rolled 픽셀 통과·평행 up 에러; 잘못된 blend/카메라/시트 인자 전부 명시 에러 후 데몬 생존.
- 기존 baseline 불변: cd stage3 && bash regress.sh → 'BASELINE OK (4)', baseline/manifest.json의 4씬(kit 120, gltf 48, postfx 120, texlight 24) PNG md5 전부 구현 전 값과 동일.
- 기존 스모크 회귀: for s in smoke.sh smoke_postfx.sh smoke_texlight.sh smoke_multitex.sh smoke_scenefinish.sh smoke_gltf.sh smoke_gltfext.sh smoke_gltfhard.sh smoke_gltf7.sh smoke_gltf8.sh smoke_mcp.sh; do bash stage3/$s || exit 1; done → 각 기존 합격 문자열 유지; smoke_mcp.sh는 'MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1'(구현 전 기준선과 동일; 다르면 실패로 간주하고 중단).
- MCP 경유 검증(smoke_stage9.sh 내): hwarod mcp --root <tmp> stdio JSON-RPC로 tools/list 호출 → hwaro_render properties에 width·height·contact_sheet 존재, 설명에 hw.kit/poseBlend 포함; hwaro_render(width=320,height=240,frames=4,contact_sheet={tiles:4,tile_width:64,cols:2}) → result.json params 320x240·시트 128x(2*48) 생성·hwaro_result contact_sheet.path/exists=true·frames_dir/frame_pattern='frame_%04d.png'/png_count=4/js_log_lines 존재; 잘못된 스크립트 잡의 hwaro_result는 isError=true·ok=false·error 비어있지 않음·note에 poll 없음.
- tear 계약·호환: bash stage3/tear/run.sh --node → 'TEAR CONTRACT OK (7)'; 구 session/jobs JSON(contact_sheet 필드 없음) 로드·재제출 성공 확인(단위/스모크).
- Khronos 재프로브(조건부): stage3/run/gltf_probe/samples 10종 캐시가 존재할 때만 python3 stage3/tools/gltf_coverage_probe.py --no-build → summary.render_ok=10, failed=[]; 캐시 부재 시 생략하고 보고서에 미검증 표기.
- 정적 확인: git diff --check → 출력 없음; Cargo.toml/Cargo.lock에 신규 crate 추가 0; 산출물 파일 존재: stage3/src/sheet.rs, stage3/scenes/stage9_scene.js, stage3/smoke_stage9.sh, docs/design/stage9-plan.md, 갱신 README.md·stage3/README.md·AGENTS.md.

**리스크**
- 컨택트시트 PNG md5는 png crate 버전/압축 기본값에 종속 → 같은 빌드·같은 머신의 2회 렌더 md5만 게이트하고(MP4와 동일 정책), 시트 md5를 baseline/manifest.json에 넣지 않는다. 다른 빌드 간 비교는 치수·선택 프레임·픽셀 매핑으로만 검증.
- 컨택트시트 디코드/합성 메모리 폭주(타일 32×512, 4096² 프레임) → Params::validate에서 tiles<=32, tile_width<=512, cols<=8, 시트 치수<=4096 및 예상 바이트 상한을 강제하고 선택 프레임만 순차 디코드. 초과 시 명시적 bad_params.
- Params/ParamsOverride/Job serde 확장이 세션 스냅샷·기존 jobs.json과 충돌 → 신규 필드 전부 serde(default), 구 JSON 로드 단위/tear 스냅샷 계약으로 확인. 실패 시 스냅샷 필드 직렬화 방식을 수정하지 않고 중단·보고.
- pose 프렐루드 래퍼가 기존 호출의 숫자·인자 순서를 바꿔 기존 glTF/GLTFEXT/GLTF7/GLTF8/MCP md5를 흔들 위험 → opts가 없으면 정확히 기존 인자로 __hw.gltfPose를 호출하고, 정적 파일 조기 반환을 유지. 기존 스모크 전 프레임 md5로 게이트; 2회 연속 실패 시 래퍼를 분리 함수로 되돌린다.
- 쿼터니언 블렌딩은 클립 순서·부호 절반구에 따라 결과가 달라질 수 있음 → 클립 입력 순서 고정, 첫 비영 가중치 쿼터니언 기준 최단경로 부호 정렬, 가중 nlerp 후 정규화로 문서화하고 반대 부호·45° 중간값 단위테스트로 고정. 단일 클립은 기존 pose 위임으로 비트 동일.
- 스킨/모프 블렌드에서 공유 vbuf deform 충돌 → pose_blend도 check_deform_instances를 유지해 같은 deform prim 다중 인스턴스를 명시 에러로 거부(Stage 8 한계 보존, docs/review/stage8.md:57).
- 카메라 up 적용이 기본 (0,1,0) 경로의 산술 순서를 바꿔 baseline을 흔들 위험 → 기본값일 때 기존과 동일한 연산 순서·m4_look_at 입력을 유지하고 baseline 4씬 md5와 모든 카메라 스모크로 확인. 기존 씬 중 up과 평행한 카메라가 있어 실패하면 기본 경로 호환을 우선해 그 씬만 마이그레이션하지 말고 보고.
- MCP isError 의미 변경(ok:false→isError=true)이 기존 클라이언트 기대와 충돌 → 성공 호출은 영향 없음; smoke_mcp.sh(pass=10 fail=0)로 확인하고, 실패 시 전역 변경 대신 tool_result failed 분기에만 한정한다.
- MCP 응답에 js_log 전체를 넣으면 3600프레임 로그로 페이로드가 커짐 → MCP에는 js_log_lines/js_log_tail(20줄)만, 전체는 기존 result_json 경로로 유지.
- 범위 팽창(프리미티브/텍스처/성능/포맷 확장) → 비범위에 명시했고, 각 델리버러블 실패 시 해당 델리버러블만 되돌리고 나머지로 검수 제출(2회 연속 실패 시 중단).

**합격 기준**
- S9-A: params.contact_sheet가 있을 때만 artifacts/<job>/contact_sheet.png가 생성되고, result.json/MCP hwaro_result의 contact_sheet(path,exists,bytes,width,height,tile_width,tile_height,cols,rows,tiles,frames)가 디스크와 일치한다. 선택 인덱스는 T=min(tiles,frames)일 때 T==1이면 [0], 아니면 [floor(k*(frames-1)/(T-1)) for k in 0..T), 타일 픽셀은 최근접 매핑(src_x=floor(x*src_w/tile_w))으로 대조해 오차 0이며, 2회 렌더 md5 동일. contact_sheet 미지정 잡은 파일 부재·기존 필드 불변.
- S9-A 입력 검증: tiles 0/33, tile_width 8/513, cols 0/9, 유효하지 않은 형태는 create_session/submit에서 bad_params로 거부되고 잡이 생성되지 않는다.
- S9-B: 기존 pose(t,anim?) 호출 경로는 기존 스모크 프레임 md5와 동일. pose(t,anim,{loop:'repeat'|'pingpong',start,end})는 경계 포함 결정적 래핑 공식과 일치하는 시간으로 host에 전달된다. poseBlend는 1..=8 클립을 받아 translation/scale/morph weights 가중 선형 평균, rotation 최단경로 가중 nlerp 후 정규화, 가중치 합 정규화를 수행하고, 단일 클립은 pose와 PNG md5 동일; gltf_skin Rotate 0/1 0.5/0.5와 gltf_morph Morph 0/1 0.5/0.5의 중간 자세가 픽셀 기대치를 통과한다.
- S9-B 경계: 빈 배열·9클립·음수/비유한 가중치·가중치 합 0·범위 밖/음수/비정수 animation·미존재 이름은 'hw: gltfPoseBlend ...' 명시 에러로 잡 실패, 데몬 생존; 같은 deform prim 다중 인스턴스 에러 유지.
- S9-C: hw.kit.camera({up:[0,0,-1]}) 등 비기본 up이 렌더 방향을 실제로 바꾸고 top-down/rolled 픽셀 기대와 일치; up이 시선과 평행하거나 영벡터/비유한이면 명시 에러; up 미지정 렌더는 기존 baseline과 md5 동일.
- S9-D: tools/list에서 hwaro_render properties에 width/height/contact_sheet가 있고 설명이 hw.kit/gltf/poseBlend를 안내한다. width=320,height=240 요청이 params/결과 PNG 치수에 반영되며 기본 640x480은 유지된다. hwaro_result 성공 응답에 frames_dir/frame_pattern/png_count/contact_sheet(+exists)/js_log_lines/js_log_tail/texture_bytes가 있고, 실패 잡은 ok=false·isError=true·비어있지 않은 error·poll 안내 제거 상태다.
- 회귀·결정론·의존성: cargo test --release failed 0(기존 25+신규), bash regress.sh 'BASELINE OK (4)', 기존 스모크 11종 기존 합격 문자열 및 smoke_mcp MP4 md5/bytes 동일, tear 'TEAR CONTRACT OK (7)', 새 스모크 2회 렌더 전 프레임+시트 md5 일치, Cargo.toml/Cargo.lock 신규 crate 0, git diff --check clean, reviewer 실행 시 git status --porcelain | wc -l == 0.

**규모/의존성**
- 규모: 약 900~1,300 LOC: sheet.rs 150~220 + 단위테스트 60~80, store/main 70~100, glb blend/분리 120~170 + 테스트 80~120, engine prelude/op/camera/deform 재사용 100~150, mcp.rs 80~120, scenes/stage9_scene.js 120~180 + smoke_stage9.sh 220~320, 문서 80~120. 중간 규모·중간 위험(worker 1명 순차 1~2일 상당, 전부 기존 구조 재사용·신규 의존성 0).
- 의존성: ["신규 의존성 0. 기존 직접 의존만 사용: png 0.18.1(MIT OR Apache-2.0, stage3/Cargo.toml:23), serde/serde_json 1(MIT OR Apache-2.0, Cargo.toml:25-26), wgpu/psychoscript 등 기존 스택 변경 없음. THIRD-PARTY-NOTICES/라이선스 고지 변경 불필요.", "Python 3 표준 라이브러리만 스모크 스크립트 작성에 사용(기존 방식), ffmpeg는 기존 MP4 경로만 사용하고 컨택트시트는 PNG crate로 직접 생성.", "새 crate/네트워크 다운로드/설치가 필요해지면 해당 델리버러블을 중단하고 사람에게 보고(중단 조건). 라벨(Font) 등 새 의존성은 명시적 비범위."]
- 열린 질문:
  - 컨택트시트 활성화 방식: 옵트인(contact_sheet 객체 지정 시만, 권장 — 기존 옵트인 원칙과 스모크 불변) vs 모든 잡 기본 생성(설계 §0의 '반환한다' 문구 해석). 권장: 옵트인 + MCP/README에 예시 명시.
  - 시트 기본값: tiles=12, tile_width=160, cols=ceil(sqrt(min(tiles,frames))), 배경 [16,16,16,255], 최근접 이웃, 라벨 없음. 권장: 그대로 승인. 라벨 필요 시 별도 후속.
  - 블렌드 API 이름/형태: model.poseBlend([{animation,time,weight},...]) + __hw.gltfPoseBlend(handle, clips) vs pose 확장. 권장: 별도 poseBlend(기존 pose 시그니처·md5 불변). rotation 블렌드 정의는 클립 순서 최단경로 가중 nlerp 후 정규화(권장) vs slerp 체인.
  - 루프/구간 래핑 위치: JS 프렐루드(pose opts/poseBlend 각 클립 opts)에서 wrapTime 적용(권장 — 호스트의 기존 클램프 계약 불변) vs 호스트 인자 확장. repeat는 [start,end) 모듈로, pingpong은 2L 주기로 end/start 포함(경계 시맨틱 승인 필요).
  - MCP 변경 범위: hwaro_render에 width/height/contact_sheet 추가(기본 640x480 유지), hwaro_result에 frames_dir/frame_pattern/png_count/contact_sheet/js_log_tail/texture_bytes 추가, failed 잡은 isError=true로 반환(권장). js_log 전체 대신 tail 20줄로 제한하고 전체는 result_json으로 남기는 정책 승인 필요.
  - tools_call의 isError를 모든 ok:false 페이로드에 적용(권장, MCP 표준) vs failed 결과 분기에만 한정할지 확정 필요.
  - 카메라 up: 기본 [0,1,0], 시선과 평행 시 명시 에러(권장). 직교/스크린 오프셋 등 추가 카메라 기능은 후속 비범위로 둘지 확정.
- 조사 파일: docs/design/webgpu-daemon-design.md:1-120 (전체, §0~§10); docs/design/stage8-options.md:1-~650 (후보 A/B/C 초안·형식); docs/design/stage8-plan.md:1-120; docs/review/stage8.md:1-62 (전체); docs/review/stage7.md:전체; README.md:전체; stage3/README.md:1-135, 250-440 (19-48 MCP 절 포함); stage3/src/mcp.rs:1-600 (전체); stage3/src/store.rs:1-70, 25-145; stage3/src/main.rs:1-240, 240-520, 385-450, 520-860; stage3/src/engine.rs:1-120, 1840-1915, 1920-2340, 2420-2465, 2560-2670, 2670-3230, 3385-3430, 3655-3775, 5050-5107, 5090-5165, 5680-5800; stage3/src/glb.rs:240-370, 480-575, 1730-1810, 1980-2010, 2050-2322, 3820-3860; stage3/scenes/kit_scene.js:전체; stage3/scenes/gltf8_scene.js:전체; stage3/scenes/gltfext_scene.js:1-120; stage3/scenes/gltf7_scene.js:1-30; stage3/scenes/mcp_demo_scene.js:전체; stage3/smoke_mcp.sh:전체; stage3/smoke_gltf8.sh:1-140 + 140-400 일부; stage3/regress.sh:1-300; stage3/tools/make_gltf_fixtures.py:1-200, 297-397, 707-1040, 1040-1290; stage3/Cargo.toml:전체; stage3/examples/mcp_client.rs:180-360; stage3/baseline/manifest.json:1-40; docs/research/rune-ui-outline.md:5 (rg로 확인)
- 미확인: 최종 검증 명령(git status --porcelain) 재실행 불가: tools.shell이 Permission denied로 거부됨(2회 시도 후 중단). 조사 시작 시 동일 명령이 0을 반환했고 쓰기 도구는 사용하지 않았으나, 최종 상태는 reviewer 확인 필요.; stage3/src/engine.rs 전체(약 246KB)는 미독; 스키닝/모프 deform 내부 구현 세부는 apply_gltf_deform 시그니처(5161-5164)와 호출부(5755)만 확인.; stage3/src/main.rs 860행 이후와 store.rs 일부, smoke.sh/smoke_gltf7.sh/smoke_gltfext.sh/smoke_gltfhard.sh/smoke_scenefinish.sh 본문, tear 계약 소스, stage3/tools/gltf_coverage_probe.py 본문, stage3/assets/README.md, docs/research/*(gltf-coverage, psychoscript 등)는 읽지 않음(미확인).; Khronos 10종 캐시 표본(stage3/run/gltf_probe/samples) 존재 여부와 재프로브 실행 결과는 미확인.; 실제 구현·빌드·테스트·수치 측정은 하지 않음(읽기 전용 계획); 제시한 LOC·기본값·기대 오차는 설계 기준이며 구현 단계에서 실측 확정 필요.

## 계획 세션 판정

| 후보 | planner 판정 | 근거 1줄 |
|---|---|---|
| A | 미검증 | 검증 명령 `git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage9 status --porcelain \| wc -l` → 실행 불가(사유: shell Permission denied: shell — 이 세션에서 git 명령 차단). 조사는 rg/sed/read로만 수행했고 파일 쓰기·git 변경 없음; reviewer가 해당 명령을 실행해 0을 확인해야 한다. |
| B | 미검증 | 검증 명령 `git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage9 status --porcelain \| wc -l` 실행 불가: shell 호출이 `Error: Permission denied: shell`로 거부됨. 조사는 tools.read만 사용했고 파일 쓰기·git 변경·네트워크는 하지 않았으므로 reviewer가 해당 명령으로 0을 확인해야 한다. |
| C | 미검증 | 조사 시작 시 tools.shell로 `git -C /Users/heojeongho/.local/share/opencode/worktree/e49238/stage9 status --porcelain \| wc -l` 실행 → `0`(HEAD b0d08da) 확인. 이후 최종 재확인 시 tools.shell이 `Permission denied: shell`로 거부되어 검증 명령을 다시 실행하지 못했고, 파일 쓰기·git 변경·네트워크는 0회 수행. 최종 트리 clean 여부는 reviewer가 같은 명령으로 확인해야 함. |

## 메인 추천 (2026-12-15)

**추천: 후보 A — 렌더 품질(opt-in GGX PBR·최대 4방향광·절차적 hemisphere IBL·PBR BLEND 정렬·MASK 그림자 캐스팅).**

- **이유 1 — 남은 가장 큰 렌더 한계**: Stage 8로 glTF 커버리지 축(Khronos 10/10)은 닫혔고, `docs/review/stage7.md`·`docs/review/stage8.md`에 남은 한계는 근사 PBR·단일 방향광·BLEND 미정렬·비-OPAQUE 그림자 제외다. 후보 A가 이 네 가지를 opt-in으로 닫는다.
- **이유 2 — 비용·리스크**: 후보 A는 신규 의존성 0, 변경이 `stage3/src/engine.rs` 중심(약 700~950 LOC)으로 통합 표면이 좁고, GGX/IBL/정렬/그림자를 픽셀 공식(±3/255)·md5 동치·음성 5종으로 검증한다. 기본 OFF에서 기존 4씬 baseline·GLTF7/8 md5·Khronos 10/10을 회귀 게이트로 고정한다.
- **대안 비교**: 후보 B는 계측·최적화·MCP 개선이 유용하지만 5개 델리버러블로 범위가 분산되고 WebP crate 라이선스 확인·중단 조건이 필요하다. 후보 C는 실제 갭(컨택트시트 코드 0건, `hw.kit.camera` up 미전달·하드코딩, MCP failed 잡 ok 페이로드)을 닫는 가치가 있으나 렌더 한계를 남긴다. 둘 다 Stage 10 이후 후속 트랙 후보로 보존한다.
- **메인 확인(2026-12-15)**: `git status --porcelain`은 `?? docs/design/stage9-options.md`만(코드 변경 0). 핵심 인용 재확인: `stage3/src/engine.rs:545` `UNIFORM_BYTES=336`, `297` 근사 `hw_pbr_shade`, `4834~` PBR BLEND 미정렬 주석·루프, `4678~` 비-OPAQUE 그림자 제외, `stage3/src/main.rs:333~` 매 프레임 `save_jobs`, `stage3/src/mcp.rs:137~` `hwaro_render`에 width/height/contact_sheet 없음, contact sheet 코드 `rg` 0건, `engine.rs:2105-2115`/`2869-2874` camera up 미전달·하드코딩, `engine.rs:2240-2243` glTF pose 단일 클립. planner 3건은 셸 권한 거부로 verdict=미검증이며, 산출물 존재·내용 일치는 메인이 확인했다.
- **확정 시 기본 결정(권장안)**: 추가 광원은 `hw.kit.light` 주광 포함 총 4개(`pbr.lights` 최대 3), `sortBlend`/`maskShadow` 기본 false, PCF 3×3 유지·MASK 캐스팅만 opt-in, uniform 480B에서 `slot_align` 불변이면 진행(변하면 중단·보고). Khronos 프로브는 opt-in OFF로 10/10 회귀만 확인하고 외부 표본 GGX 품질은 Stage 10에서 검토. 구현 시 이 워크트리에 Khronos 캐시 10종이 없으므로 main/stage8의 로컬 캐시(`stage3/run/gltf_probe/samples/`)를 사용한다.
