# rena_clay.glb — 레나 클레이 흉상 (v9 리빌드)

- **용도**: 티저용 레나 클레이/비닐 인형 흉상 **v9 리빌드** — 묻힌 구슬 동심 구 눈(흰자 r 0.048 구, 림·홍채·동공이 각각 앞면 0.0015씩 앞, 부분 구면 눈꺼풀 패치 +Z 0~1.32rad / -Z 0~0.49rad), 눌러 붙인 납작 띠 눈썹(스팟 17개 겹침), 미간부터 코끝 아래까지 단일 loft 코, 작아진 로즈 다문 미소(치아·입안 없음), 아주 얇은 입술 선, 피부에 가까운 주근깨, 구리 웨이브 머리(정수리 클럼프 17개·가슴 앞 가닥 8개·가는 결 리브 8개·잔머리 없음)를 갖춘 성인 여성 비율의 클레이 인형 흉상. 15재질 슬롯(clay_freckle #E3B49C 노멀맵 없음), 총 **128파트**(머리 83 + 몸·얼굴·귀·코·주근깨 45). 목(반지름 +22%)·코트·카울·소매·단추 지오메트리와 clay/LIGHT/SHOT/카메라/AA/outline 렌더 설정은 그대로다. 헤어밴드·앞머리·연지곤지·코 분홍점·치아 없음. 정호/최종 레나 캐릭터 자산이 아니다(스타일·구성 확인용 임시 자산).
- **출처**: 전부 `stage3/tools/blender/build_clay_rena.py`의 analytic geometry(비대칭 변형 파라메트릭 head + 공유 정면 relief / 얇은 중앙 가르마 홈이 있는 따뜻한 구리갈색 속 두피 캡 / 캡 표면 스냅·가르마 뿌리 3로브 정수리 클럼프 17개 / 슬림 3로브 바깥 웨이브 락 16개 / 2로브 중간 레이어 락 8개 / 좌우 대칭 앞옆 레이어 락 4개 / 가슴 앞 3로브 웨이브 락 8개 / 표면 스트랜드 리브 16개 + 가는 스트랜드 리브 8개 / 해부 구조 귀 / 미간~코끝 아래 단일 loft 코 / 묻힌 구슬 동심 구 눈·부분 구면 눈꺼풀 패치·눌러 붙인 납작 띠 눈썹·다문 입술·아주 얇은 입술 선·고르게 흩어진 주근깨 / lathe / torus / lofted sleeve / ellipsoid)와 스크립트 내 결정론적 노멀맵 합성으로 계산. 결정론적 고정 좌표 목록 사용(난수 모듈 없음; 주근깨 60개 포함). 외부 모델·스캔·이미지·텍스처 데이터 0, 외부 파일 의존 0.
- **구성**: 상수 HEAD_C=(0,0,0.868)·HEAD_RX **0.195**·HEAD_RY **0.270**·HEAD_RZ **0.300**·HEAD_RZ_BOT **0.78**(턱 z≈**0.634**, 아래 **8%** taper·볼 **+0.020**·chin bump 0.016, 얼굴 폭 ~0.39; 부드러운 정면 relief: 눈구멍 recess **+0.0065**·광대 볼록 **−0.0042**·입 옆 볼록 **−0.0016**·눈썹 위 ridge **−0.0020**, 메시와 표면 함수가 동일하게 공유), 파생 z: 눈 **0.878**(HEAD_C.z+0.010)·코 **0.816**(HEAD_C.z−0.052)·입 **0.754**(HEAD_C.z−0.114)·귀 **0.845**(HEAD_C.z−0.023).
  - **눈·눈썹**: 눈 중심 x ±**0.082**, EYE_Z 0.878, 얼굴 법선 정렬 + **0°** 틸트, 눈 원점을 얼굴에 **0.0012**만 매립(전방 = 로컬 −Y, 앞면 수치는 눈 원점 기준). **흰자 sclera_r/l**: clay_sclera **#FFF9EE**, 반경 **0.048** 구, 로컬 중심 (0,**+0.026**,0) → 앞면 y = +0.026−0.048 = **−0.0220**(약 0.022 돌출, 얼굴에 묻힌 구슬). **림 iris_rim_r/l**: clay_iris_rim **#5C5742**, 반경 **0.021×0.018×0.021**, 앞면이 흰자 앞면보다 0.0015 앞(−0.0235) → 중심 y = −0.0235+0.018 = **−0.0055**. **홍채 iris_r/l**: clay_iris_hazel **#8F8A68**, 반경 **0.0175×0.016×0.0175**, 앞면이 림보다 0.0015 앞(−0.0250) → 중심 y = −0.0250+0.016 = **−0.0090**. **동공 pupil_r/l**: clay_pupil **#1D1712**, 반경 **0.0145×0.011×0.0145**, 앞면이 홍채보다 0.0015 앞(−0.0265) → 중심 y = −0.0265+0.011 = **−0.0155**. **하이라이트 eye_hi_r/l**: clay_pearl **0.0034×0.0012×0.0038**, 홍채 구 앞면 기준 (−0.0052,+0.0052) 지점 y = **−0.02302**(홍채 곡면 y −0.02352 + 0.0005) 1개. **위 눈꺼풀 upper_lid_r/l**: clay_skin 부분 구면 패치, 흰자 중심 (0,+0.026,0) 기준 반경 **0.0505**, +Z 극축 캡 극각 **0~1.32rad**(20×8, 앞면 가장자리 z≈**+0.0125**). **아래 눈꺼풀 lower_lid_r/l**: 같은 중심·반경 0.0505, −Z 극축 캡 극각 **0~0.49rad**(20×8, 앞면 가장자리 z≈**−0.0446**). 타원체 눈꺼풀 알갱이·속눈썹 튜브 없음. **눈썹 brow_r/l**: 눌러 붙인 납작 띠 — 기존 merged_ellipsoid_mesh로 아치 경로(17점, x ±(0.034+**0.104u**), z EYE_Z+**0.052**+**0.0130**·sin(πu)^1.1+0.0025u) 위에 납작 타원 스팟 17개를 촘촘히 겹쳐 붙여 연속된 띠로 만듦(접선 반경 **0.0130→0.0105**, 얼굴 법선 두께 반경 **0.0020**, 폭 반경 **0.0078→0.0048**, 중심을 표면에서 법선 안쪽으로 **0.0012** 매몰, head 표면 법선·접선으로 회전, 10×6, clay_brow_mouth **#8A5138**).
  - **코(1파트, 단일 로프트)**: nose_bridge 하나만 사용(코끝 타원체·콧방울 튜브·밑면 타원체 제거). 키프레임 z **NOSE_Z−0.018=0.798** → EYE_Z+0.020=**0.898**을 t로 매핑, 반폭 w **0.027(아래)→0.034(코끝 NOSE_Z)→0.020(브리지)→0.008(미간)**, 전방 돌출 p **0.010(아래)→0.030(코끝)→0.003(미간)**(z 키 0.798/0.816/0.848/0.898에서 smoothstep 보간), 반두께 d = **0.0050+0.45·(w−0.008)** 비례. t 0~0.14 구간에서 돌출을 0.18배까지 줄여 아래 끝을 둥글게 닫고, 꼭대기는 미간 안쪽 **0.006** 매몰해 이마에 선이 솟지 않게 함. 링 중심 y = face_y+d−p+blend, **18 z링**·타원 16분할·양 끝 캡. 분홍점 없음.
  - **입·미소(다문)**: 치아·입안 파트 없음. 입 폭 **±0.0440**(LIP_HALF), 아랫입술 **±0.0420**(LIP_LOWER_HALF), 입술 선 **±0.0380**(MOUTH_HALF), 입꼬리 상승 **+0.0100**, 모두 **clay_lips #D99A84**. ① lip_upper 대칭 납작 lock: width_r **0.00595**, thick_r **0.00799**(두께 상수 4종 이전 대비 15% 감소), 큐피드 보우 **0.0014**, 아랫입술과 만나는 입술 선 기점 +0.0004, 모서리 taper 0.28/0.42 ② lip_lower 대칭 납작 lock: width_r **0.00884**, thick_r **0.01012**(풍성, 15% 감소), 입술 선 −0.0004, 같은 모서리 taper ③ **mouth_line**(clay_brow_mouth **#8A5138**, 아주 얇은 부드러운 곡선) swept_tube 반지름 **0.0004**, 11점, 반폭 ±0.0380, 입꼬리로 올라가는 곡선.
  - **주근깨(단일 병합 파트 freckles)**: clay_freckle **#E3B49C**, 고정 좌표 **60개** 납작 타원(반폭 **0.0010~0.0024**, 반높이 **0.0009~0.0018**, 반두께 **0.00046~0.00058**, 표면 +0.00012 법선, segments 7 rings 3, 얼굴 표면 flush). 고정 목록을 결정론적으로 x×0.85·눈 기준 상대 z×1.10 재매핑해 눈 아래 두 덩어리·클러스터 없이 코허리/콧대 주변 14·양 볼 광대 24·이마 10·관자 6·턱 6에 고르게 흩어짐.
  - **귀·귀걸이**: 해부 구조 7파트/쪽 유지, 좁아진 머리(HEAD_RX 0.195)에 맞춰 안쪽으로 **−0.034** 이동(base ±**0.195**, helix ±**0.200..0.207**, antihelix ±**0.2010..0.2025**, concha ±**0.1980** clay_blush #EBC3BB, tragus ±**0.203**, lobe ±**0.198**; EAR_Z **0.845**, helix z 0.809..0.883). 진주 귀걸이 pearl_r/l는 작은 스터드 r **0.0048**, center ±**0.1985**/−0.012/**0.800**.
  - **목**: NECK_PROFILE 반지름 **0.1123/0.1062/0.1037/0.1086**(기본 대비 +22%), z 범위 0.545~0.708 그대로.
  - **머리(83파트, 중앙 가르마·차분한 구리 웨이브)**: ① 속 두피 캡 hair_cap 1개(clay_hair_deep **#9E5C3B**, 변형 두피 **1.050배**, 120 az×36 링, 중앙 x=0 얇은 가르마 홈 깊이 **−0.0030**·폭 **0.010**이 이마 헤어라인 경계에서 0으로 페이드되어 정수리까지 이어짐, 매끈한 헤어라인 앞 **55.5°**/관자 **83°**/옆 **89°**/뒤 **131°**, 경계 −0.004) ② **정수리 클럼프 17개**(구리 **#D98A5F**, 3로브 groove 0.18, radial **14**, n=**22**, width_r **0.058~0.076**, thick_r **0.015~0.018**, 뿌리 lift **0.0012**·peak **0.0030~0.0048**·끝 lift **0.0012**, 뿌리 폭 계수 **0.42~0.46**, 뿌리 tuck-embed **0.008**(헤어라인 뿌리만; 정수리 극점 뿌리는 +0.0012 lift 유지), t=0.60~0.90 taper(끝 width **0.46**/thick **0.42**), t=0.90부터 팁 **0.008** 매몰, 중앙 가르마 클리어런스 **0.0020**이 정수리 극점 근처(radial z **0.82~0.94**)에서 **−0.050** 겹침으로 전환되어 폭이 조여지지 않고 극점 겹침으로 단일 완만 돔 실루엣·꼭대기 홈/노치 없음, 이마 헤어라인 앞뿌리(y≤−0.10)는 가르마를 겹쳐 덮음): **hair_crown_r01..r06 / l01..l06 / b01..b04 + 단일 중앙 브리지 c01**. r01/l01(가르마 앞 헤어라인 안쪽→관자 위), r02/l02(가르마 앞 정수리→앞측면), r03/l03(정수리 위→옆면), r04/l04(정수리 극점→옆뒤), r05/l05(브리징: 위 옆뒤 틈 덮음), **c01(단일 정면 중앙 브리지: az −90 정면 중심선을 정수리 앞 극점(pol 4)부터 헤어라인 위(pol 52)까지 폭 0.076으로 내려오며 끝을 뾰족하게 taper해 정면 꼭대기 중앙 골과 이마 위 V 홈을 매끄러운 구리 클럼프 하나로 덮음)**, **r06/l06(브리징: 앞옆 r02/r03/r04와 long 락 사이 쐐기 틈(az 약 −20, pol 59~68)을 덮음)**, b01/b02(뒤 정수리→뒤옆), b03/b04(뒤 정수리→뒤통수 안쪽). 뿌리 매몰·겹침·넓은 후반부 taper로 정수리 실루엣이 단일 완만 곡선이고 겹침 아티팩트·어두운 쐐기 틈·뾰족한 V 없음. ③ 바깥 긴 락 **16개**(구리, 3로브 groove **0.24~0.30**×0.65(전역 완화), radial **12**, n=28): hair_long_00..15, phi 14/24/34/44/54/64/74/86°와 거울 94..166°, z_top 1.05~1.10, z_end **0.44~0.53**, width_r **0.036~0.044**, thick_r **0.024~0.028**, ±0.006 레이어, 접선 amp 0.028~0.036 + radial S-웨이브 0.012~0.018, swirl ±8~14° ④ 중간 레이어 락 **8개**(구리, 2로브 groove 0.21, radial **10**, n=**20**) ⑤ 안쪽 속락 **5개**(clay_hair_deep **#9E5C3B**, radius −0.03, width_r 0.050, thick_r 0.029, radial **10**) ⑥ 앞옆 레이어 락 **4개**(구리, x 0.148~0.243, 상단 관자 경로 y −0.020..−0.030, width_r 0.044/0.048, thick_r 0.026/0.028, 수평 웨이브 ±0.013/±0.011, 귀 뒤 y≥+0.030에서 감싸며 귓불·스터드 노출, 끝 z 0.440을 어깨 뒤(+Y)로 묻음) ⑦ **가슴 앞 가닥 8개 hair_front_00..07**(구리, 좌우 4개씩 4층, 모두 3로브·뿌리 캡 안쪽 매몰·S-wave 0.022~0.028 + y 0.012~0.016·끝 납작·뾰족 taper **0.7배 end_w 0.189~0.217 / end_t 0.161~0.189**, 끝 z 0.540(카울 토러스 안) 및 y −0.040~−0.060(목 쪽, 코트 앞면 뒤), 얼굴 중앙·눈·볼·입은 가리지 않음): **00/04** 안쪽 프레임 가닥(관자 헤어라인→볼 옆 x≈0.185→목·카울 옆 z_end **0.540**, width_r **0.026**, thick_r **0.018**, groove 0.28, n=26, radial 10); **01/05** 목 옆 채우는 가닥(x 0.16~0.19, z_end **0.540**, width_r **0.028**, thick_r **0.019**, groove 0.27, n=24, radial 10); **02/06** 카울·코트 앞 가슴 가닥(z_end **0.540**, width_r **0.032**, thick_r **0.021**, groove 0.26, n=28, radial 11); **03/07** 어깨 바깥 물결 가닥(귀 뒤 감싸며 z_end **0.540**, width_r **0.036**, thick_r **0.023**, groove 0.30, n=26, radial 12). ⑧ 표면 스트랜드 리브 **16개**(구리, radial 6, n=**16**, radius **0.0045~0.0052**, ~72% 노출: crown 12 + long ridge 4) + **가는 스트랜드 리브 8개 hair_rib_fine_00..07**(구리, radius **0.0030~0.0038**, radial **5**, n=**16**, 양 끝 taper, 표면 위 ~70% 노출, 앞가닥 4 + 바깥 락 능선 4) ⑨ 잔머리 파트 없음(v9 리빌드에서 튀어나온 flyaway 4개 제거, 락 홈 진폭은 ellipse_lock_mesh에서 전역 0.65배로 완화해 촉수 인상 감소). 옛 헤어·귀·치아/입안 부품 이름 잔재도 없음.
- **재질**: Principled BSDF **15슬롯**(clay_skin, clay_blush, clay_brow_mouth, clay_lips, clay_hair_copper, clay_hair_deep, clay_coat_mint, clay_knit_cream, clay_pearl, clay_button, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil, clay_freckle). hex 팔레트 **15색**(**#F5D9C8**·**#EBC3BB**·**#8A5138**·**#D99A84**·**#D98A5F**·**#9E5C3B**·**#9CBFAD**·**#F1E4CB**·**#FFF7E8**·**#9A7148**·**#FFF9EE**·**#5C5742**·**#8F8A68**·**#1D1712**·**#E3B49C**)를 sRGB→linear 변환한 baseColorFactor, roughness 0.86~0.93(clay_freckle 0.88), metallic 0, Specular IOR Level 0.5.
- **임베드 노멀맵 2장(1024×1024 PNG, normalTexture 전용)**: `clay_normal`(평균 B 250.27, 최대 기울기 24.00°)과 `fiber_normal`(평균 B 243.40, 최대 기울기 38.00°). 공유 이미지 2장 → 텍스처 2개, 엔진 텍스처 메모리 8 MiB(디코드 RGBA 4 MiB×2; mip 포함 약 10.7 MiB, 실측 texture_bytes는 로그 참조).
  - 매핑(노멀맵 있는 재질 **8개**): clay_normal → clay_skin, clay_blush, clay_brow_mouth, clay_button. fiber_normal → clay_hair_copper, clay_hair_deep, clay_coat_mint, clay_knit_cream. 노멀맵 없음(매끈, 7개) → clay_lips, clay_pearl, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil, **clay_freckle**.

## 빌드

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py
```

출력 폴더를 바꾸려면 인자를 준다(기본 자산 폴더를 덮어쓰지 않음):

```sh
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py -- run/clay_rena_build2
```

생성 파일: `rena_clay.glb`, `build_meta.json`, `README.md`. 노멀맵 PNG는 시스템 임시 디렉터리에 생성해 Blender 이미지로 로드한 뒤 export 후 삭제한다(작업 트리에 남기지 않음).

## 검증

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py && blender -b --factory-startup --python tools/blender/build_clay_rena.py -- run/clay_rena_build2 && md5 -q assets/teaser/clay/rena_clay.glb run/clay_rena_build2/rena_clay.glb
```

스크립트는 GLB를 export한 뒤 내부 계약(extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer uri 없음, 임베드 PNG 2장 1024×1024·디코드 4 MiB×2, textures 2개·normalTexture 전용·재질별 기대 이미지 매핑, skins/animations 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0·indices, material 8~15슬롯과 팔레트/PBR, 노멀맵 통계 가이드, bbox·높이 1.10~1.36, 필수 구성 파트(머리 83·crown 17·가슴 앞 hair_front_00..07·눈꺼풀 2종·다문 입 lips/mouth_line·주근깨 freckles·귀 7파트/쪽·코 1파트 nose_bridge·clay_hair_deep 파트)·headband·옛 헤어/귀/치아/입안 부품 부재·눈 레이어 재질, 삼각형 예산 ≤78,000)을 자체 검사 25개로 확인해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다. 검사 실패 시 빌드는 실패로 종료되며 출력 GLB는 계약 미검증 파일이므로 사용하면 안 된다.

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `8dfb7fe17d8071f2afa925f624f6c0a3` |
| GLB bytes | 7530352 |
| vertices (POSITION accessor 합) | 55188 |
| triangles | 73092 |
| primitives / material slots | 15 / 15 |
| images / textures (임베드 PNG 1024×1024) | 2 / 2 |
| 이미지 디코드 바이트 (RGBA, 각/합계) | 4194304 / 8388608 |
| 노멀맵 통계 | clay_normal meanB 250.27 maxTilt 24.00° · fiber_normal meanB 243.40 maxTilt 38.00° |
| Blender bbox min / max | (-0.3710, -0.2939, 0.0000) / (0.3710, 0.3318, 1.2078) |
| glTF bbox min / max (Y-up) | (-0.3710, 0.0000, -0.3318) / (0.3710, 1.2078, 0.2939) |
| 흉상 전체 높이 (glTF Y) | 1.2078 |
| 빌더 | Blender 5.3.0 |

## 축·스케일

- Blender: Z-up, 정면 -Y. glTF export: Y-up, 정면 +Z (카메라는 +Z에서 정면을 본다).
- 1 unit = 1 m 관례, 흉상 전체 높이 약 1.208 unit(허용 1.10~1.36). 원점은 바닥 중심 근처(코트·팔 절단면 z=0).

## 계약 검사 (script 자체 수행 25개, 전부 통과 시에만 출력)

- `extensions_zero`: true
- `no_root_extensions`: true
- `no_section_extensions`: true
- `single_buffer_embedded`: true
- `images_two_embedded_png_1024`: true
- `textures_two`: true
- `no_skins_anims`: true
- `no_cameras`: true
- `no_external_uris`: true
- `triangles_mode`: true
- `attributes_complete`: true
- `indices_present`: true
- `single_mesh_named_clay_rena`: true
- `material_slots_8_15`: true
- `palette_pbr_ok`: true
- `normal_texture_mapping_ok`: true
- `normal_map_stats_guide`: true
- `scalar_triangles`: true
- `triangle_budget_78k`: true
- `height_1_10_1_36`: true
- `bbox_matches_mesh`: true
- `composition_parts_present`: true
- `headband_absent`: true
- `eye_layer_materials_ok`: true
- `external_file_dependencies_zero`: true

## 한계

- 단일 정적 메시 `clay_rena`, 스킨·애니메이션·모프타깃 없음.
- 노멀맵 2종은 전역 dominant-axis 평면 UV 투영을 공유하는 1024×1024 맵이라 지문이 부위별로 국소 배치된 것은 아니고, 실루엣을 깨는 실제 섬유 메시/보풀은 없다.
- PBR clay 경로(`hw_clay_pbr`)는 baseColor/normal/occlusion/emissive 텍스처만 사용하고 metallic-roughness/roughness는 무시한다. 노멀맵은 normalTexture 슬롯으로만 들어간다.
- TEXCOORD_0는 면 법선 지배축 기반 결정론적 평면 투영이다(부위별 아틀라스 아님). 노멀맵 이음새가 실루엣 근처에서 보일 수 있다.
- Bevel/Subdivision 모디파이어는 쓰지 않았다. analytic 프리미티브를 필요한 segment 수로 직접 생성해 정점 예산과 결정론을 확보했다.
- 클레이/비닐 인형 POC 스타일이며 사실적 해부·의상 디테일은 의도적으로 없고, 머리는 개별 두발 시뮬레이션 없이 83개 analytic 파트(속 캡 1 + 정수리 클럼프 17 + 바깥 3로브 락 16 + 중간 2로브 락 8 + 안쪽 속락 5 + 앞옆 레이어 락 4 + 가슴 앞 가닥 8 + 표면 리브 16 + 가는 리브 8)로 근사했다. 주근깨는 60개 납작 타원을 하나의 병합 파트로 만들었다.
- 귀는 helix/antihelix를 swept tube로, concha를 clay_blush ellipsoid로 근사한 해부 구조 7파트/쪽이며 실제 귓구멍·연골 홈을 파내지 않았다. 코는 별도 파트 5개(loft 콧대·코끝·콧방울·밑면)를 겹쳐 하나의 코로 읽히게 했고 콧구멍은 따로 뚫지 않았다. 입은 치아·입안 없이 다문 입술 두 개와 아주 얇은 입술 선으로 표현했다.
