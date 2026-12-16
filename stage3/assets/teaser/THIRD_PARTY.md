# 외부 자산 대장 (stage3/assets/teaser)

- 기준일: 2026-12-15
- 원칙: 이 폴더의 **오리지널 자산**(Blender headless 스크립트로 제작한 클레이 마트료시카·테스트 캐릭터 등)과 **원본 사진**(stage3/run/teaser_refs/, 열람 전용·저장소 미포함)은 외부 라이선스 대상이 아니다. 외부에서 가져온 자산만 아래에 출처·라이선스·원본 해시·수정 내역·결과물 해시를 기록한다.
- 외부 자산은 CC0 등 재배포·수정이 허용된 것만 사용한다. worker는 네트워크를 쓰지 않았고, 라이선스·작성자 1차 확인은 researcher가 2026-12-15에 수행했다(`docs/research/teaser-assets-cc0-2026-12-15.md` §1·§2.1). 1차 확인이 없는 항목은 "미검증"으로 표기한다.

## Lantern_01 (CC0, Poly Haven)

| 항목 | 값 |
|---|---|
| 자산 이름 | Lantern_01 |
| 작성자 | Rajil Jose Macatangay (Poly Haven 정보 API https://api.polyhaven.com/info/Lantern_01 의 `authors`, 2026-12-15 researcher 1차 확인. 로컬 `_source_files_api.json`은 files API 응답이라 `authors` 필드 없음) |
| 출처 페이지 | https://polyhaven.com/a/Lantern_01 |
| 파일 API | https://api.polyhaven.com/files/Lantern_01 |
| 라이선스 | CC0 — https://polyhaven.com/license 원문 확인(2026-12-15 researcher 1차 확인: Poly Haven의 모든 HDRI·텍스처·3D 모델은 CC0, 상업 사용·수정·재배포 허용, 출처 표기 불필요) |
| 원본 배포 형식 | glTF 2.0 1k + bin + 외부 JPEG 텍스처 (KHR_materials_transmission 포함) |

### 원본 파일 (로컬 `stage3/run/teaser_free_src/Lantern_01/`, API 메타 `_source_files_api.json` 기준)

| 파일 | 크기(bytes) | URL | md5 |
|---|---:|---|---|
| Lantern_01_1k.gltf | 4866 | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/Lantern_01/Lantern_01_1k.gltf | 61fbf9f6e215ab4ff1123d6cbfd337a6 |
| Lantern_01.bin | 864852 | https://dl.polyhaven.org/file/ph-assets/Models/gltf/4k/Lantern_01/Lantern_01.bin (API 1k 항목이 4k 경로를 가리킴) | 857a868798e7e5f40d78c2d09e6f8ea0 |
| textures/Lantern_01_brass_diff_1k.jpg | 140998 | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/Lantern_01/Lantern_01_brass_diff_1k.jpg | e8abf88b7ac60649c54c8d0a639f0713 |
| textures/Lantern_01_brass_arm_1k.jpg | 229054 | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/Lantern_01/Lantern_01_brass_arm_1k.jpg | cad411a300663678f546ed8b1c9b97f1 |
| textures/Lantern_01_brass_nor_gl_1k.jpg | 180646 | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/Lantern_01/Lantern_01_brass_nor_gl_1k.jpg | 6d6805ac7932d9927f7ec817db77b5d5 |

로컬 원본 파일 5개의 `md5 -q`는 위 API md5와 일치 확인(2026-12-15 worker 실행).

### 수정 내역 / 결과물

- 빌드 스크립트: `stage3/tools/blender/import_teaser_free_asset.py` (Blender 5.3.0 headless, `-b --factory-startup`, 내장 bpy만 사용)
- 입력: `stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf`
- 수행한 정리:
  1. glTF import 후 카메라·라이트 제거(원본에 없음 확인), 메시 오브젝트 변환 apply.
  2. 재질 노드 트리를 Principled BSDF 기본값에서 재구성 — 원본의 KHR_materials_transmission, normal/metallicRoughness/occlusion 텍스처 연결 제거.
  3. Lantern_01_brass: baseColor diffuse JPEG 1장만 유지, Metallic 0, Roughness 0.86, Specular IOR Level 0.5, Alpha 1(OPAQUE).
  4. Lantern_01_glass: 유리/전송/블렌드 제거 → 불투명 클레이 앰버(baseColorFactor `[1.0, 0.70, 0.36]`, Metallic 0, Roughness 0.82, OPAQUE).
  5. 텍스처 샘플러 minFilter를 Blender 기본 LINEAR_MIPMAP_LINEAR(9987)에서 LINEAR(9729)로 변경(JSON chunk 재작성). 1024×1024 JPEG 밉맵 사용 시 첫 번째 데몬 작업과 두 번째 작업의 frame0이 7픽셀(±1~4/255) 다르게 나와서, 밉맵 없는 선형 샘플링으로 바꾼 뒤 2회 렌더 3/3 프레임 md5 일치를 확인했다.
  6. export: GLB, extensionsUsed/Required 없음, buffers 1개(uri 없음, BIN 임베드), images 1개 bufferView+image/jpeg 임베드, TRIANGLES, POSITION/NORMAL/TEXCOORD_0+indices, 스킨/애니메이션 없음.
- 결과물: `stage3/assets/teaser/free_lantern.glb` — 1,009,052 bytes, md5 `01cad277a5d5d24dc28a7121807d7b5c`, 33,902 tris, 20,693 verts, prims 2, nodes 2, materials 2, images 1. 빌드 2회 md5 동일.

## 오리지널 자산 (참고, 외부 라이선스 아님)

- `stage3/assets/teaser/clay_matrioshka.glb`: `build_teaser_prop.py`로 만든 오리지널 클레이 마트료시카.
- `stage3/assets/teaser/clay_test_character.glb`: `build_teaser_character.py`로 만든 파이프라인 검증용 오리지널 클레이 테스트 캐릭터(정호·레나 완성 모델 아님).
- 최종 캐릭터·음악 등은 오리지널 제작 원칙이며, 원본 커플 사진(`stage3/run/teaser_refs/`)은 저장소·에셋·텍스처에 포함하지 않는다.
