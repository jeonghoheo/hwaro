# jeongho_clay.glb — 정호 클레이 흉상 (1차 POC, v5f 라운드 7)

- **용도**: 티저용 정호 클레이/비닐 인형 흉상 **1차 POC v5f(7차 비공개 레퍼런스 특징 대조 6차 패스)** — 좁고 세로로 긴 소프트 타원 얼굴(HEAD_RX 0.245·HEAD_RZ 0.311·하관 RZ 0.882로 턱 길이 축소, 볼 gain +3.6%로 부푼 볼 완화, 둥근 턱) + 뚜렷하게 분리된 둥근 끝 코일 클럼프 7~9개(폭 0.030~0.034·두께 0.020~0.023, 둥근 끝 taper 0.66/0.60)가 관찰자 왼쪽 오프센터 파트에서 좌측 짧은 뱅 2개 + 우측 긴 뱅으로 갈라지고 4개의 뚜렷한 둥근 아래로 향한 클럼프 팁을 엇갈리게 배치(우측 A az −69 pol 72·B az −47 pol 73·C az −27 pol 72·바깥 둥근 끝 D az −15 pol 75, 좌측 −124 pol 71·−139 pol 69)하고 필러(filler 끝 pol 63)를 짧게 줄여 2~3곳의 작은 V 홈에 이마 피부가 좁게 보이게 이마를 덮음 + 파트 노치 + 2층 겹침 정수리 클럼프(비대칭, 전체 높이 ~1.294) + 코일 시작 캡 매립·taper(정수리 시작 0.24/0.22, 뱅 시작 0.40/0.34, low-off strand_07/17로 왼쪽 정수리 실루엣 단차/혹 정리) + 짧은 옆·뒤(귀 노출, 오른쪽 관자 갈고리 제거), 흑갈색 #38302D + 하이라이트 #6A5A53, 가는 와이어 안경(림 tube 0.0032·아치 브리지·귀 상단으로 올라가 거는 얇은 템플·작은 힌지), 또렷하고 온화한 미소 눈(흰자 x 0.033·세로 0.0155 < 홍채 반지름 0.0175로 좌우·위아래 흰자 최소·홍채 지름 0.035 중앙 −0.0006로 살짝 내려 아랫 흰자 틈 최소·윗눈꺼풀 후드는 홍채 상단 약 13%만 덮음·아랫눈꺼풀은 더 얇은 0.0024 슬리버를 흰자 아래/뒤에 숨겨 눈가방·밝은 띠 제거·중앙이 완만히 볼록한 미소 아크 위 속눈썹선 r 0.0015 바깥 상승 ≤1°·또렷한 0.0040 하이라이트·3.0° 틸트), 두껍고 편안한 자연스러운 곧은~완만 아치 눈썹(#3B2D26, r 0.0121→0.0090, 아치 0.0050, x 0.060~0.150, 바깥끝 둥글고 두껍게), 콧대·콧방울·비익 홈·콧구멍 아래 오목·인중이 읽히는 덜 부푼 사람 코(콧대 연결 약간 또렷, 오목 −0.0062, 비익 홈 −0.0033), 자연스러운 더스티 로즈(#E9B6A7, roughness 0.90, swept_lock 법선 반전으로 빛을 받게 보정)의 도톰한 클레이 입술(반폭 0.081·입꼬리 상승 0.0120·윗입술 0.0078×0.0096·아랫입술 0.0104×0.0116·또렷한 입 선 r 0.0015), 밝고 화사한 살구빛 피부(#F7E0CF), 앞으로 당긴 7층 해부 귀(0.94배·±0.264·y -0.046·10.5°, 3/4에서 양쪽 다 보임, 귀걸이 없음). 유지: 볼 연지·코끝 점·별도 코 파트 없음, 열린 앞깃 셔링 양털 칼라(C 밴드+라펠 2+어깨 플리스 2+tuft 48), 크림 터틀넥 2겹·네이비 목도리·올리브 파카·분리 set-in 소매·플래킷·단추 3·지퍼 풀, 씬 카메라·조명·postFX·로그. 정호 최종 캐릭터 자산이 아니다(구성·스타일 확인용 임시 자산, 사용자 시각 승인 대기).
- **출처**: 전부 `stage3/tools/blender/build_clay_p2_jeongho.py`의 analytic geometry(비대칭 변형 파라메트릭 head + nose_sculpt 필드 / ear frame 기반 레이어 / hair_coil swept lock / open shear ribbon / ellipsoid tuft / lathe / torus / swept tube / lofted sleeve)와 스크립트 내 결정론적 노멀맵 합성으로 계산. 외부 모델·스캔·이미지·텍스처 데이터 0, 외부 파일 의존 0. 비공개 사진·블롭은 저장소·에셋에 포함·복사하지 않음(특징 관찰만, 빌드 입력 0).
- **구성(170파트)**: 손으로 빚은 듯한 좁고 세로로 긴 소프트 타원 얼굴(head 단일 메시 92×56; HEAD_RX 0.245·RY 0.258·RZ 0.311, 하관 RZ 0.882(턱 z≈0.651, 턱 길이 축소), 아래 7.5% taper, 볼 +3.6%(중심 h -0.23·창 0.31), 상부 6% 축소, 아래 1.8% 얕아짐, 앞턱 0.012 부드러운 전진, h>0.35 정수리 5.5% 낮춤, LIP_Z 0.806) 표면에 **일체형 사람 코 sculpt 필드** — NOSE_BRIDGE_TOP 0.985, 눈썹 사이에서 또렷해진 콧대(폭 0.0155→0.030, 돌출 0.0080→0.0220), 덜 부푼 둥근 코끝 가우시안(폭 0.0235·z 폭 0.0205·돌출 0.0245), 살짝 낮고 넓은 콧방울(±0.0285, 폭 0.0140, 돌출 0.011), 콧방울 경계 홈(−0.0018), 비익 홈(−0.0033, x ±0.042·z NOSE_Z−0.012), 콧구멍 아래 오목(−0.0062·±0.012, 중심 −0.0030), 콜루멜라/인중 홈(−0.0020); 코 돌출 실측 ≈0.030. 별도 nose·nose_bridge·nose_wing·nose_tip_blush 파트 없음. 3.0° 바깥쪽 상승 틸트의 부드러운 아몬드 흰자(0.033×0.0095×0.0155, x를 줄여 0.035 홍채 옆 좌우 흰자 최소·세로 반지름 0.0155 < 홍채 반지름 0.0175라 위아래 흰자 거의 없음)와 짙은 에스프레소 림(지름 0.035, local z −0.0006로 살짝 내려 홍채 하단이 흰자 아래 경계에 맞닿아 아랫 흰자 틈 최소)·짙은 따뜻한 갈색 홍채(#6E4B35, 0.0150×0.0150)·동공(0.0068)·또렷한 흰 하이라이트(0.0040, 홍채 좌상단)·홍채 상단 약 13%만 덮는 납작한 flush 피부 윗눈꺼풀 후드(0.044×0.0080×0.0105, local z 0.0235 → 아래 경계 ≈0.0130)·흰자 아래·뒤에 숨긴 더 얇고 은은한 아랫눈꺼풀 슬리버(0.036×0.0090×0.0024, local z −0.0198; 밝은 띠·눈가방 없음)·중앙이 살짝 볼록한 완만한 미소 아크의 얇은 위 속눈썹선(r 0.0015, 바깥꼬리 상승 ≤1°), 두껍고 편안한 자연스러운 곧은~완만 아치 눈썹(bx 0.060+0.090u, 반지름 0.0121→0.0090, z 0.926+LIFT+0.0050sin(πu^0.85)^1.2+0.0030u, 색 #3B2D26, 바깥끝 x 0.150, 피부에 0.004 매립, 림 튜브와 3D 클리어런스 확인), 입꼬리 상승(0.0120u²·반폭 0.081)의 부드러운 미소와 자연스러운 더스티 로즈(#E9B6A7, roughness 0.90, swept_lock 법선을 바깥 방향으로 반전하고 돌출을 약간 줄여 빛을 받게 함)의 도톰한 윗입술(반폭 0.077, 0.0078×0.0096, 은은한 컵윗보우)·자연스러운 아랫입술(반폭 0.074, 0.0104×0.0116, 아랫입술이 더 도톰)·또렷한 입 선(반폭 0.081, r 0.0015, 앞으로 살짝 돌출해 경계를 선명하게). 볼 연지·코끝 블러시·얼굴 원형 색 패치 0.
- **안경(가는 와이어, 기존 clay_pupil 재질만·새 슬롯 없음)**: 둥근 림 2개(매끄러운 56×10 분할 토러스 major 0.0655·tube 0.0032 → 외경 지름 0.1374, 중심 x ±0.102·z EYE_Z+0.008, 얼굴 앞면에서 0.018 전방, 각 12° 안면 wrap) + 콧등 위로 살짝 올라간 얇은 **아치 브리지**(r 0.0030, 중심 z GLASSES_Z+0.014 = EYE_Z+0.022, 중심이 앞으로 0.006, 양 림 안쪽 모서리 연결) + **템플 암 2개**(r 0.0030, 바깥 림에서 머리 옆면을 0.014 클리어런스로 따라 완만히 위로 휘어 올라가(tx 0.176..0.236, z 0.9435→0.9520) 위쪽 귀 상단(z≈0.96)을 넘어 귀 뒤로 살짝 훅킹; 머리·귀 표면과 관통 없음) + 작고 절제된 **힌지 비드** 2개(0.0040). 눈썹·눈·머리·귀와 교차/관통 없음(빌드 시 림 링↔눈썹 중심선·앞머리 끝 z 클리어런스·템플↔머리/귀 표면 클리어런스 검사).
- **귀(해부 레이어, 양쪽 노출·귀걸이 없음)**: 각 귀 중심 (±0.264, -0.046, 0.902), 10.5° 뒤·밖 회전, 전체 0.94배 축소·밀착, v5b에서 앞(y -0.046)으로 당겨 3/4에서 먼쪽(왼쪽) 귀도 얇게 보이고 오른쪽 귀는 짧은 옆머리로 덜 가림(v5c 유지). ① 귀 바닥 판(얇은 타원체 0.0226×0.0442×0.0545, 머리 옆면에 안쪽 매립) ② **헬릭스 림**(위·뒤 가장자리를 따라 C자로 말리는 swept tube r 0.0088→0.0060, 앞 위 말림에서 귓불 쪽 아래 뒤까지) ③ **대이각**(헬릭스 안쪽 평행 융기 r 0.0064→0.0043, 아래로 concha로 향함) ④ 이각 crus(r 0.0051→0.0036) ⑤ **이수 concha** 오목 표현(얇은 clay_blush 타원체 0.0034×0.0132×0.0197, 살짝 매립; clay_blush는 이 두 곳에만 사용) ⑥ 이주 tragus 작은 타원체 ⑦ 둥근 귓불 lobe.
- **헤어(점토 코일 레이어, 모자/헬멧 금지)**: 블랙 #38302D + 완화된 하이라이트 #6A5A53. ㉠ 숨은 얇은 두피 베이스(hair_scalp, 헤어 타원체 RX×1.02/RY×1.015/RZ×0.992, 오프셋 0.004~0.008; 앞면 헤어라인 pol 65~68(뱅 V 홈 az 부근은 pol 65~66로 국소 후퇴)·파트 홈 pol 57~58, 옆 75~80로 귀 노출, 뒷목 98~104) ㉡ **볼륨 코일 16개**(swept_lock, width 0.028~0.038, thick 0.019~0.029, radial 10, sample 7, 뱅 클럼프 둥근 끝 taper 0.66/0.60, 시작 0.40/0.34 taper로 매립, 크라운 시작은 0.24/0.22 taper·low-off로 매립): 관찰자 왼쪽 오프센터 파트(az≈-101)에서 갈라지는 우측 긴 뱅 6개(vol_00..05)가 4개의 뚜렷한 둥근 아래로 향한 팁을 엇갈리게 배치 — A(az −69, pol 72)·B(az −47, pol 73)·C(az −27, pol 72)·바깥 둥근 끝 D(az −15, pol 75) — 하고, 짧은 필러(vol_01 az −57 pol 63, vol_05 az −55 pol 63, 0.026×0.018)가 V 홈 아래로 이마 피부가 좁게 보이게 한다 + 좌측 짧은 뱅 2개(vol_13 팁 az −124 pol 71, vol_14 팁 az −139 pol 69, 사이 좁은 V 홈) + 왼쪽 관자 스웁 1개(vol_15) + 2층 겹침 크라운 클럼프 4개(vol_06..09, 비대칭 피크 off 0.042·정수리 전체 높이 ≈1.294, 시작점 low-off로 매립) + 옆·뒤 3개(vol_10,11,12, 모두 귀 위 pol 82~84에서 taper되어 귀 노출) ㉢ **표면 코일 가닥 20개**(width 0.015~0.023, thick 0.011~0.016, radial 8, 끝 taper, 볼륨 코일 위 +0.012, 7개가 clay_hair_highlight; 하이라이트 가닥은 폭 0.015~0.022로 좁혀 큰 판 대신 가닥 흐름으로 분산, strand_07/17은 low-offset 시작 taper로 왼쪽 정수리 단차/혹 제거) ㉣ **프린지·템플** — 둥근 끝 앞머리 클럼프 9개(fringe_00..08, width 0.020~0.032, thick 0.015~0.022, non-highlight end taper 0.64/0.58, 파트 좌우로 겹치는 층; fringe_00/01이 팁 C/B를 보강하고 fringe_03은 pol 63에서 끝나 파트 옆 노치를 만들며 fringe_07은 D를 따라 둥근 끝을 보강한다; fringe_02·08 하이라이트 0.020~0.022) + 왼 템플 코일 1개(temple_l: 파트에서 왼 옆·귀 상단까지 taper). 하이라이트 비율 9/30 = 30.0%. 오른쪽 관자로 길게 늘어진 갈고리/덩어리 옆머리 없음(귀 위 짧게 정리). 코일 끝 taper와 겹침으로 층·흐름·앞머리 실루엣.
- **복장**: 딥 올리브 파카(#5F6F5A) — 슬림 몸통 lathe(가슴 최대 Rx 0.246, 밑단 0.236) + 몸통과 분리되어 바깥으로 선 set-in 소매 2개(중심 x 최대 0.318, 반지름 최대 0.084, 몸통 겹침 0.008~0.012로 틈 없음, 바닥 평면 절단) + 앞 플래킷 스트립 + 단추 3개(clay_button #C19A5F) + 지퍼 풀. **열린 앞깃 셔링 양털 칼라**(clay_fur_brown 웜 탠-브라운 #9B7856) — 목 뒤·어깨를 감싸는 두툼한 C자 밴드(열린 링 swept ribbon, 반지름 0.186×0.146, 높이 0.090·두께 0.054, 앞 중심 넓게 벌어짐) + 앞가슴 양쪽으로 열리는 넓고 평평한 납작 라펠 2개(왼/오른쪽 x≈±0.118→±0.094, y는 parka 앞면−0.022, 폭 0.100·두께 0.046, 아래 끝 z=0.436) + 어깨 플리스 볼륨 2개 + 결정론적 스태거 배치 **양털 tuft 48개**(밴드 8×3열 + 라펠 12×2; r 0.015~0.021, 표면에 40~55% 매립된 작은 ellipsoid 융기, scale 편차 축소 + 납작한 fleece 로브: 밴드 0.64~0.70/1.10~1.18/0.96~1.01·라펠 1.08~1.16/0.64~0.70/0.96~1.01, 밴드 3열·라펠 3열 스태거). 도넛 토러스 칼라·큰 소시지 퍼프 10개·낡은 퍼프 없음. 밝은 크림 니트 터틀넥(#F1E6CE) 2겹 롤(outer major 0.116 minor 0.038 z 0.648, inner major 0.100 minor 0.027 z 0.676, scale 1.0/0.95/0.96). 단정해진 네이비 목도리(#394870) — 얇은 루프 2겹(upper major 0.146 minor 0.026 z 0.603, lower major 0.162 minor 0.030 z 0.576) + 라펠 사이로 떨어지는 슬림 꼬리(width_r 0.036) + 가슴 아래 프린지 4가닥. 레이어 순서(안→밖): 목 피부 → 크림 터틀넥 → 남색 목도리 → 브라운 셔링 칼라 → 올리브 파카.
- **재질**: P2 **24 prim 슬롯**(부위×기본재질 1:1, build_meta `prims[]`와 GLB primitive 순서 일치; pbr_prims=19) — 기본 팔레트 14색(clay_skin #F7E0CF, clay_blush #EDBFA8, clay_brow_mouth #3B2D26, clay_lips #E9B6A7, clay_hair_black #38302D, clay_hair_highlight #6A5A53, clay_parka_olive #5F6F5A, clay_fur_brown #9B7856, clay_knit_cream #F1E6CE, clay_scarf_navy #394870, clay_button #C19A5F, clay_sclera #F8F0E4, clay_iris_brown #6E4B35, clay_pupil #1D1715)를 부위별 슬롯(clay_skin_head/ear_l/ear_r/neck/lid, clay_blush_concha_l/r, clay_glasses, clay_hair_*(front/side/back/fine), collar_knit, collar_scarf, outfit_rest, outfit_button 등)으로 복제·공유한다(임베드 텍스처 2장 공유). hex 팔레트를 sRGB→linear 변환한 baseColorFactor, roughness 0.84~0.94, metallic 0, Specular IOR Level 0.5.
- **임베드 노멀맵 2장(1024×1024 PNG, normalTexture 전용)**: `clay_normal`(부드러운 클레이 그레인 + 얕은 손자국/툴 프레스 + 지문 소용돌이 패치 5개, 평균 B 250.21, 최대 기울기 24.00°)과 `fiber_normal`(짧고 구불구불한 펠트/울 섬유 융기 760개 + 부드러운 울 노이즈, 평균 B 243.43, 최대 기울기 38.00°). 공유 이미지 2장 → 텍스처 2개, 엔진 텍스처 메모리 8 MiB(디코드 RGBA 4 MiB×2; mip 포함 약 10.7 MiB, 실측 texture_bytes는 스모크 로그 참조).
  - 매핑(pbr_prims=19: clay_normal 9, fiber_normal 10): clay_normal → clay_skin_head/ear_l/ear_r/neck/lid, clay_blush_concha_l/r, clay_brow_mouth, clay_button. fiber_normal → clay_hair_*(front/side/back/fine) 슬롯 6, clay_fur_brown, clay_knit_cream, clay_scarf_navy, clay_parka_olive. 노멀맵 없음(매끈 슬롯 5) → clay_lips, clay_sclera, clay_iris_brown, clay_pupil, clay_glasses.

## 빌드

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py
```

출력 폴더를 바꾸려면 인자를 준다(기본 P2 r2 폴더를 덮어쓰지 않음):

```sh
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py -- run/clay_p2_jeongho_build2
```

생성 파일: `jeongho_clay.glb`, `build_meta.json`, `README.md`. 노멀맵 PNG는 시스템 임시 디렉터리에 생성해 Blender 이미지로 로드한 뒤 export 후 삭제한다(작업 트리에 남기지 않음).

## 검증

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py && /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py -- run/clay_p2_jeongho_rebuild && md5 -q assets/teaser/clay_p2/r2/jeongho/jeongho_clay.glb run/clay_p2_jeongho_rebuild/jeongho_clay.glb
```

스크립트는 GLB를 export한 뒤 내부 계약 26개(extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer uri 없음, 임베드 PNG 2장 1024×1024·디코드 4 MiB×2, textures 2개·normalTexture 전용·재질별 기대 이미지 매핑·pbr_prims=19, skins/animations/cameras 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0·indices, 단일 메시 `clay_jeongho`, material 24 P2 슬롯과 팔레트/PBR, 노멀맵 통계 가이드, scalar triangles·triangle_budget_90k, bbox·높이 1.10~1.36, v5f 필수 구성 파트 그룹(안경 와이어 포함)·코일/tuft 수 범위(volume 14~16·strand 24~34·fringe 7~10·tuft 42~50)·head 일체형 nose sculpt, 연지/코끝 블러시/별도 코/토러스 칼라/큰 퍼프/구 캡·ridge·머리띠·귀걸이 부재(안경 허용), 가는 와이어 안경 검사(림 2·아치 브리지·템플 2·작은 힌지·기존 재질·치수 major 0.0645~0.0670/외경 0.130~0.142/minor 0.0030~0.0034/wire 0.0028~0.0032·눈썹/앞머리/머리·귀 클리어런스), clay_blush는 concha 전용, 눈 레이어·하이라이트 비율 재질, 외부 파일 의존 0)을 자체 검사해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다. 검사 실패 시 빌드는 실패로 종료되며 출력 GLB는 계약 미검증 파일이므로 사용하면 안 된다.

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `fd31232696d1467001917f0dd732d491` |
| GLB bytes | 7768252 |
| vertices (POSITION accessor 합) | 60574 |
| triangles | 81940 |
| primitives / pbr_prims / material slots | 24 / 19 / 24 |
| images / textures (임베드 PNG 1024×1024) | 2 / 2 |
| 이미지 디코드 바이트 (RGBA, 각/합계) | 4194304 / 8388608 |
| 노멀맵 통계 | clay_normal meanB 250.21 maxTilt 24.00° · fiber_normal meanB 243.43 maxTilt 38.00° |
| Blender bbox min / max | (-0.4020, -0.2843, 0.0000) / (0.4020, 0.2944, 1.2937) |
| glTF bbox min / max (Y-up) | (-0.4020, 0.0000, -0.2944) / (0.4020, 1.2937, 0.2843) |
| 흉상 전체 높이 (glTF Y) | 1.2937 |
| 계약 검사 | 26 / 26 통과 (checks=26_all_pass) |
| 빌더 | Blender 5.3.0 |

## 축·스케일

- Blender: Z-up, 정면 -Y. glTF export: Y-up, 정면 +Z (카메라는 +Z에서 정면을 본다).
- 1 unit = 1 m 관례, 흉상 전체 높이 약 1.294 unit(허용 1.10~1.36, 목표 1.30~1.35). 원점은 바닥 중심 근처(파카 몸통·소매 절단면 z=0).

## 계약 검사 (script 자체 수행 26개, 전부 통과 시에만 출력)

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
- `single_mesh_named_clay_jeongho`: true
- `material_slots_expected`: true
- `prims_contract_ok`: true
- `palette_pbr_ok`: true
- `normal_texture_mapping_ok`: true
- `normal_map_stats_guide`: true
- `scalar_triangles`: true
- `triangle_budget_90k`: true
- `height_1_10_1_36`: true
- `bbox_matches_mesh`: true
- `composition_parts_present`: true
- `v5_absences_glasses_nose_sculpt_ok`: true
- `eye_layer_materials_ok`: true
- `external_file_dependencies_zero`: true

## 한계

- 단일 정적 메시 `clay_jeongho`, 스킨·애니메이션·모프타깃 없음.
- 노멀맵 2종은 전역 dominant-axis 평면 UV 투영을 공유하는 1024×1024 맵이라 지문이 부위별로 국소 배치된 것은 아니고, 실루엣을 깨는 실제 섬유 메시/보풀은 없다.
- PBR clay 경로(`hw_clay_pbr`)는 baseColor/normal/occlusion/emissive 텍스처만 사용하고 metallic-roughness/roughness는 무시한다. 노멀맵은 normalTexture 슬롯으로만 들어간다.
- TEXCOORD_0는 면 법선 지배축 기반 결정론적 평면 투영이다(부위별 아틀라스 아님). 노멀맵 이음새가 실루엣 근처에서 보일 수 있다.
- Bevel/Subdivision 모디파이어는 쓰지 않았다. analytic 프리미티브를 필요한 segment 수로 직접 생성해 정점 예산과 결정론을 확보했다.
- 클레이/비닐 인형 POC 스타일이며 사실적 해부·섬세한 머리카락·의상 디테일은 의도적으로 없다.
