# Stage 6 계획 — glTF 실전 확장: 머티리얼·임베드 텍스처·노드 애니메이션 (2026-12-14)

상위 정본: `webgpu-daemon-design.md` §5. 이 문서는 **Stage 6의 범위·합격 기준·비목표**만 정한다.
출발 상태: Stage 5 완료(`588a4b3`, 2026-12-14) — `SCENEFINISH SMOKE OK` · `BASELINE OK (4)` · `GLTF SMOKE OK`.
작업 트리: 워크트리 `/Users/heojeongho/Desktop/My/hwaro-stage6`, 브랜치 `feat/stage6-gltfext`.

## 0. 결론

Stage 6 = **glTF 실전 확장** 세 단위. 지금 glb 로더는 `Box.glb` 같은 `baseColorFactor` 모델만 받고
텍스처·이미지·샘플러·애니메이션을 통째로 거부한다. 실사용 모델의 최소 공통분모인
**baseColor 텍스처**와 **노드 TRS 애니메이션**을 옵트인 없이(파일에 있으면 자동으로) 지원한다.

| 단위 | 내용 | 합격 기준 | 실패 시 |
|---|---|---|---|
| **S6-A** | glTF 머티리얼·임베드 PNG 텍스처: `baseColorTexture` + `TEXCOORD_0` + sampler(랩/필터/밉) + sRGB 업로드·예산·로그 | `GLTFEXT SMOKE OK` + **`GLTF SMOKE OK`·`BASELINE OK (4)` 유지** | 텍스처만 빼고 S6-B로 합격 기준 재확정 |
| **S6-B** | glTF 노드 애니메이션: `animations` TRS 채널(translation/rotation/scale), LINEAR/STEP/CUBICSPLINE, `model.pose(t, anim?)` | `GLTFEXT SMOKE OK` + **`GLTF SMOKE OK`·`BASELINE OK (4)` 유지** | 애니메이션을 빼고 S6-A로 합격 기준 재확정 |
| **S6-C** | 통합: authored fixtures + `smoke_gltfext.sh` + `scenes/gltfext_scene.js` + 픽셀·로그·음성 검증 + 문서 | `GLTFEXT SMOKE OK` (2회 렌더 PNG md5 전체 동일) | 실패 검사만 남기고 원인 기록 후 재확정 |

공통 원칙:
- **하위 호환**: `animations`가 없는 파일은 기존 평탄화·스케일 굽기 경로를 **비트 단위로 그대로** 탄다.
  `Box.glb`/`gltf_scene.js`/`smoke_gltf.sh`와 baseline 4씬이 무효과 게이트다.
- **새 의존성 0**: 기존 `png`·`serde_json`만 쓴다(JPEG/WebP/KTX2 미지원 — 명시적 에러).
- **새 호스트 op는 애니메이션 pose 1개만**(`__hw.gltfPose`). 텍스처는 기존 material/texture 파이프라인을 재사용한다.
- **fixture는 직접 작성**: 외부 다운로드·baku 참조 없음. `stage3/tools/make_gltf_fixtures.py`(python3 표준 라이브러리만)가
  결정론적으로 `stage3/assets/*.glb`를 생성하고, `assets/README.md`에 출처(직접 작성)·재생성을 기록한다.

## 1. S6-A — glTF 머티리얼 + 임베드 PNG 텍스처

현재: `glb.rs`는 `textures/images/samplers`가 있으면 거부, material은 `baseColorFactor`만 읽고 prim은 uv가 없다.
엔진에는 이미 텍스처 파이프라인(`pipeline3d_tex`, `bgl_tex`, `TexEntry`, `decode_png`, `upload_texture`, mip 체인)이 있다.

지원 범위(옵트인 자동):
- `pbrMetallicRoughness.baseColorFactor`(기존, RGBA) → `Mat.color`. `alphaMode`는 없거나 `"OPAQUE"`만 허용, `BLEND`/`MASK`는 명시적 에러.
- `pbrMetallicRoughness.baseColorTexture: { index }`:
  - `textures[index].source` → `images[image]`. `sampler`는 선택(없으면 기본값). `extensions`/`KHR_texture_transform`은 거부(전역 `extensionsUsed`/`extensionsRequired` 거부 유지).
  - 이미지는 **임베드 PNG만**: `bufferView` + `mimeType == "image/png"`, `uri` 없음(외부·data URI 거부), buffer는 0(BIN)만. 기존 `decode_png` 재사용, 4096px 상한·8-bit 규격 동일(팔레트 PNG 거부).
  - 업로드는 **sRGB**: `Rgba8UnormSrgb`(`srgb: true`) — glTF baseColor 텍스처는 sRGB 인코딩이므로 하드웨어가 선형으로 디코드한다.
  - sampler 매핑(글리프 enum): `wrapS/wrapT` 33071 ClampToEdge · 33648 MirroredRepeat · 10497 Repeat(기본 Repeat);
    `magFilter` 9728 Nearest · 9729 Linear(기본 Linear); `minFilter` 9728/9729/9984/9985/9986/9987
    (없으면 Linear·밉 없음). `*Mipmap*`이면 전체 밉 체인 생성(`mip_levels_for`·`generate_mips`), mipmap_filter는 Nearest/Linear.
    표에 없는 enum·잘못된 타입은 에러. 밉 체인은 `tex_bytes`에 체인 전체 바이트로 계상한다.
  - 중복 제거: 같은 job의 한 `loadGlb` 안에서 `(image index, sampler 설정)`이 같으면 업로드 1회, 같은 `TexEntry`를 공유.
  - 예산: `st.tex_bytes + needs > TEXTURE_CAP_BYTES`면 `hw: texture_budget_exceeded: ...` 에러, 성공 시 1회만 계상.
- `TEXCOORD_0`(필수): `baseColorTexture`를 쓰는 prim은 `TEXCOORD_0`가 있어야 한다(없으면 명시적 에러).
  `VEC2`, componentType `FLOAT 5126` 또는 `normalized: true`인 `UNSIGNED_BYTE 5121`/`UNSIGNED_SHORT 5123`만 허용.
  값은 그대로 f32 `[u,v]`로 디코드해 기존 `upload_uv`로 vertex buffer slot 1에 올리고 Mesh.uvbuf에 연결한다.
  glTF uv 원점은 top-left(WebGPU와 동일)이므로 **플립 없이** 통과시키되, 사분면 텍스처 픽셀 검사로 방향을 증명한다.
  `TEXCOORD_1` 이상은 무시(텍스처 변환 미지원).
- 계속 거부(명시적 에러, 이름 포함): `normalTexture`, `occlusionTexture`, `emissiveTexture`, `metallicRoughnessTexture`,
  `emissiveFactor`가 0이 아닌 경우, `alphaMode`가 OPAQUE가 아닌 경우, `skins`, `animations`(S6-B에서 켬), `morph targets`, `cameras`, `extensions*`, 외부 buffer/uri.
  `metallicFactor`/`roughnessFactor`는 엔진이 PBR 셰이딩이 아니므로 기존처럼 무시한다(문서에 명시).

구현(glb.rs ↔ engine.rs):
- `glb.rs`: `Material { color, base_color: Option<TexUse> }`, `TexUse { image, sampler: SamplerSpec }`,
  `SamplerSpec { wrap_u, wrap_v, mag, min }`(enum), `Image { name, mime, bytes }`를 `Scene`에 싣는다.
  `Prim`에 `uv: Option<Vec<f32>>`(또는 빈 vec)와 `texture: Option<TexUse>`(material 해석 결과) 추가.
  `load_materials`가 materials + textures + images + samplers를 교차 검증한다(인덱스 범위, 필수 필드, 타입).
- `engine.rs` `load_glb_op`: 이미지 디코드→업로드→TexEntry 등록→material 호출에 필요한 texture id를
  `hw.kit.gltf()` 노드에 `texture`(0=없음)로 돌려준다. JS prelude `gltf()`는 기존처럼 노드마다
  `__hw.material({ mesh, color, emissive: 0, texture: n.texture || undefined })`를 호출한다(기존 시그니처 그대로).
  prim의 uv는 `upload_uv`로 Mesh.uvbuf에 연결한다. `material_op`의 "glb primitives carry none" 에러는 uv 있는 glb에는 더 이상 걸리지 않는다.
- 로그(op_log, 1회):
  - 텍스처마다 기존 형식 재사용: `TEXTURE label=<path>#image<i> mip_levels=<n> format=Rgba8UnormSrgb bytes=<n> level0=<n>`
  - 모델 요약 1줄: `GLTF path=<path> bytes=<n> prims=<n> nodes=<n> images=<n> textures=<n> animations=<n> duration=<s>`
    (기존 Box.glb에도 남지만 픽셀·기존 smoke_gltf 검사에는 영향 없음 — js_log만 늘어난다.)
- 셀프체크: 텍스처 glb draw는 기존 텍스처 규칙대로 `expected_center`가 sampled=true → coverage(비배경) 완화,
  정확한 픽셀은 스모크가 공식(sRGB→linear·lambert k)으로 독립 검증한다. 비텍스처 glb는 기존 해석적 미러 유지.
- `glb.rs` 단위 테스트 갱신: 기존 `rejects_unsupported_features`의 textures/images/samplers/animations 기대를 새 범위로 바꾸고,
  PNG 임베드 파싱·uv 디코드(normalized u8/u16)·sampler 매핑·거부 케이스(JPEG·uri·normalTexture·BLEND·uv 누락·인덱스 범위)를 추가한다.

## 2. S6-B — glTF 노드 애니메이션 (TRS)

지원 범위:
- `animations[]`: `channels[{ sampler, target:{ node, path } }]`, `samplers[{ input, output, interpolation }]`.
  - `path`는 `translation` | `rotation` | `scale`만. `weights`(모프)·다른 경로는 명시적 에러.
  - `interpolation`: 기본 `LINEAR`, `LINEAR | STEP | CUBICSPLINE`만. 알 수 없는 값·`node` 누락·인덱스 범위 밖·중복 채널은 에러.
  - input: SCALAR f32, count≥1, 시간 오름차순(비감소). output: FLOAT, translation/scale=VEC3, rotation=VEC4.
    LINEAR/STEP는 count==keys, CUBICSPLINE은 count==3*keys(각 키마다 in-tangent, value, out-tangent).
  - 애니메이션 이름(없으면 빈 문자열/기본 표시), duration = 모든 sampler input의 마지막 시간 최대값(초).
- 평가(sampling) — 순수 CPU, 결정론:
  - 시간 < 첫 키: 첫 키 값. 시간 ≥ 마지막 키: 마지막 키 값(끝 구간 clamp; 루프는 장면이 시간을 wrap).
  - STEP: 직전 키 값. LINEAR: vec3 선형 보간, quaternion은 최단 경로 slerp(도트<0이면 부호 반전, normalize).
  - CUBICSPLINE: `u=(t-t0)/dt`, `h00=2u³-3u²+1, h10=u³-2u²+u, h01=-2u³+3u², h11=u³-u²`,
    `v=h00*v0 + h10*dt*out_tan0 + h01*v1 + h11*dt*in_tan1`(rotation은 normalize).
- 파일에 `animations`가 하나라도 있으면 **동적 포즈 모드**:
  - 노드 계층(부모→자식)과 로컬 TRS를 보존하고 prim 지오메트리는 노드 스케일을 굽지 않은 로컬 좌표로 1회만 업로드한다.
  - `pose(t, anim)`: 로컬 TRS에 채널 적용 → 월드 행렬 합성(`부모*로컬`) → 기존 `decompose`로 (pos, rot Euler, scale) 추출.
  - 엔진 draw는 균일 스케일만 지원하므로 **애니메이션 파일의 월드 스케일은 균일해야 한다**(`|s_i−s_0| ≤ 1e-4·max(1,s_0)`).
    비균일·0·음수(미러) 스케일은 `glb ... uniform world scale` 명시적 에러. (정적 파일은 기존처럼 비균일 스케일을 버텍스에 굽는다.)
  - 노드에 `matrix`가 있고 그 노드가 애니메이션 대상이면 에러(glTF 규격 위반).
- API:
  - `hw.kit.gltf(path)` 반환 확장: 기존 `{path, bytes, generator, prims, nodes}` 유지 + `animations: [{name, duration}]`, `duration`, `pose(time, animation?)`.
    - `nodes`: 정적 파일은 기존 그대로(scale:1 등); 애니메이션 파일은 anim 0의 t=0 포즈. 각 노드 `{name, mesh, pos, rot, scale, color, texture}`
      (`scale`은 균일 스칼라). 노드에 material이 적용된 mesh id가 이미 매핑된다.
    - `pose(time, animation?)`: 초 단위 time(유한수; 음수 허용→첫 키 clamp)과 animation(생략 시 0; 숫자=인덱스, 문자열=이름)을 받아 노드 배열 반환.
      정적 파일이면 시간 무시하고 `nodes`와 동일한 배열 반환(호스트 호출 없음). 애니메이션 파일이면 호스트 op 호출.
  - 새 호스트 op `__hw.gltfPose(handle, time, animation)` → 노드 배열. `State.gltf_assets: BTreeMap<u32, GltfAsset>`(per job) + `next_gltf`.
    핸들은 `loadGlb`이 반환·보관한다. 잘못된 핸들·time(비수/NaN)·animation(범위 밖·없는 이름)은 에러.
- 엔진 상태: `GltfAsset`이 prim→mesh id 매핑, 노드 트리, 애니메이션, prim별 color/texture 메타를 보관. `load_glb_op`은 static/animated 공통으로
  prim을 1회 업로드하고, animated면 `GltfAsset` 등록 후 `pose(0,0)`로 초기 노드를 반환한다. 정적 경로는 기존 평탄화·캐시·스케일 굽기 그대로.
- 셀프체크: animate된 draw도 `Draw3.pos/rot/scale`로 들어가므로 `expected_center` 해석적 미러가 그대로 동작한다(텍스처 없는 경우 exact).
- `glb.rs` 단위 테스트: STEP/LINEAR/slerp(최단 경로)/CUBICSPLINE 수식·clamp·계층 합성·비균일 스케일 거부·weights/알 수 없는 interpolation 거부.

## 3. S6-C — 통합 fixture·스모크·검증

fixture (`stage3/tools/make_gltf_fixtures.py`, 결정론적 생성; 결과물은 `stage3/assets/`에 커밋):
- `gltf_tex.glb`: 카메라 정면 quad 2개(좌/우 노드). 같은 임베드 PNG(2×2 사분면: TL 빨강, TR 초록, BL 파랑, BR 노랑 — sRGB 값은 128/255 회색도 포함해 sRGB 디코드 확인)
  를 공유하고, 왼쪽은 `baseColorFactor [1,1,1,1]`, 오른쪽은 `[0.5,1,0.5,1]`. sampler는 Nearest(픽셀 검사 안정).
- `gltf_wrap.glb`: 같은 텍스처를 uv 0..2로 샘플하는 quad 2개 — 하나는 ClampToEdge(가장자리 색 확장), 하나는 Repeat(사분면 패턴 반복).
- `gltf_anim.glb`: 부모-자식 계층과 애니메이션 2개 이상.
  - `"Move"`: translation LINEAR(왼쪽→오른쪽), 기간 1초.
  - `"Spin"`: rotation quaternion LINEAR(slerp, 예: 0→90° 또는 180°), 기간 1초.
  - `"Pulse"`: scale STEP 또는 CUBICSPLINE(확대), 기간 1초.
  - 자식 노드에 메시를 두어 부모 변환 합성도 확인.
- `gltf_anim_tex.glb`: 텍스처 + 애니메이션 조합 1개(텍스처가 애니메이션 중에도 유지되는지 확인).
- 부정 fixture(스모크가 `run/gltfext_neg/`에 생성): JPEG mime, 이미지 uri, alphaMode BLEND, normalTexture, TEXCOORD_0 누락,
  animation weights 경로, 알 수 없는 interpolation, 비균일 애니메이션 스케일.

장면 `stage3/scenes/gltfext_scene.js` + `stage3/smoke_gltfext.sh` (판정 `GLTFEXT SMOKE OK`, 자기 root/socket `run/gltfext`·`run/gltfext.sock`, 산출물 `artifacts/gltfext`만 사용; 다른 artifacts 불가침):
- 2회 렌더: 모든 프레임 PNG md5 동일, ffprobe 프레임 수, result.json frames, 2회 잡 결과.
- S6-A 픽셀:
  1. `gltf_tex.glb`: 왼쪽 quad 사분면 4점의 픽셀이 장면 로그의 빛/재질/baseColorFactor와 sRGB→linear·lambert k 공식 기대값과 ±tol 일치
     (uv 방향 증명, sRGB 디코드 증명). 오른쪽 quad는 `baseColorFactor`가 채널별로 곱해진 기대값과 일치(공식은 장면 값에서 계산, 상수 박기 금지).
  2. `gltf_wrap.glb`: ClampToEdge quad의 uv>1 영역이 가장자리 색, Repeat quad는 반복 사분면 색 — 두 quad 픽셀로 구분.
  3. 호스트 로그: `TEXTURE label=assets/gltf_tex.glb#image0 ... format=Rgba8UnormSrgb bytes=...` 가 **이미지 1회**만(노드 2개·material 2개 공유) 계상,
     `GLTF ... images=1 textures=1 animations=0` 요약, `result.json texture_bytes`가 기대 업로드 바이트와 일치.
- S6-B 픽셀:
  4. `Move`: t=0/중간/끝에서 오브젝트 centroid x가 왼쪽→중간→오른쪽으로 이동(공식/로그 기반), 끝 너머 시간은 마지막 프레임과 md5 동일(clamp).
  5. `Spin`: 중간 프레임이 t=0과 달라지고(회전 slerp), 이름 선택과 인덱스 선택 프레임 md5 동일(Move·Spin 둘 다).
  6. `Pulse`: 중간 스케일 확대로 실루엣/coverage 픽셀 수가 공식 비율만큼 증가(또는 해석적 center 미러와 일치).
  7. 계층 합성: 부모 이동+자식 회전의 동시 합성은 `glb.rs` 단위 테스트(`composes_parent_translation_with_child_rotation`)가 수식으로 증명하고, 장면은 Move 프레임의 자식 월드 pos 합성 승계와 Spin 프레임의 자식 회전을 각각 실측한다.
  8. `gltf_anim_tex.glb`: 애니메이션 프레임에서도 텍스처 사분면 색이 유지.
- 음성: 위 부정 fixture들이 각각 지정 에러 문자열로 잡 실패(`probe_reject` 패턴, 기존 스모크와 같은 방식). 기존 `GLTF SMOKE OK`·`BASELINE OK (4)` 유지.
- 마지막 게이트: `cargo test --release` + `smoke.sh`·`smoke_gltf.sh`·`smoke_postfx.sh`·`smoke_texlight.sh`·`smoke_multitex.sh`·`smoke_scenefinish.sh`·`smoke_gltfext.sh` + `regress.sh` + `tear/run.sh`(`RUNS=5`).

## 4. 비목표·리스크

비목표: 스킨(골격)·모프 타깃·카메라·메시/노드 외 애니메이션(weights)·애니메이션 블렌딩/크로스페이드·PBR 금속/거칠기 셰이딩·
노멀/오클루전/발광 텍스처·알파 블렌드/컷아웃·JPEG/WebP/KTX2·Draco/meshopt/KHR extensions·텍스처 변환·외부 URI·성능 최적화·기존 baseline/씬/스모크 수정.

리스크:
1. `glb.rs` 정적 경로 회귀: `animations` 없는 파일은 기존 평탄화·스케일 굽기·캐시 키를 그대로 유지해야 `Box.glb` baseline이 산다.
2. UV 방향/sRGB: 사분면 텍스처로 렌더 증명. 뒤집혀 나오면 로더에서 v를 뒤집고 doc에 기록(추측 금지, 픽셀로 확정).
3. 애니메이션 행렬 분해: 부모 비균일 스케일+자식 회전은 전단(shear)을 만들 수 있다 — 월드 균일 스케일만 허용하고 나머지는 명시적 에러.
4. 텍스처 예산·중복: 공유 이미지 1회 업로드·1회 계상, mip 체인 계상, 실패 시 상태 미변경.
5. 정적 파일에도 `GLTF` 요약 로그 1줄이 늘어난다(기존 smoke_gltf는 `gltf path=` 장면 로그만 보므로 통과; 실측 확인).
6. Psychoscript JS 제약: `model.pose`는 평범한 JS 함수와 호스트 op 호출로만 구현. 클로저·객체 반환을 첫 렌더에서 실측 확인.
7. fixture 생성 결정론: python 물리 연산 없이 고정 바이트(리틀엔디언 f32)로 GLB를 조립 — 재실행 md5 동일.

## 5. 순서와 위임

1. 메인: 이 문서 작성 + `webgpu-daemon-design.md` §5 포인터.
2. S6-A worker(구현) → `cargo test --release`, `smoke_gltf.sh`, `regress.sh` 통과 + 텍스처 프레임 실측.
3. S6-B worker(구현) → 위 게이트 + 애니메이션 프레임 실측. **writer는 항상 1개, 순차.**
4. S6-C worker: fixture script·장면·`smoke_gltfext.sh` 작성, 전체 게이트 실행. 필요 시 S6-A/B 수정도 같은 worker가 순차 수행.
5. reviewer 1패스(delta만, 최대 7건) → 국소 수정 1회 → 재검수 1패스. 기록 `docs/review/stage6.md`.
6. 메인 최종 게이트 + README·AGENTS·stage3/README·SKILL·NOW·notes 갱신. **커밋·푸시는 사용자 지시 전까지 하지 않는다.**
