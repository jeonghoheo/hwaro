# clay night v3 — hwaro 12초 클레이 디오라마 숏

밤의 제작실, 안경·콧수염·머스터드 후디의 클레이 **메이커**가 노트북 화면 속 토큰 선반 앞에서 엔터를 누른다.
60개의 컬러 클레이 **토큰 블록**이 화면 밖으로 쏟아져 매트 위를 행진하고, 황금 **포털**을 열며, 포털에서 v2의
터미널 창 마스코트 3인방(루비·골디·민트)이 튀어나와 춤추고 — 메이커가 박수 치며 환호한다. 어두운 LED 보드 엔드카드로 끝.

> 참고: 사용자가 준 OpenCode 클레이메이션 홍보 단편 2편
> (`x.com/JackJ2481/status/2133047051353272782`, `x.com/JackJ2481/status/2128556021752971762`)의
> "클레이 메이커·화면 속 토큰 블록·행진·토큰 카운터·포털·도트매트릭스 엔드카드" 문법을 실시간 WebGPU 디오라마로 재해석한 v3.
> v1(마스코트 3인방)/v2(관객 사람 추가) 소스·산출물은 아카이브의 `v1_no_person/`·`v2_human/`에 보존.

- 출력: **1920×1080 · 24fps · 12.0s (288프레임) · H.264 + AAC**, 파일 `out/clay_night_v3_12s_1080p.mp4`
- 구조(12.0s): ① 메이커가 엔터를 누르고 화면으로 푸시인(0–2.5s) ② 토큰이 화면 밖으로 쏟아져 두 레인 행진(2.5–5.0s)
  ③ 황금 포털·토큰 궤도·마스코트 3인방 등장/댄스(5.0–7.6s) ④ 메이커 감탄→박수→환호·데스크 풀백(7.6–10.5s)
  ⑤ 도트매트릭스 엔드카드(10.5–12.0s)
- 캐릭터/토큰/포털/컨페티 애니메이션은 **12fps on-twos**(1/12초 격자) + 결정론적 **boil**. 카메라·페이드·HUD만 24fps 연속.
- 렌더 스택: **three.js 0.187.0 `WebGPURenderer` + TSL**(DOF·Bloom·비네트·필름그레인) + **TypeGPU 0.12.12 compute** 점토 지문 노멀·펠트·글리터·나무결 512² 텍스처 7장
- 로컬 SDXL 스틸 3장(ComfyUI 0.48 + Draw Things gRPC, 무료): 창밖 설원 마을 `assets/window_vista.png`, 제작실 선반 배경 `assets/studio_shelves.png`, 포털 속 마을 `assets/portal_world.png`
- 메이커: `src/maker.js` — 큰 둥근 안경·콧수염·컬리 헤어·머스터드 후디(크림 끈·캥거루 포켓·`>_` 패치)·헤드폰·2관절 팔·흰자/홍채 표정. 엔터 스매시·입가에 두 손·박수·양팔 환호
- 토큰: `src/tokens.js` — `InstancedMesh` 블록 60 + 6종 양각 글리프 `>` `O` `*` `+` `=` `▣`. 화면 3×6 선반 → 포물선 비행 → 타원 2레인 3Hz 행진 → 포털 주위 3밴드 궤도
- HUD/오버레이: `● REC 23:48:xx`, 뷰파인더 코너, `TOKENS USED` 3→56,000,000,000,000, 캡션 `> tokens.march(60, "on twos")` / `opening 1 tiny portal…` / `FRI · DEC 18 / 56 trillion tokens`, 캔버스 5×7 도트매트릭스 엔드카드
- 오디오: `tools/make_audio.py` 재작성(12s, 90 BPM C major, numpy 절차 합성 — 타이핑 클릭·엔터 thock·토큰 행진 틱·퍼커션·포털 라이저/벨·팝/착지·박수·환호·엔딩 차임)
- Cycles·Blender 렌더 **미사용**. Blender는 이 숏에서도 사용하지 않았다.

## 실행

```sh
cd shorts/clay-night
npm install                            # three 0.187.0, typegpu 0.12.12, esbuild, unplugin-typegpu
node build.mjs                         # src/main.js -> dist/app.js (unplugin-typegpu esbuild 플러그인)

# 개발 미리보기 (브라우저)
node tools/serve.mjs                   # http://127.0.0.1:8123/src/index.html?live=1

# 스틸 1장씩 확인 (예: 0.8 1.42 3.8 6.2 8.55 10.3 11.0)
node tools/shot.mjs check 0.8 3.8 8.55 10.3 --ss=1.5

# 결정론 셀프테스트(16프레임×정·역순×새 세션 = 32회) + 전체 288프레임 캡처
node tools/capture.mjs --selftest --ss=1.5
node tools/capture.mjs --ss=1.5 --dir=out/frames

# 오디오 합성 + MP4 인코딩
~/ComfyUI/.venv/bin/python tools/make_audio.py
sh tools/encode.sh                     # -> out/clay_night_v3_12s_1080p.mp4
```

캡처 도구는 `~/Library/Caches/ms-playwright/chromium-1217/chrome-mac-arm64/Google Chrome for Testing.app`을 기본으로 쓰며
`CHROME_BIN` 환경변수로 바꿀 수 있다. 헤드리스에서도 WebGPU 백엔드로 동작한다.
`capture.mjs`는 부팅 직후와 마스코트 첫 등장 시의 지연 파이프라인 컴파일 편차를 없애기 위해 워밍업 렌더·캡처 1회(버림) 후 측정한다.

## SDXL 스틸 재생성 (선택)

Draw Things gRPC 서버(7859)와 ComfyUI(8188)를 띄운 상태에서:

```sh
~/DrawThings/bin/gRPCServerCLI-macOS ~/DrawThings/models --no-response-compression --model-browser &
(cd ~/ComfyUI && .venv/bin/python main.py --port 8188) &
# 1) 창밖 설원 (v1/v2/v3 공통)
node tools/sdxl.mjs --out assets/window_vista.png --w 768 --h 1024 --steps 20 --seed 20261219 --prefix claynight_vista \
  --neg "window frame, window, indoor, room, door, building facade, close-up wall, text, watermark, photo, digital art, low quality" \
  --prompt "handmade claymation miniature diorama of a snowy village at night seen from a distance, open landscape, huge glowing full moon high in a deep indigo starry sky, rolling snow hills, tiny cozy clay cottages with warm glowing windows and snow-covered roofs, small clay pine trees, soft cinematic moonlight, tilt-shift miniature photography, handcrafted plasticine texture, rich detail, film still"
# 2) 제작실 선반 배경 (v3) — 1024×576·24스텝·208s
node tools/sdxl.mjs --out assets/studio_shelves.png --w 1024 --h 576 --steps 24 --seed 20261220 --cfg 7.0 --prefix claynight_shelves \
  --neg "people, person, face, hands, character, text, letters, words, numbers, watermark, logo, signature, photo, digital art, flat vector, low quality, blurry, deformed, duplicate, frame border, split image" \
  --prompt "handmade claymation miniature movie set background, cozy artist studio wall at night, warm wooden shelves densely packed with colorful handcrafted clay books, tiny potted plants, glass jars of brushes and pencils, pinned storybook sketches and notes, little handmade clay toys and figurines, small warm fairy lights, deep teal wall in shadow, soft amber lamp glow, stop-motion puppet film set, hand-sculpted plasticine texture with fingerprints, tilt-shift macro photography, shallow depth of field, rich warm cinematic lighting, no people"
# 3) 포털 속 마을 (v3) — 1024×1024·24스텝·356s
node tools/sdxl.mjs --out assets/portal_world.png --w 1024 --h 1024 --steps 24 --seed 20261221 --cfg 7.5 --prefix claynight_portal \
  --neg "people, person, face, characters, text, letters, words, watermark, logo, signature, photo, digital art, flat vector, low quality, blurry, deformed, frame border, split image, portal frame, circle border" \
  --prompt "handmade claymation miniature wonderland seen through a glowing portal, tiny handcrafted clay village with candy-colored roofs on rolling golden hills at sunset, winding path paved with tiny colorful clay blocks leading to a distant glowing tower, giant soft full moon low on the horizon, tiny clay pine trees and flowers, warm amber and violet sky with soft clouds, dreamy tilt-shift macro photography, handcrafted plasticine texture with fingerprints, rich detail, cinematic warm light, no people, no text"
```

`assets/window_night.png`는 v1/v2의 대체 스틸(현재 기본 미사용). UI 파라미터 `?aiwindow=vista|night|0`로 창밖 스틸을 선택한다.

## 파일

| 경로 | 역할 |
|---|---|
| `src/main.js` | 렌더러·RenderPipeline(DOF+Bloom+비네트+그레인)·SDXL 텍스처 로드·HUD/엔드카드 DOM 갱신·캡처 API |
| `src/maker.js` | 메이커 지오메트리·2관절 팔·표정·타이핑/엔터/감탄/박수/환호 안무(`updateMaker`) |
| `src/tokens.js` | 토큰 60개 InstancedMesh·글리프 6종·화면→비행→행진→포털 궤도(`createTokens`) |
| `src/anim.js` | 5비트 타임라인·샷 카메라/DOF·마스코트 3인방 v3 안무·포털/라이트 fx·HUD 토큰 카운터(`updateAll`) |
| `src/character.js` | 마스코트 3인방(리그·펠트 보송털·글래스·베레모·파티모자·태엽 열쇠) + 공용 점토 헬퍼 |
| `src/set.js` | 제작실 세트·SDXL 선반 패널·노트북(토큰 선반 스크린)·파스텔 키보드·오리·포털·조명·컨페티 |
| `src/textures.js` | TypeGPU compute 커널 4개 → 텍스처 7장 (clay/felt/glitter/wood) |
| `src/materials.js` | 텍스처 → three.js WebGPU 노드 재질 |
| `src/index.html` | 캔버스 + HUD(REC·토큰·캡션·뷰파인더) + 도트매트릭스 엔드카드 캔버스 + CSS |
| `tools/capture.mjs` | CDP 288프레임 캡처 + `--selftest`(16프레임×정·역순×새 세션) + 워밍업 |
| `tools/shot.mjs` | 특정 시각 스틸 캡처 |
| `tools/make_audio.py` | 12초 사운드트랙 합성(90 BPM) |
| `tools/encode.sh` | out/frames + out/clay_night.wav → `out/clay_night_v3_12s_1080p.mp4` |
| `tools/sdxl.mjs` | ComfyUI+Draw Things SDXL 1장 생성 |
| `assets/` | SDXL 스틸 3장 + 대체 1장 (window_vista, studio_shelves, portal_world, window_night) |
| `out/` | 캡처 산출물(프레임·MP4·컨택트시트·요약 JSON) — 저장소 ignore 대상 |

## 결정론

- 모든 난수는 고정 시드(멀티플라이어·해시), 애니메이션은 `frame → t → stepIdx`의 순수 함수.
- 토큰 궤적(`uBase`·비행 포물선·궤도), 메이커 포즈(`KEYS_R`/`KEYS_L`), 마스코트 안무, 포털·컨페티·그레인 모두 `stepIdx`에서 계산하며 누적 상태가 없다.
- `node tools/capture.mjs --selftest --ss=1.5`가 16개 프레임(3·34·46·70·92·120·140·156·158·180·190·204·228·250·266·282)을 정순·역순으로 두 번, 그리고 새 브라우저 세션에서 다시 캡처해 PNG SHA-256 일치를 확인한다(워밍업 1회 후).
