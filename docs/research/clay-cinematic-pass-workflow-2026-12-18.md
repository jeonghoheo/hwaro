# 클레이 시네마틱 패스 작업법 — clay night v3 → v3.3에서 검증된 재사용 플레이북 (2026-12-18)

- 목적: "참고 영상/레퍼런스 같은 느낌으로 더 개선해줘"류의 시각 패스를 **어떤 순서와 수단으로** 했는지 기록해, 다음 패스(레나 교체, 클레이 흉상, 새 숏)에서 그대로 재사용한다.
- 근거: `shorts/clay-night/` v3(최초) → v3.1(메이커 재조형) → v3.2(사람 집중) → v3.3(시네마틱 패스). 설계 `docs/design/short-clay-night-v3-plan.md` §7~§9, 리뷰·수치 `docs/review/short-clay-night-v3-2026-12-18.md` v3.1~v3.3 절.
- 한 줄 요약: **① 참고물을 다시 열어 "느낌"을 항목별 결함으로 번역 → ② 스택별 레버(포스트·카메라·캐릭터·세트·UI)에 하나씩 매핑 → ③ 근접 렌더로 눈으로 보고 수치로 지시해 반복 → ④ 결정론 게이트 전량 재실행 + 정적 검수 + 기록·보존.**

## 0. 빠른 체크리스트 (새 패스 시작할 때)

1. 참고물(영상/이미지/레퍼런스 사진)을 다시 열고, 관찰 항목 6개로 표를 채운다: **빛·색·초점 / 카메라·구도 / 주인공 비중·표정 / 캐릭터 조형·질감 / 세트·소품 / 화면·UI·타이포**.
2. 현재 산출물의 프레임·컨택트시트를 같은 항목으로 나란히 놓고 **결함을 5개 이하의 구체 문장**으로 적는다(예: "필 1.45–1.85로 그림자 부족", "4.55–5.0s 리액션 컷 부재", "홍채가 흰자 밖으로 돌출").
3. 결함마다 **측정 가능한 변경값**을 정한다(bloom 0.34/0.62/0.80, focal 0.78–1.45, fill 0.78–0.90, 각도/반지름/위치/시간 상수).
4. 큰 변경은 **설계 문서에 먼저** 적고(`docs/design/*.md`), 코드는 `src/`에서 스택별로 나눠 수정한다.
5. 개발용 근접 캡처(`tools/maker_dev.mjs`·`tools/shot.mjs`)로 **첫 컷·얼굴·손·히어로**를 먼저 확인하고, 이미지를 직접 열어 문제를 말로 적은 뒤 수치로 다시 지시한다.
6. 통과 게이트 전량 재실행: 빌드 → 셀프테스트 2회 연속 → 288프레임 캡처 → 인코딩/ffprobe → 컨택트시트·스틸 해시 → reviewer 정적 검수(최대 2패스) → 아카이브·리뷰 문서·NOW/기억 갱신.
7. 시각물은 **사용자 시각 승인 전 "완료" 표기 금지**. 매 패스 첫 컷 PNG 경로와 달라진 점 3줄을 보고한다.

## 1. 참고물 다시 읽기 (v3.3에서 실제로 한 것)

- 참고: OpenCode 클레이메이션 단편 2편 `x.com/JackJ2481/status/2133047051353272782`(67.2s), `x.com/JackJ2481/status/2128556021752971762`(71.0s). 사본·프레임·컨택트시트는 `~/.../T/opencode/xvideo2/` 및 아카이브 `spike/`·문서 §1 표에 보존.
- 본 것은 표면(장르 패러디)이 아니라 **문법**:
  - 따뜻한 실용광 vs 차가운 밤 그림자, 얕은 심도·보케·블룸·그레이드로 만드는 영화적 대비.
  - 인물을 크게 잡는 미디엄 클로즈와 **중반 리액션 컷**, 카메라 푸시인/풀백.
  - 표정 풍부한 클레이 인물(큰 눈·눈썹·헤어·소품 접촉: 키보드·볼·박수·환호)과 입체감 있는 마스코트.
  - 실제 소프트웨어 UI처럼 보이는 화면, 절제된 미장센(커튼·보케·먼지), 도트매트릭스 엔딩.
- **하지 않은 것**: 참고작의 65–70초 다중 세계·AI 영상 질감·모션 블러를 흉내 내려 스택을 바꾸지 않았다. 12초 단일 책상 실시간 WebGPU라는 제약을 유지한 채 **겹을 수 있는 층만** 끌어올렸다.

## 2. 결함 진단 → 수정 매핑 (v3.2 → v3.3 실제 표)

| 분류 | v3.2의 결함 (관찰) | v3.3 수정 (수치) | 파일 |
|---|---|---|---|
| 빛·색·초점 | 균일한 주황 플랫 톤(필 1.45–1.85), 약한 DOF(focal 1.5–3.6·bokeh 1.5), 약한 블룸, 주황 SDXL 선반 노이즈, 포털 백색 날림 | bloom(0.34,0.62,0.80), exposure 1.04, TSL 그레이드(채도 1.12·대비 1.13·쿨섀도 `vec3(0.89,0.965,1.11)`↔웜하이라이트 `vec3(1.055,1.0,0.925)`·타원 비네트 −0.50(0.27–0.72)·그레인 0.052), DOF focal 0.78–1.45·bokeh 2.2–3.0, fill 0.78–0.90·rim 1.0–1.25, `studio_shelves_soft.png`(eq sat 0.62·bright −0.035·gblur σ2.2)+쿨 tint (0.33,0.39,0.54), flash 0.42→0.24 | `src/main.js`, `src/set.js`, `src/anim.js` |
| 카메라·구성 | 오프닝 와이드에서 메이커 ~20%, 2.5–7.6s 메이커가 배경/화면 밖, 중반 리액션 컷 없음, 정적 | 6샷: 샷1 미디엄 클로즈→푸시인, `T.react=4.55` 샷2b 와우 클로즈(4.55–5.0s), 샷4 박수 클로즈 홀드(u<0.38) 후 환호 풀백 | `src/anim.js` |
| 주인공 조형 | 홍채·동공이 흰자 밖으로 돌출, 정형 컬, 타이핑 손이 키보드 위 공중 부유, 직선 스틱 V 환호, 좁은 어깨·얇은 손가락 | 눈=구형 셸(EYE r 0.080, scale [1,1.05,0.82])+구면 캡 홍채(반각 0.675, 1.020)·동공(0.344, 1.032)·하이라이트 2개, 시선 `ig.rotation.y/x=gaze*10.5`; 눈꺼풀 구면(0.087, [1,1.03,1.0]); 눈썹 faceZ 피벗(BROW_Y 0.548, r 0.0275−0.008u); 코 r 0.049+콧구멍; 콧수염 말린 끝 7점; 미소 ±0.094·치아 0.092; 주근깨 10·볼터치 0.043; 이마 스트레이 5+랜덤 컬 20; 토르소 최대 r 0.400·z 0.72·큰 칼라; 손가락 +0.0025~0.003; POSES 재역산(type [0.148,0.232,0.500], cheer [0.505,1.640,0.090] 굽힌 팔 V, clapClosed/Open); `wAwe2` 리액션 표정 | `src/maker.js`, `tools/solve_maker_arm.mjs` |
| 마스코트 | 라운드박스+검은 패널의 평면 앱 아이콘, 막대 팔·작은 손 | 바디 rbox(0.64,0.58,0.40)·deform 0.010, 크림 베젤(0.528×0.378)+짙은 패널(0.462×0.312), 버튼 코 0.031, 눈 0.060·하이라이트 0.0185, 눈썹 0.162×0.056, 입 torus 0.048/0.016, 볼 0.035, 신호등 0.046, 팔 캡슐 0.064+미튼 0.084+엄지 0.040, 다리 0.072/0.080·신발 0.205×0.115×0.30 | `src/character.js` (+`src/anim.js` 상수 정합) |
| 세트·UI | 목업 문구(`tiny-friends.local · orchestrator`)·장식 텍스트 과다, 빈 벽·책상 위 먼지, 회색빛 선반 패널 | `makeScreenCanvas` 터미널 UI 전면 재설계(짙은 남색, `$ hwaro run clay-night`, `tokens loaded: 18 / 60`, shelf.a/b/c, `tokens ready · press ENTER ▌`, ENTER 뱃지), 커튼 8폴드×2+봉·링(짙은 틸, fold y 2.585), 벽 #1c3348·fog 0.022, 창 tint (0.68,0.78,0.97), 램프 톤다운·bulb 6.4/4.2/1.95·glow 0.70, 쿨 림 `rim` #8fb8ff, dust bz −2.6..−1.35, 배경 보케 오브 12개(0.075–0.16, opacity 0.48–0.70), 조명 색 key #ffc48a·lampP #ffa45c·moon #7fb0ff·windowFill #6aa4ff·fill #ffe4cb | `src/set.js` |
| 검증 도구 | 리액션 컷이 셀프테스트 표본에 없음 | `capture.mjs` 워밍업·selftest에 프레임 112 추가(16→17프레임, 34회 검사) | `tools/capture.mjs` |

## 3. 스택별 레버 메모 (three.js + TSL + TypeGPU clay-night)

- **포스트 (`src/main.js`)**: `RenderPipeline`의 DOF→Bloom→출력 뒤 TSL 노드로 그레이드. luminance 기반 쿨섀도/웜하이라이트 믹스, `saturate` 클램프, `smoothstep` 타원 비네트, 12fps 양자화 그레인. SDXL 배경은 원본을 지우지 말고 **파생 파일**(저채도·블러)을 만들어 교체하고 패널 tint로 전경과 분리한다. `loadTex` 실패 시 null 가드.
- **카메라·빛 (`src/anim.js`)**: `SHOTS`는 `p0/l0/fov0/f0/focal0/bokeh0` 키와 `ease`(또는 `keys[]`)로 정의. 컷 경계에 리액션을 끼워 넣을 때는 `T` 상수(`react`, `cut1`..`cut4`)와 `cameraAt` 분기·`SHOTS` 인덱스를 함께 고친다. 샷별 조명 9변수(fill·key·makerKey·screenInt·screenGlow·hemi·moon·windowFill·rim)를 분기마다 빠짐없이 정의. HUD/캡션/플래시·`screenBoost`도 같은 타임라인 상수에서 파생.
- **캐릭터 (`src/maker.js`)**: 리그 부품을 추가/이동할 때 `updateMaker`가 매 프레임 덮어쓰는 상수와 모듈 상단 상수를 **같은 값으로** 유지한다(마스코트 `anim.js` 하드코딩 4상수도 동일). 손이 목표에 닿는 포즈는 감으로 두지 말고 `tools/solve_maker_arm.mjs`로 FK 역산하고 3자리 일치 검사. 팔 소매는 `makeSleeveGeo`/`updateArmSleeve`의 원호 필렛(반지름 dip)으로 분절감을 없앤다. 눈은 구형 셸+구면 캡, 눈꺼풀은 감김에서 홍채·흰자를 완전히 덮는지 **수치/투영 면적**으로 확인. 머리카락은 `sweep`으로 만든 락을 재질별 `mergeGeometries`로 병합(드로우콜 절약). 표정은 `wAwe1/wAwe2/wCheek/wClap/wCheer/wType` 가중치의 합성으로 만들고 blink 시각은 컷·클로즈업 첫 프레임과 겹치지 않게 옮긴다(`(t+1.85)%2.75` → 0.90/3.65/6.40/9.15s).
- **마스코트 (`src/character.js`)**: 베젤·패널·코·눈썹·입·볼·신호등·팔(캡슐+미튼+엄지)·다리·신발을 키워 입체감을 준다. `anim.js`의 `updateCastV3`가 덮어쓰는 눈/눈썹/입 값도 `character.js`와 맞춘다.
- **세트 (`src/set.js`)**: 화면 캔버스 UI, 커튼, 벽·fog·창 tint, 램프·쿨 림, dust 범위, 보케 오브. 새 요소가 기존 `set.update` 루프(dust 스키마)와 충돌하지 않게 한다.
- **결정론**: `src/*.js`에 `Math.random`·`Date` 금지, `h01(seed, step, salt)`·고정 시드만. 셀프테스트는 17표본×정/역순×새 세션 34회 해시 비교.

## 4. 반복 루프 — "눈으로 보고, 수치로 지시한다"

1. **근접 캡처**로 문제 부위를 먼저 본다.
   - `node tools/maker_dev.mjs --tag=<tag> --t=0.5,1.33,4.6,7.8,8.5,9.6 --views=face,front,three` → `out/maker_dev/<tag>_*.png`
   - `node tools/shot.mjs <tag> 0.8 4.6 8.54 10.3 --ss=1.5` → `out/shots/`
   - 필요하면 `ffmpeg -vf "crop=w:h:x:y"`로 크롭해 확인(임시 크롭은 끝나면 삭제).
2. **메인이 이미지를 직접 읽고** 결함을 관찰 문장으로 적는다(예: "블링크 프레임에서 흰자·홍채가 눈꺼풀 밖으로 보인다", "감탄 컷 첫 프레임이 눈감음").
3. 결함을 **수치/불리언으로 번역**해 작업자(또는 본인)에게 지시한다: 반지름 0.084→0.086·scale z 0.85→1.0, blink offset 0.92→1.85, 손목 좌표, 색 HEX, 시간 상수.
4. 수정 후 `node build.mjs` → 같은 근접 캡처로 **전후 비교**. 해결되지 않으면 같은 작업자 세션에 1회 보완를 요청하고, 그래도 안 되면 메인이 직접 1회 고친다(새 작업자로 같은 위임을 반복하지 않는다).
5. 코드가 자리 잡으면 **전량 게이트**를 돌리고, reviewer에게 static 검수(치명/중간/경미, 최대 7건)를 1패스 받는다. 지적은 전부 반영한 뒤 **빌드부터 전량 재실행**한다(문서 수치·해시도 최종 실행값으로 교체). 같은 결과 2회 연속 사용자 반려 시 3차 수정 전 방향을 1회 묻는다.

## 5. 검증 파이프라인 (실행 순서·명령·통과 기준)

작업 디렉터리: `~/Desktop/My/hwaro-worktrees/clay-short/shorts/clay-night`

```sh
node build.mjs                                              # [build] src/main.js -> dist/app.js bytes/time
node tools/capture.mjs --selftest --ss=1.5 > out/selftest_<v>_a.log 2>&1
node tools/capture.mjs --selftest --ss=1.5 > out/selftest_<v>_b.log 2>&1   # 2회 연속 PASS(34/34), 17프레임 해시 목록 동일(로그 파일 SHA는 elapsed_s·부팅 시각 차이로 다를 수 있음)
node tools/capture.mjs --ss=1.5 --dir=out/frames > out/capture_<v>.log 2>&1 # 288 PNG 1920×1080, errors 0
sh tools/encode.sh > out/encode_<v>.log 2>&1                 # out/clay_night_v3_12s_1080p.mp4
ffprobe -v error -show_entries format=duration,size,bit_rate:stream=... out/clay_night_v3_12s_1080p.mp4
ffmpeg -v error -i out/clay_night_v3_12s_1080p.mp4 -f null - # 디코드 오류 0
ffmpeg -hide_banner -i out/clay_night_v3_12s_1080p.mp4 -af volumedetect -vn -f null - # mean/max dB
# 컨택트시트 24컷(첫 타일 검정 방지 위해 프레임 8부터 12간격) + 상세 시트 A/B
ffmpeg -v error -y -framerate 24 -start_number 0 -i out/frames/frame_%04d.png -vf "select='gte(n,8)*not(mod(n-8,12))',scale=512:288,tile=6x4" -frames:v 1 -q:v 2 -update 1 out/contact_sheet<v>.jpg
# 대표 스틸 복사 + SHA-256 앞16 기록, 셀프테스트 해시 17개·캡처 17표본 대조(컷 첫 프레임 112·120만 순서 의존 ±LSB 차이, PSNR 88.5–89.5dB·육안 동일)
```

- 산출물은 `out/`(ignore), permanent archive `~/.local/share/opencode/files/archive/hwaro-clay-night-2026-12-18/`(top-level canonical 갱신 + `*_vXX*`, 이전 버전은 `v<ver>a_*` 폴더로 통째 보존).
- 문서 갱신: `docs/design/short-clay-night-v3-plan.md`(as-built 절 추가), `docs/review/short-clay-night-v3-2026-12-18.md`(수치·해시·reviewer·한계·승인 대기), `shorts/clay-night/README.md`, `~/.local/share/opencode/files/memory/projects/hwaro/notes.md`, `~/Desktop/My/AI-personal-memory/NOW.md`.
- 아카이브 동기화 후 `cmp`/SHA로 canonical과 out 파일이 같은지 확인. 임시 스크래치 도구·크롭 파일은 정리하고 `ps`로 lingering process 0 확인.

## 6. 함정·교훈 (실제로 겪은 것)

- **blink × 컷 첫 프레임**: blink가 리액션 클로즈업 첫 2프레임(110·111, 4.583s)에 걸리면 컷 인상이 눈감음이 된다. blink 시각을 옮기고, 감김 `lidAngle=1.22`에서 눈꺼풀 캡이 홍채·흰자를 덮는지 반드시 수치로 확인(캡 반지름 0.084→0.086·scale [1,1.03,1.0]).
- **상수 덮어쓰기**: `anim.js`가 `character.js`의 새 눈썹/눈/입 상수를 옛 값으로 매 프레임 덮어쓴 적이 있다. 리그 상수를 바꾸면 모든 쓰기 지점을 grep해서 정합.
- **셸 제약**: `set --`·`rm -rf`·`find -delete` 등이 포함된 명령은 permission denied가 날 수 있다. 명시적 고정 경로 `cp`/`rm -f`와 따옴표로 처리. 큰 JS/문서 편집은 `// @input` 블록으로.
- **헤드리스 rAF 정지**: `tools/cdp.mjs`의 `--disable-gpu-vsync --disable-frame-rate-limit` 필요. 지연 파이프라인 컴파일 편차는 워밍업(프레임 렌더 21개 + 캡처 버림)과 셀프테스트 새 세션 동일 워밍업으로 제거. 표본에 새 컷 프레임(112)을 넣는 것도 잊지 말 것.
- **winding/uv**: `sweep()` 튜브 인덱스는 외향(a,b,c / b,d,c)이어야 하고 uv 속성이 없으면 경고. 보이지 않던 내향 메시가 조명 패스에서 드러난다.
- **캡처 표본 vs 셀프테스트 LSB 차이**: 컷 첫 프레임 112·120에서만 순서 의존 ±수 LSB 차이가 재현됐다(PSNR 88.5–89.5dB, YMAX≤5). 캡처 순서/셀프테스트 순서를 각각 재현해 동일 해시가 나오는지 확인하고 육안 동일이면 결함이 아니라 특성으로 기록한다(원인 미확인).
- **컨택트시트 첫 타일**: 프레임 0에서 시작하면 페이드인 검정 타일이 첫 칸을 차지한다 → 프레임 8부터 12간격 24컷.
- **오디오**: v3.3은 WAV 무수정. 오디오를 바꾸지 않았으면 해시·볼륨만 확인하고 "주관 청취 품질 미확인"을 한계에 남긴다.
- **문서 수치**: 최종 재실행 뒤 빌드 바이트/해시·셀프테스트 시간·캡처 시간·MP4 SHA·스틸 해시를 전부 최종 로그값으로 교체(이전 실행값이 남지 않게 grep 점검). placeholder(`@@...@@`)·구 해시 잔존 0 확인.

## 7. 새 캐릭터/새 패스(예: 레나)에 그대로 옮기는 순서

1. 레퍼런스 특징 표 만들기(얼굴 비율·피부·눈·눈썹·코·입·머리·귀걸이·복장·금지 요소).
2. 기존 리그 계약 파악: export 이름, `updateMaker(h, ts)` 시그니처, `POSES`·팔 앵커·소매 로직, 하드코딩 덮어쓰기 지점, `makeArm`/`refs` 사용처.
3. 남성 전용 부품(안경·콧수염·후디·헤드폰·패치)을 제거하고 새 부품(긴 구리 웨이브 머리·주근깨·로즈 입술·민트 코트·크림 카울·단추·진주 스터드)을 **같은 스타일 문법**(clay 재질, sweep+merge, 구면 캡 눈, faceZ 추적)으로 구현. 손이 닿아야 하는 포즈(볼·키보드·박수)와 머리 락의 간섭을 좌표로 확인.
4. 근접 캡처로 얼굴·측면·손·표정을 반복 점검 → 전량 게이트 → reviewer → 아카이브/문서/기억.
5. 한계는 정직하게: "참고작과의 규모·질감 격차는 구조적", "매끈한 장난감 질감", "오디오 주관 청취 미확인" 등. 사용자 시각 승인 전 완료 금지.

## 8. 적용 사례 (2026-12-18)

- **v3.4 레나 교체**: 같은 방식(레퍼런스 특징 표 → 남성 부품 제거·레나 부품 구현 → 근접 렌더 `maker_dev` 메인 열람·수치 지시 4패스 → 빌드/셀프테스트/캡처/인코딩/reviewer/아카이브)으로 `src/maker.js`를 남성 메이커에서 레나로 교체. 상세 수치·해시는 `docs/review/short-clay-night-v3-2026-12-18.md` v3.4 절.
