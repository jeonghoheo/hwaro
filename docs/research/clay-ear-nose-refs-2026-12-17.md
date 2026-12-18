# 클레이/스타일화 3D 캐릭터 귀·코 레퍼런스·기법 조사

- 기준일(조사·기록): 2026-12-17
- 질문 1문장(고정): 클레이·로우폴리·카툰 스타일화 3D 캐릭터에서 귀(helix rim, antihelix, concha, tragus, lobe)와 코(콧대 bridge, 코끝 tip, 콧방울 alar wing, 콧구멍·인중)를 구조가 읽히게 단순화해 모델링하는 기법과, 흔한 실패(귀=매끈한 타원체+분홍 속귀, 코=내려온 막대+구슬)를 피하는 방법은?
- 조사 방식: Google AI 모드 1회 질의 → 신선도 게이트 탈락 → 기준일 주입 1회 재질의(신선도 확정 불가). websearch는 HTTP 403으로 실패해 실제 브라우저 DuckDuckGo 검색으로 출처를 보충하고, 각 출처는 원문 페이지 직접 대조.
- 이 파일은 별도 파일(append 전용 규칙 준수). 다른 researcher 파일은 건드리지 않음.

## AI 모드 질의 기록

- 1차 질의(기준일 미주입): 신선도 게이트 탈락 → 스킬 절차대로 1회 재질의.
- 재질의(기준일 주입): 응답 12.6초, 출처 3건(AnimSchool 블로그, Sketchfab Ear topology, YouTube J MundART) 수신. 게이트 규칙상 재질의 결과는 **신선도 확정 불가**.
- AI 모드 답변의 구체 수치(귀 벌어짐 15~20도, 뒤로 10~15도, 외곽 12버텍스, 2~3면, "2026년 8월 12일 Blender 튜토리얼")는 대조된 원문에서 찾지 못해 **미확인**. 아래 "확인된 사실"에는 원문에서 직접 확인한 내용만 적는다.

## 확인된 사실 (원문 대조 완료, 확인일 2026-12-17)

1. **귀 모델링은 블록아웃 → 두께 → 접힘(helix·concha) → 머리 정렬 순서** — AnimSchool Blog "Modeling the Ear" (2025-01-17, https://blog.animschool.edu/2025/01/17/modeling-the-ear/) 원문 확인. 귀 뒤쪽은 두상에 감기는 곡률을 초기에 잡고, extrude하며 귀 두께가 부위마다 점차 가늘어지게(taper) 만들며, helix와 concha 같은 접힘을 다듬고, 마지막에 머리와의 각도(alignment angles)를 조정. 귀 내부(안 보이는 곳)의 삼각형은 디테일이 필요 없어 숨겨도 된다고 명시.
2. **귀 해부 구조 목록(스타일화 sculpting에서 다루는 형태)** — YouTube "How to Sculpt an Ear in 3D | Anatomy for Sculptors"(Sculpt Art School, 업로드 2026-10-09, https://www.youtube.com/watch?v=voLa1E-POdk) 설명 원문 확인: helix, antihelix, tragus, antitragus, lobule(earlobe), Darwin's tubercle, triangular fossa, scaphoid fossa; 전체 실루엣과 주요 형태 → 작은 형태·디테일 순서. 짝 영상 "Ear Anatomy" Part 1(https://youtu.be/7Aj37vVnvNs).
3. **스타일화 귀 제작은 로우폴리 실루엣 블록아웃 후 프리스컬프트** — 80.lv "ZBrush Artist Breaks Down Stylized Ear Sculpting Process"(2025-09-16, https://80.lv/articles/learn-how-to-make-stylized-ears-using-zbrush) 원문 확인. Julia Acherontias: "blocking out a clean, simple silhouette using a low-poly mesh before moving on to free-form sculpting".
4. **귀 토폴로지 레퍼런스 모델 존재** — Sketchfab "Ear topology" by Andy Cuccaro(https://sketchfab.com/3d-models/ear-topology-2f7bdb1d9dd245d59044fa8aac464671) 페이지 확인: 다운로드 3.4k, 좋아요 61, 삼각형 수 표시. 페이지에 게시일 메타 없음 → AI 모드가 적은 2021-06-10은 **미확인**. 토폴로지 참고용 3D 모델이지 기법 문장은 없음.
5. **스타일화 코 sculpting은 큐빅 프리미티브 → 주요 면(planes) → 평면화** — 80.lv "Tutorial: How to Sculpt Stylized Nose in ZBrush"(2025-09-02, https://80.lv/articles/see-how-you-can-sculpt-stylized-nose-in-zbrush) 원문 확인. 큐빅 프리미티브로 시작해 코의 주요 면을 잡고, Move 브러시와 ZModeler로 기본 형태를 다듬고, DynaMesh 후 planarize; 특히 lower lateral cartilages를 **3개의 뚜렷한 실루엣 포인트**로 강조, Gio 브러시로 날카로운 엣지 처리(아티스트 Julia Acherontias).
6. **스타일화 귀 sculpting 튜토리얼 영상** — YouTube "Blender Sculpting - Stylized Ear. #tutorial #blender #3d"(J MundART, 게시 2026-02-26, https://www.youtube.com/watch?v=O-IoNkDwo9E) 페이지 확인. 설명: Blender 5.0에서 스타일화 귀를 단계별로 sculpt하는 영상.
7. **얼굴 토폴로지는 구(sphere) 시작을 피하고 코 브리지 라인에서 평면 패치로 시작** — AnimSchool Blog "3D Head Modeling Topology & Techniques"(2024-04-27, https://blog.animschool.edu/2024/04/27/3d-head-modeling-topology-techniques/) 원문 확인. 기본 구 프리미티브의 그리드 토폴로지는 얼굴 설계에 역효과; 코 브리지 부근에 평면을 두고 extrude하며 대칭 유지.
8. **코를 3그룹(브리지/코끝 공/콧방울 날개)으로 보는 구조 설명** — YouTube Proko "How to Draw a Nose - Anatomy and Structure"(게시 2012-09-26, https://www.youtube.com/watch?v=nWZZ3SFmDS8) 검색 스니펫 확인(제목·게시일은 페이지 메타 확인; 본문 3그룹 문구는 검색 스니펫 근거).
9. **하위 연결**: "How to Sculpt an Ear" 검색 결과에 free3dtutorials "Exploring Ear Anatomy for Artists with Logan Wiesen"(Shape Y=helix 외곽 / Shape U=가운데 곡선) 스니펫이 있었으나 원문 페이지가 응답 불가(타임아웃) → **미확인**(스니펫 근거만).

## 귀(Ear) — 구조 읽히게 단순화하는 기법

- **helix rim(바깥 테두리 말림)**: 귀 실루엣을 만드는 안쪽으로 말린 두툼한 띠. 귀 두께가 부위마다 taper되게 하고(AnimSchool), 실루엣과 주요 형태를 먼저 잡는다(Sculpt Art School). 로우폴리에서는 외곽 루프 하나(C자)로 충분.
- **antihelix(안쪽 능선)**: helix 안쪽의 굵은 볼록 능선. helix와 concha 사이의 한 단계 높이로 둔다(용어·형태 목록은 Sculpt Art School 확인; "Y자 능선 하나"라는 구체 단순화는 AI 모드 2차 종합 = 미확인).
- **concha(귓구멍 오목)**: 귀 중앙의 컵 모양 함몰. AnimSchool이 helix와 함께 concha를 이름 들어 접힘 다듬기 대상으로 명시. 실제 구멍 대신 한 단계 깊은 오목면으로 그림자 웅덩이를 만든다(AI 모드 종합 = 기법 제안, 출처 문장 아님).
- **tragus(귓구슬)**: 볼 쪽 앞 경계의 작은 돌기. Sculpt Art School 목록에 포함. 카툰에서는 작은 캡슐/삼각 돌기 하나로 암시.
- **lobe(귓불)**: lobule(earlobe)로 목록 확인. 아래쪽은 말림을 멈추고 물방울 덩어리로 마감(제안).
- **두께·회전·머리 부착**: block out 초기에 귀 뒤쪽이 두상에 감기는 곡률을 잡고, extrude하며 두께를 taper, 마지막에 머리와의 각도 정렬(AnimSchool 원문 확인). 구체 각도 수치(15~20도/10~15도)는 **미확인**. 귀 뒤-두상 사이 틈을 남겨 그림자가 지게 하는 것, 정면에서 일자로 세우지 않는 것은 AI 모드 제안(미확인).
- **흔한 실패(공/판 때우기)**: 매끈한 타원체 하나 + 분홍 속귀 판. 회피 = 실루엣(외곽 루프)과 두께·함몰(concha)을 먼저 분리하고, helix/antihelix/concha 사이에 높이 단차(plane break)를 만들고, 내부는 삼각형을 숨겨도 될 만큼만 디테일(AnimSchool), 로우폴리 실루엣 블록아웃 후 필요 부분만 스컬프트(80.lv 2025-09-16).

## 코(Nose) — 구조 읽히게 단순화하는 기법

- **콧대 bridge(쐐기/융기)**: 큐빅 프리미티브로 주요 면(planes)을 먼저 잡고 planarize(80.lv 2025-09-02 확인). 코 브리지 라인에서 평면 패치를 시작해 extrude(AnimSchool 2024-04-27 확인). 미간에서 좁고 아래로 넓어지는 사다리꼴 쐐기, 정면/측면 경계(plane break) 남기기는 AI 모드 제안(미확인).
- **코끝 tip(둥글되 처지지 않게)**: 완전한 구로 만들지 말고 윗면·옆면·아랫면이 만나는 평면 다이아몬드로 정리하라는 것이 AI 모드 제안(미확인). 원문 근거는 "구 대신 큐빅 프리미티브에서 출발해 주요 면을 잡고 planarize"(80.lv 확인), "구 시작을 피한다"(AnimSchool, 얼굴 전반).
- **콧방울 alar wing(콧방울)**: lower lateral cartilages를 3개의 뚜렷한 실루엣 포인트로 강조(80.lv 2025-09-02 확인). 날개를 코끝 옆면에서 괄호처럼 감싸게 배치하는 것은 제안(미확인).
- **콧구멍·인중**: 스타일화에서는 검게 뚫기보다 코 밑면(under-plane)의 얕은 홈/쉼표 모양 음영으로 암시, 인중은 윗입술 중앙 V 홈으로 암시(제안, 미확인). 로우폴리에서는 생략 또는 버텍스 컬러 대체(제안).
- **비율**: Proko 구조 설명은 코를 브리지/코끝 공/콧방울 날개 3그룹으로 봄(스니펫 확인). 콧방울 아랫부분을 코끝(코기둥)보다 살짝 위에 두어 코끝이 가장 아래에 오게 하라는 비례는 AI 모드 제안(미확인).
- **흔한 실패(막대+구슬)**: 콧대 끝에 구를 따로 얹은 형태. 회피 = 큐빅/웨지에서 출발해 주요 면과 흐름을 코끝까지 한 메시로 이어가고 planarize(80.lv 확인), 코 밑면(under-plane)을 만들어 코 아래 그림자가 생기게 함(제안), 콧방울-코끝 높이차(제안).

## techniques (analytic Blender 빌더 적용)

1. **로우폴리 실루엣 블록아웃 먼저** — how: 로우폴리 메시로 깔끔한 실루엣부터 block out 후에만 프리스컬프트(80.lv 2025-09-16 확인). apply: 빌더에서 귀·코를 디테일 파츠로 바로 쌓지 말고 1차 실루엣 프록시(외곽 루프/외곽선)를 먼저 렌더해 확인한 뒤 하위 파츠를 붙인다.
2. **helix rim = 말린 띠(C자 외곽 루프)** — how: 외곽 루프를 안쪽으로 한 번 인셋하고 앞으로 돌출시켜 두툼한 테두리 띠 형성(제안). apply: 귀 바깥 테두리를 얇은 원환/스윕 커브(귀 높이의 약 1/8 두께, 단면 원형)로 만들고 곡률은 귀 실루엣을 따라 C자로 감싼다.
3. **antihelix = 한 단계 낮은 내부 능선** — how: helix 안쪽에 굵은 볼록 능선 1개만 둠(제안, 용어 목록은 Sculpt Art School 확인). apply: helix보다 낮은(안쪽으로 들어간) 반원통/캡슐 파츠를 helix와 concha 사이에 1개 배치, 로우폴리면 능선 정점을 앞으로 당겨 각진 하이라이트.
4. **concha = 컵 모양 함몰** — how: 귀 중앙을 주변보다 한 단계 깊이 밀어 넣어 어두운 그림자 웅덩이(AnimSchool이 helix와 함께 concha를 접힘으로 명시). apply: 귀 베이스가 되는 판을 오목하게(또는 함몰 파츠를 얹어) 만들고 내부는 저해상 삼각형 허용(AnimSchool).
5. **tragus + lobe 마감** — how: 볼 쪽 앞 경계에 작은 돌기 하나, 아래는 말림 없이 물방울 덩어리(제안; tragus/lobule 용어는 Sculpt Art School 확인). apply: tragus는 작은 캡슐을 귀 앞 가장자리 볼 접점에, lobe는 구/방울 파츠를 최하단에 두껍게 배치.
6. **귀 두께 taper + 뒤쪽 곡률 + 머리 정렬 각도** — how: 초기에 귀 뒤쪽이 두상에 감기는 곡률을 잡고, extrude하며 두께를 부위별 taper, 마지막에 머리와 각도 정렬(AnimSchool 확인). apply: 빌더에서 귀 파츠를 두상에 flat 부착하지 말고, 위쪽 flare· 뒤쪽 tilt 회전과 뒤-두상 사이 간격을 파라미터로 두고 각도를 렌더로 조정(수치 값은 미확인).
7. **귀 내부 삼각형/디테일 예산 절약** — how: 안 보이는 귀 내부는 디테일 불필요, 삼각형 허용(AnimSchool 확인). apply: concha 안쪽·귀 뒤쪽은 저해상 파츠로 두고, 하이라이트가 걸리는 helix/antihelix 엣지에만 해상도·holding edge를 준다.
8. **코는 큐빅 프리미티브 → 주요 면 → planarize** — how: 큐빅으로 주요 면(planes) 잡고 Move/ZModeler, DynaMesh, planarize, Gio로 날카로운 엣지(80.lv 2025-09-02 확인). apply: 코 전체를 구/실린더 불리언으로 합치지 말고, 콧대(쐐기 박스)·코끝(로우폴리 다이아면)·콧방울 파츠로 나눠 계획하고 joint를 다듬는다.
9. **콧대는 코 브리지 라인에서 평면 패치로 시작** — how: 구 시작을 피하고 코 브리지 부근 평면에서 extrude(AnimSchool 2024-04-27 확인). apply: 빌더에서 콧대를 미간에서 시작하는 사다리꼴 쐐기(위 좁고 아래 넓게)로 두고, 윗면/옆면 경계를 남겨 plane break를 만든다.
10. **콧방울 = 3개의 실루엣 포인트** — how: lower lateral cartilages를 3개의 뚜렷한 실루엣 포인트로 강조(80.lv 2025-09-02 확인). apply: 코끝 좌우에 괄호형 콧방울 파츠를 두고, 정면 실루엣에서 코끝-콧방울-코밑이 3점으로 읽히게 배치.
11. **코 밑면(under-plane)과 콧구멍·인중 암시** — how: 코 밑면을 평평하게 만들어 아래 그림자 확보, 콧구멍은 얕은 홈/음영, 인중은 작은 V 홈(제안). apply: 코끝 파츠 아래에 어두운 under-plane 파츠를 넣고, 콧구멍은 깊은 구멍 대신 음각/어두운 재질 홈으로, 인중은 윗입술 중앙 홈으로 둔다.
12. **코끝-콧방울 높이차** — how: 콧방울 아랫부분을 코끝(코기둥)보다 살짝 위에 둬 코끝이 가장 아래에 오게 함(제안). apply: 빌더에서 콧방울 파츠 중심 높이를 코끝보다 약간 위로 잡아 처진 코(코끝이 콧방울보다 아래)를 피한다.

## action_items (Blender 빌더)

1. 귀를 단일 타원체로 두지 말고 helix rim(스윕/원환 띠) + antihelix(낮은 반원통) + concha(오목 베이스/함몰) + tragus(작은 캡슐) + lobe(방울) 5파츠 구조로 분해한다.
2. helix rim이 concha보다 물리적으로 튀어나오게 높이 단차를 주고, concha 안쪽은 저해상으로 둔다.
3. 귀를 두상에 flat 붙이지 말고 귀 뒤쪽이 두상에 감기는 곡률 + 뒤-두상 간격 + 위쪽 flare/뒤쪽 tilt를 파라미터로 두고 렌더로 각도를 조정한다(수치 각도는 미확인).
4. 코는 콧대(미간에서 시작해 아래로 넓어지는 사다리꼴 쐐기)·코끝(둥근 구가 아닌 면이 있는 다이아/박스형)·콧방울 좌우(괄호형, 정면 3 실루엣 포인트)로 나눠 만든다.
5. 콧대를 가느다란 막대+구슬로 두지 말고 콧대 윗면·옆면이 코끝 면으로 끊김 없이 이어지게 한다.
6. 코끝 아래 under-plane을 두어 코 아래 그림자를 만들고, 콧구멍은 얕은 홈/어두운 음영으로, 인중은 윗입술 중앙 V 홈으로 암시한다.
7. 콧방울 중심 높이를 코끝보다 약간 위로 두어 코끝이 가장 아래에 오게 해 처진 코를 피한다.
8. 수정 후에는 귀·코 각각 정면/측면/3/4 뷰를 렌더해 helix·concha 단차, 콧대-코끝 연속면, under-plane 그림자를 눈으로 확인한다.

## caveats / 미확인

- AI 모드 1차 게이트 탈락 후 재질의 결과 → **신선도 확정 불가**. AI 모드 답변 자체는 2차 자료로만 취급.
- AI 모드 답변의 구체 수치(귀 벌어짐 15~20도, 뒤로 10~15도, 외곽 12버텍스, 2~3면, "2026년 8월 12일 Blender 튜토리얼", "2026년 12월 기준 업계 표준") → 원문 대조 실패, **미확인**.
- Sketchfab Ear topology 게시일 2021-06-10 → 페이지 메타 없음, **미확인**.
- free3dtutorials Logan Wiesen의 "Shape Y=helix / Shape U=가운데 곡선" → 페이지 타임아웃, 스니펫만 있어 **미확인**.
- Proko 영상의 "3그룹(브리지/코끝 공/콧방울 날개)" 문구 → 검색 스니펫 근거(영상 제목·게시일은 메타 확인).
- 클레이/로우폴리/카툰 스타일별 폴리곤 예산·버텍스 수(AI 모드 표) → 대조된 원문 없음, **미확인**. 위 기법의 "제안" 표시 항목은 해부·튜토리얼 원문에서 직접 확인한 문장이 아니라 AI 모드 2차 답변 또는 구조 원리에서 도출한 적용안이다.
- websearch 도구 HTTP 403 → 실제 브라우저 DuckDuckGo 검색으로 출처 보충.

## 출처 목록

- AnimSchool Blog, "Modeling the Ear", 2025-01-17 — https://blog.animschool.edu/2025/01/17/modeling-the-ear/ (확인 2026-12-17)
- Sculpt Art School YouTube, "How to Sculpt an Ear in 3D | Anatomy for Sculptors", 업로드 2026-10-09 — https://www.youtube.com/watch?v=voLa1E-POdk (확인 2026-12-17)
- 80.lv, "ZBrush Artist Breaks Down Stylized Ear Sculpting Process", 2025-09-16 — https://80.lv/articles/learn-how-to-make-stylized-ears-using-zbrush (확인 2026-12-17)
- 80.lv, "Tutorial: How to Sculpt Stylized Nose in ZBrush", 2025-09-02 — https://80.lv/articles/see-how-you-can-sculpt-stylized-nose-in-zbrush (확인 2026-12-17)
- AnimSchool Blog, "3D Head Modeling Topology & Techniques", 2024-04-27 — https://blog.animschool.edu/2024/04/27/3d-head-modeling-topology-techniques/ (확인 2026-12-17)
- J MundART YouTube, "Blender Sculpting - Stylized Ear. #tutorial #blender #3d", 게시 2026-02-26 — https://www.youtube.com/watch?v=O-IoNkDwo9E (확인 2026-12-17)
- Proko YouTube, "How to Draw a Nose - Anatomy and Structure", 게시 2012-09-26 — https://www.youtube.com/watch?v=nWZZ3SFmDS8 (확인 2026-12-17)
- Sketchfab, "Ear topology" by Andy Cuccaro — https://sketchfab.com/3d-models/ear-topology-2f7bdb1d9dd245d59044fa8aac464671 (확인 2026-12-17; 게시일 미확인)
