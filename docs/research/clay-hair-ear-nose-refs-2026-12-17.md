# 클레이/스타일화 3D 캐릭터 머리카락 표현 기법·레퍼런스 조사

- 작성일: 2026-12-17
- 질문(고정 1문장): 스타일화 3D 캐릭터(폴리머 클레이 인형·토이·애니메이션)의 머리카락을 매끄러운 한 덩어리 캡이 아니라 가닥(strands)·클럼프(clumps)·가르마(parting)·층/레이어·잔머리·끝 taper로 표현하는 실제 아티스트·튜토리얼 기법과 작품 사례는 무엇인가.
- 현재 문제(맥락): 긴 구릿빛 머리 42파트지만 정수리 캡이 매끄럽고 굵은 락 몇 개가 한 덩어리처럼 보이며 가닥 결·가르마·잔가닥이 부족.
- 조사 방법: Google AI 모드(udm=50) 1회 질의 → 신선도 게이트 판정 → 명명된 튜토리얼·아티스트·영상의 원문 페이지를 직접 fetch(HTTP 200)와 oEmbed/YouTube 페이지 메타데이터(uploadDate)로 대조. websearch 도구는 HTTP 403으로 실패해 원문 직접 대조로 대체.
- AI 모드 신선도 게이트: 통과 (fresh=true, latestDate=2026-12, ageDays=16, sourceCount=2, reasons=[]). AI 답변은 2차 자료로만 취급하고 아래 원문 대조 결과로 정정·보강.

## 1. 원문 대조로 확인된 사례 (확인일 2026-12-17)

| # | 아티스트/제목 | URL | 게시일(원문 확인) | 핵심 내용 |
|---|---|---|---|---|
| 1 | Dan Eder — "Guide: Sculpting Stylized Hair in ZBrush" (80.lv 인터뷰) | https://80.lv/articles/guide-sculpting-stylized-hair-in-zbrush | 2020-09-11 (datePublished) | 워크플로 3단계: ① 레퍼런스로 머리를 chunk로 분할 ② sphere+Dynamesh로 chunk 블록아웃 ③ 실루엣/컨셉 대조. 블록아웃은 Move/Smooth/Inflate/Pinch만, 이후 DE_HairTubes(커스텀 IMM 커브 브러시, Dylan Ekren 제작)로 가닥을 "블록아웃 위에" 얹음. 가닥은 조각 브러시로 뭉개지 않게 유지 |
| 2 | Dylan Ekren — "DE HairTubes Brush" (Gumroad) | https://dekren.gumroad.com/l/de_hair | 날짜 미표기 | "IMM hair curves brush for Zbrush", "Change the curve graph to get better thick to thin results" (커브 그래프로 굵기→끝 taper 제어) |
| 3 | Pablo Muñoz Gómez (Pablander) — "Sculpting Stylised Hair in ZBrush" | https://www.pablander.academy/tutorials/sculpting-stylised-hair-in-zbrush | 2023-12-19 (페이지 표기) | 저해상도에서 Standard Refiner/move로 초기 볼륨 → 눈을 가늘게 뜨고 고대비 큰 'chunks/clumps' 식별(Paint로 구획 표시) → Surface Blocking으로 'flow'(방향) 부여 → Standard Blocking(스크루트 중앙에 날카로운 crevice=홈)으로 ZAdd/ZSub 번갈아 홈·요철 → 작은 브러시로 미세 홈 → CurveAlpha 커브 브러시로 두꺼운 가닥 추가 |
| 4 | Julien Kaspar — "Timelapse: Sculpting Hair — Stylized Character Workflow" (Blender Studio) | https://studio.blender.org/training/stylized-character-workflow/5d3a1c874980f083715e40f4/ | 페이지에 게시일 없음(미확인) | Blender Studio 공식 스타일화 캐릭터 워크플로 강좌 내 "Sculpting Hair" 타임랩스 레슨. 트레이너 Julien Kaspar 표기 확인 |
| 5 | ItsPaulTodd — "How to create FAST Stylized Hair/Fur in Blender 4.0" (YouTube) | https://www.youtube.com/watch?v=ethg2nYSjqg | 2024-01-12 (uploadDate) | 커브로 가닥 생성: 기본 형태 → 컨트롤 포인트 편집 → 에디트 모드 단축키 Scale=Alt+S(반경), Rotate=Ctrl+T(틸트) → 메쉬로 변환해 스컬프팅. 336k+ 조회 |
| 6 | Clay Bum — "How to make hair using clay │ Doll clay hair tutorial │ Chibi hair tutorial" (YouTube) | https://www.youtube.com/watch?v=sbDV3h3rcoM | 2022-11-02 (uploadDate) | 폴리머/에어드라이 클레이 인형(치비) 헤어: 가닥을 붙일 때 TLS(액상 폴리머 클레이)로 접착하고 손으로 이음새를 매끄럽게 정리. 에어드라이 클레이 기준이나 폴리머에도 적용 가능하다고 설명 |
| 7 | hart — "The Secrets to Stylized Hair - Episode 1" (YouTube) | https://www.youtube.com/watch?v=NWg0V9V_7Pk | 2022-05-02 (uploadDate) | ZBrush 전 과정: Blocking out Hair → 헤어라인과 메인 헤어 매스 조각 → "N" 모양 디테일 → 헤어라인에 변화(variation) 주기 → ZRemesh 후 폴리싱 → 사이드번즈/포니테일/엑스트라 헤어피스 |
| 8 | Ali Jalali — "Why Your Hair Sculpt Looks Wrong (And How to Fix it)" (YouTube) | https://www.youtube.com/watch?v=oiJJRNAcNjo | 2026-12-16 (uploadDate) | 레퍼런스 분석 → Primary 볼륨 블록아웃 → 개별 가닥(strand) 정련 → 마지막에 flyaways(잔머리)로 마감. 흐름(flow)과 형태 일관성 강조 |
| 9 | Ana Carolina Art — "Fast Way to Sculpt Hair in Zbrush - No Plugins, Only Default Brushes" (YouTube) | https://www.youtube.com/watch?v=smBp4wp-DPw | 2021-12-25 (uploadDate) | 기본 Curve Tube Snap 브러시로 가닥을 만들고 레이어로 겹쳐 쌓은 뒤, 가닥을 끊어 변주(breaking them up)하고 디테일링 |
| 10 | Miniez Shop — "How to Sculpt Polymer Clay Curls" (YouTube) | https://www.youtube.com/watch?v=HGukxSJbEug | 2022-06-10 (uploadDate) | 폴리머 클레이 컬: x-acto 칼, 익스트루더(다량 컬), 포터스 니들/이쑤시개, 실리콘 볼엔드 다월 툴 사용 |
| 11 | Dan Eder — "Creating Stylized Hairstyles Using ZBrush" (The Gnomon Workshop, YouTube 예고) | https://www.youtube.com/watch?v=jREZeOS3yas | 2023-03-23 (uploadDate) | 2.5시간 워크숍: 스타일화 캐릭터용 ZBrush 헤어 조형 심화 |
| 12 | Blender 5.3 Manual — Curve Geometry (Taper/Bevel/Radius/Tilt) | https://docs.blender.org/manual/en/latest/modeling/curves/properties/geometry.html | 문서(2026-12-17 확인) | Curve의 Tilt(탄젠트축 회전)와 Radius(스케일), Taper Object로 길이 방향 스케일 제어, Bevel profile로 단면 형상 정의 |

## 2. AI 모드 답변과 원문의 불일치 · 미확인

- 정정: AI 답변은 80.lv "Guide: Sculpting Stylized Hair in ZBrush"(2020-09)를 "Dylan Ekren" 작으로 적었으나 원문 저자는 Dan Eder다. Dylan Ekren은 그 글이 쓰는 DE_HairTubes 브러시 제작자(Gumroad)다. 두 인물을 분리할 것.
- 미확인: Antoine Dupuis "Stylized Hair Tutorial - Under A Glass Moon"(2020-04) — 원문 페이지/영상 확인 실패.
- 미확인: "3D BLENDER TIPS — Stylized Hair in Blender: Curves Tutorial"(2026-10) — YouTube 검색에서 해당 영상 확인 실패. (물방울 단면 Bevel + Taper End 기법 자체는 Blender Manual의 Bevel/Taper 기능으로 확인 가능하나, 해당 채널 영상은 미확인.)
- 미확인: Margot.arts TikTok("Creating hair for clay dolls", 2026-05) — oEmbed는 응답(영상 ID 타임스탬프 2026-05-15)하나 실제 페이지는 "현재 사용할 수 없는 동영상"으로 표시되고 제목·내용 미확인. AI 모드 출처 목록에 있던 링크.
- 미확인: Juliana LePine의 "물방울 가닥을 비틀어 웨이브" 특정 기법 — 채널·영상("Sculpting Freddie Mercury", L_vQW3xQEhc, 9년 전, 18M+ 조회)은 확인되나 기법 서술은 원문 미확인. julianalepine.com은 TLS 오류로 접속 실패.
- 미확인: Blender Studio "Timelapse: Sculpting Hair" 게시일(페이지 무기재), AI가 요약한 "큰 스컬프트 후 커브+리메시 결합" 서술은 영상 본문 미시청이라 미확인(트레이너 Julien Kaspar만 확인).
- AI 답변의 "Juliana Lepine", "3D BLENDER TIPS" 등 세부 연·월은 재질의 없이도 게이트 통과했으므로 AI 답변 자체는 2차 자료로만 기록.

## 3. 기법 카탈로그 (Blender analytic 빌더 적용안)

### T1. 청크 분할 블록아웃 (chunk blockout) — Dan Eder(80.lv, 2020-09-11)
- how: 레퍼런스를 보고 머리 전체를 몇 개의 큰 chunk(덩어리)로 나눈 뒤 sphere+Dynamesh로 블록아웃하고 실루엣을 컨셉과 대조.
- apply: 현재 42파트를 정수리/앞머리/측두 좌·우/후두 5~7개 chunk 그룹으로 재분류하고, 각 chunk의 바운딩 실루엣을 콘셉트 실루엣과 먼저 비교. chunk 단위로만 큰 형태를 고치고 가닥은 그다음 단계로 분리.

### T2. 클럼프 위계 (Primary → Secondary → Tertiary) — Pablander(2023-12-19), Dan Eder
- how: 눈을 가늘게 떠서 고대비 큰 clump를 먼저 잡고(Paint로 구획), Surface Blocking으로 큰 볼륨에 방향(flow)을 준 뒤, 작은 브러시로 줄여가며 2차·3차 클럼프/홈을 추가.
- apply: 빌더 파라미터를 3층으로 분리: big clump(굵은 락, 개수 5~7, 반경 최대), mid clump(15~20), strand/flyaway(40+, 반경 최소). 각 층에 크기·굽음·비틀림 지터를 따로 주고, big clump 사이에 mid clump를 끼워 "굵은 락 몇 개" 인상을 분산.

### T3. 클럼프 중앙 홈(crevice) 새김 — Pablander Standard Blocking("nice sharp crevice in the centre of the stroke"), ZAdd/ZSub 교대
- how: 스트로크 중앙에 날카로운 홈이 생기는 브러시로 클럼프를 2~3개의 능선 묶음으로 쪼개고, ZAdd/ZSub를 번갈아 눌러 자연스러운 들고남을 만듦.
- apply: 매끄러운 캡/락 단면을 원형 대신 "중앙 V홈 + 좌우 볼록" 프로파일(또는 2~3 로브)로 생성. 캡 자체에 가는 결 홈을 다수 파서(groove)→능선 사이 음각 라인이 로우폴리에서도 남도록. 홈 깊이 ~0.3R, 각도 ±20~30°.

### T4. 블록아웃 위에 별도 스트랜드 레이어 — Dan Eder, DE_HairTubes(Dylan Ekren)
- how: 블록아웃은 Move/Smooth/Inflate/Pinch로만 만들고, 그 위에 IMM 커브 브러시로 실제 가닥을 얹음. 가닥 위에 조각 브러시(ClayBuildup, DamStandard 등)를 쓰지 않아 깨끗한 가닥 엣지를 유지.
- apply: analytic 빌더에서 (1) 내층 캡 → (2) 중간 클럼프 → (3) 표면 가닥(얇은 튜브/커브) 3개 레이어를 별도 오브젝트/파트로 생성. 캡의 정점을 직접 디테일하지 말고 얇은 가닥 파트로 덮어 "가르마와 결"을 만든다.

### T5. 커브 그래프/taper로 굵기→끝단 제어 — DE_HairTubes(Gumroad), Blender Manual Curve Geometry
- how: IMM 커브 브러시의 curve graph(= profile)를 조절해 뿌리는 굵고 끝은 가늘게(thick to thin); Blender Curve는 Radius/Tilt/Taper Object/Bevel profile로 같은 효과.
- apply: 각 가닥에 반경 함수 r(t): t=0(뿌리) r0, t≈0.3~0.5 정점 1.1~1.3·r0, t→1 끝 0.02~0.05·r0. Blender curve bevel profile은 물방울/초승달 단면으로 만들어 능선 하이라이트가 생기게.

### T6. Blender 커브 가닥 + Alt+S 반경, Ctrl+T 틸트, 메쉬 변환 — ItsPaulTodd(2024-01-12)
- how: 커브로 가닥 형태를 그리고 에디트 모드에서 Alt+S(반경)·Ctrl+T(회전)로 가닥을 눕히거나 꼬고, 완성 후 메쉬로 변환해 추가 스컬프팅.
- apply: 빌더가 출력하는 가닥마다 curve tilt(가닥이 두피에 눕는 각도)와 radius ramp를 심고, 필요 시 convert to mesh로 통일. 두피 표면 스냅(normal offset)으로 뿌리 파묻힘 방지.

### T7. 가르마(parting)와 헤어라인 변주 — hart Ep.1(2022-05-02), Ali Jalali(2026-12-16)
- how: 헤어라인과 메인 헤어 매스를 먼저 조각하고, 헤어라인에 변화(variation)를 주고 "N" 모양 디테일을 넣음. 잔머리(flyaways)로 마감.
- apply: 정수리 center part 커브(좌/우 split, 오프셋 0.01~0.02로 비대칭 55:45)를 정의해 캡을 두 clump row로 분할하고 뿌리 방향을 반대로. 헤어라인 경계에 가는 strand 몇 가닥을 지그재그/N자로 추가.

### T8. 레이어링(아래층→위층 겹치기·변주) — Ana Carolina Art(2021-12-25), AI 답변(클레이 레이어링)
- how: Curve Tube Snap 가닥을 레이어로 겹쳐 쌓고, 가닥을 끊어(breaking them up) 반복을 깨서 자연스럽게.
- apply: 클럼프를 목덜미/아래층 → 정수리/위층 순으로 겹치고, 각 레이어에 z-오프셋과 길이 variation(±15%)을 준다. 동일 클럼프 복제 금지, 인접 클럼프와 50% 이상 겹쳐 빈틈(대머리) 방지.

### T9. 잔머리(flyaways) 별도 얇은 가닥 — Ali Jalali(2026-12-16), hart(extra hairpiece)
- how: 실루엣 바깥으로 얇은 독립 가닥을 몇 개 추가해 생동감을 줌.
- apply: 정수리·가르마·측두 경계에 반경 0.3~0.5R의 얇은 가닥 3~5개를 비대칭 배치. 끝은 taper 0. 실루엣 실루엣 체크에서 얼굴/귀 윤곽을 침범하지 않게.

### T10. 폴리머 클레이 실물 기법: 베이스 캡 + 가닥 + TLS 이음새 — Clay Bum(2022-11-02), Miniez Shop(2022-06-10)
- how: 얇은 베이스/가닥을 TLS로 접착하고 손으로 이음새를 매끄럽게; 컬은 익스트루더, 니들, 볼엔드 실리콘 툴.
- apply: (모델링 등가) 베이스 캡 파트는 얇게 유지, 가닥 뿌리는 캡에 살짝 파묻고(접착) 경계는 노멀/블렌드로 부드럽게. 컬은 나선(turns, radius 변주)으로 파라미터화.

## 4. 이미지 레퍼런스 검색어 (검색 URL/키워드)

- YouTube 영상 확인 소스: "ItsPaulTodd stylized hair Blender curves", "The Secrets to Stylized Hair hart", "Pablander sculpting stylised hair ZBrush"
- 이미지/작품 검색어(ArtStation·Pinterest·Instagram 공통): "stylized hair clumps sculpt", "ZBrush stylized hair clump hierarchy", "Blender hair curves bevel teardrop taper", "polymer clay doll hair strand tutorial", "OOAK doll hair clay layered strands", "anime hair parting sculpt ZBrush"
- 확인된 페이지 앵커: 80.lv(위 표 #1), pablander.academy(#3), studio.blender.org(#4), udemy/YouTube ItsPaulTodd(#5), YouTube Clay Bum(#6), YouTube hart(#7).

## 5. 출처 목록

http://80.lv/articles/guide-sculpting-stylized-hair-in-zbrush
https://dekren.gumroad.com/l/de_hair
https://www.pablander.academy/tutorials/sculpting-stylised-hair-in-zbrush
https://studio.blender.org/training/stylized-character-workflow/5d3a1c874980f083715e40f4/
https://www.youtube.com/watch?v=ethg2nYSjqg
https://www.youtube.com/watch?v=sbDV3h3rcoM
https://www.youtube.com/watch?v=NWg0V9V_7Pk
https://www.youtube.com/watch?v=GZgPpLbjwG4
https://www.youtube.com/watch?v=oiJJRNAcNjo
https://www.youtube.com/watch?v=smBp4wp-DPw
https://www.youtube.com/watch?v=HGukxSJbEug
https://www.youtube.com/watch?v=jREZeOS3yas
https://docs.blender.org/manual/en/latest/modeling/curves/properties/geometry.html
https://www.youtube.com/watch?v=KyH5yGJG45k (Dylan Ekren "Hairbrush method")
