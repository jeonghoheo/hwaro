# Draw Things × ComfyUI 확장 스파이크 결과 (2026-12-17)

- 목적: 기본 ComfyUI+SDXL(MPS) 427.64초 기준선을 같은 프롬프트·1024×1024·20스텝으로 Draw Things 확장 경로와 비교. **로컬 무료 모드만** 사용, Cloud/DT+·OpenCode 이미지 모델 미사용.
- **결론: 통과.** ComfyUI 0.48.0에서 오류 없이 1장 생성, `150.28초(약 2분 30초)`로 기준선 427.64초보다 **2.85× 빠름(-277.36초)**. 테스트 후 gRPC·ComfyUI 서버 모두 종료.

## 비교

| 항목 | 기본 ComfyUI + SDXL(MPS) | ComfyUI + Draw Things 확장(로컬) |
|---|---|---|
| 실행 경로 | ComfyUI KSampler → PyTorch MPS | ComfyUI DrawThingsSampler → gRPC localhost:7859 → gRPCServerCLI-macOS 26.1128.0 |
| 설정 | 1024×1024, 20스텝, cfg 7.0, sampler `euler`, scheduler `normal`, seed 20261217 | 1024×1024, 20스텝, cfg 7.0, sampler `Euler A`(서버 로그 Euler Ancestral), seed 20261217, seed_mode ScaleAlike |
| 실행 시간 | `Prompt executed in 427.64 seconds`(427,633 ms) | `Prompt executed in 150.28 seconds`(150,278 ms), 벽시계 151,081 ms |
| 출력 | `~/ComfyUI/output/sdxl_smoke_2026-12-17_00001_.png` 1,057,732 B, md5 `aff89b8c233bf8565ce49c75e994b601` | `~/ComfyUI/output/sdxl_drawthings_2026-12-17_00001_.png` 1,235,835 B, 1024×1024, md5 `18f2f568fb06d0f3f61f48fc684679af` |
| 스왑 | 기동 전 6,055.75M → 완료 직후 12,588.88M / total 14,336M | 샘플 74회(약 2초 간격) 동안 total 9,216M·used 8,076.62M 고정(증가 없음). 측정 전 시스템 스왑 상태를 포함한 값 |
| 프로세스 RSS 최대 | 서버 유휴 506,368 KB, 생성 중 피크 미측정 | ComfyUI 596,640 KB + gRPCServerCLI 573,520 KB(`ps` RSS 기준, 통합 GPU 메모리 일부 미포함) |
| 프롬프트 | 동일 | 동일(positive/negative 동일 문장) |
| 육안 | 빨간 사과·나무 테이블 확인 | 빨간 사과·나무 테이블 확인(정상 출력) |

- 주의: 두 경로의 sampler가 완전히 같지 않다(기본은 `euler`/`normal`, Draw Things 확장은 목록에 plain Euler가 없어 `Euler A`=Euler Ancestral 사용). 해상도·스텝·cfg·seed·프롬프트는 동일. 순수 커널 비교보다 실제 사용 경로의 체감 비교다.
- 첫 실행 150.28초에는 모델 로드가 포함됨. warm 재실행·양자화 모델·SDXL Turbo/Lightning·다른 프롬프트·발열은 미측정.

## 설치·변경 사항 (2026-12-17)

| 항목 | 내용 |
|---|---|
| 확장 | `drawthingsai/draw-things-comfyui` main commit `0333a152838acaa33cf12d419d6c754da8c237b2`(v1.15.3, GPL-3.0)을 `~/ComfyUI/custom_nodes/draw-things-comfyui`에 `git clone --depth 1`(원본 무수정). ComfyUI 로그 2.2초 로드, 오류 0 |
| Python 의존 | ComfyUI `.venv`에 uv로 `flatbuffers 26.12.11`·`fpzip 1.2.5`·`grpcio 1.86.1`·`protobuf 7.37.0` 추가 설치(requirements.txt의 기존 torch/numpy 등은 유지) |
| Draw Things 바이너리 | `draw-things-community` release `v26.1128.0`(2026-11-28) 자산 `gRPCServerCLI-macOS` 279,464,064 B·`draw-things-cli` 294,499,360 B(초기 임시 경로에 다운로드 후 채택 시 `~/DrawThings/bin`으로 이동, 앱 미설치) |
| 모델 | 기존 ComfyUI `sd_xl_base_1.0.safetensors`를 `draw-things-cli models import --models-dir …/models`로 변환 → `sd_xl_base_1.0_f16.ckpt`(4.8G). 동반 파일 자동 다운로드 `open_clip_vit_bigg14_f16.ckpt` 1.3G·`clip_vit_l14_f16.ckpt` 235M·`sdxl_vae_v1.0_f16.ckpt` 160M. models 총 6.5G, 채택 후 `~/DrawThings/models`에 영구 보관(전체 `~/DrawThings` 7.0G) |
| 서버 | `gRPCServerCLI-macOS <models> --no-response-compression --model-browser`(기본 TLS, 포트 7859), `cd ~/ComfyUI && .venv/bin/python main.py --port 8188`. 테스트 후 두 프로세스 모두 종료, 8188 응답 없음 확인 |
| 클라우드·유료 | 사용 안 함. 계정·로그인·DT+ 구독·Bridge Mode·Cloud Compute 미사용, OpenCode 이미지 모델 미사용 |

## 실행 그래프·검증

- Prompt: `DrawThingsPositive`·`DrawThingsNegative` → `DrawThingsSampler`(settings Basic, server localhost, port 7859, use_tls true, model `sd_xl_base_1.0_f16.ckpt`, strength 1.0, 1024×1024, steps 20, cfg 7.0, sampler Euler A, seed 20261217, batch_size 1) → `SaveImage` prefix `sdxl_drawthings_2026-12-17`.
- 모델 정보는 `POST http://127.0.0.1:8188/dt_grpc/files_info`(form-urlencoded, use_tls=true)로 조회: `{file:"sd_xl_base_1.0_f16.ckpt", name:"sd_xl_base_1.0", version:"sdxl_base_v0.9", …}`. ComfyUI `/object_info/DrawThingsSampler`의 required 기본값을 채워 API prompt 구성.
- prompt_id `6354bc50-726e-4755-ac20-0690bb513ab7`; `/history` completed true·status_str success; messages execution_start 1797496224205 → execution_success 1797496374483(150,278 ms). ComfyUI 로그 `Prompt executed in 150.28 seconds`; gRPC 로그 `Image processed, model:sd_xl_base_1.0_f16.ckpt, seed:20261217, size:1024x1024, steps:20, sampler:Euler Ancestral`.
- `/view` 사본 md5와 ComfyUI 출력 파일 md5 동일 `18f2f568fb06d0f3f61f48fc684679af`, `sips` 1024×1024, 육안 확인.
- 로그·결과 JSON: `…/T/opencode/draw-things-spike/work/{comfyui.log,grpc-server.log,result-drawthings.json}`. 임시 폴더는 OS가 정리할 수 있음. 확장은 `~/ComfyUI/custom_nodes`, 의존 패키지는 ComfyUI `.venv`에 남음. 모델·바이너리 영구 보관 여부는 사용자 결정.

## 판단·다음

- 성능·쾌적 관문 통과(1장 기준): 150.28초, 기준선 대비 2.85×, 실행 중 스왑 증가 없음(관찰 범위). 다만 2분 30초는 여전히 즉시 생성은 아니며 반복 작업이면 warm 시간·가속 모델(Lightning/Turbo)·양자화 모델을 추가 측정할 가치가 있음.
- **채택 확정(2026-12-17 사용자 승인)**: 로컬 이미지 생성 기본 경로를 `ComfyUI + Draw Things 확장(gRPC)`으로, 기본 MPS 경로는 폴백으로 둔다. OpenCode 이미지 모델·Cloud/DT+는 쓰지 않는다. hwaro 파이프라인은 변함없이 별도.


## 채택·영구 경로 (2026-12-17 사용자 승인)

- **결정**: 사용자 "응 그렇게 채택하고 계속 쓰자"에 따라 `ComfyUI + Draw Things 확장(gRPC)`을 로컬 이미지 생성 기본 백엔드로 채택. 기본 ComfyUI MPS 경로는 폴백. OpenCode 이미지 모델·Cloud Compute·Bridge Mode·DT+는 사용하지 않음.
- **영구 경로**: `~/DrawThings/`(7.0G) — `bin/{gRPCServerCLI-macOS,draw-things-cli}`(v26.1128.0), `models/{sd_xl_base_1.0_f16.ckpt,open_clip_vit_bigg14_f16.ckpt,clip_vit_l14_f16.ckpt,sdxl_vae_v1.0_f16.ckpt,custom.json}`(6.5G), `logs/`. 최초 스파이크의 임시 폴더 `…/T/opencode/draw-things-spike`에서 `bin`·`models`를 이동했고 기존 로그·작업 파일은 임시 `work/`에 남아 있음.
- **실행 명령**:
  ```sh
  ~/DrawThings/bin/gRPCServerCLI-macOS ~/DrawThings/models --no-response-compression --model-browser
  cd ~/ComfyUI && .venv/bin/python main.py --port 8188
  ```
  두 서버 모두 로컬 `127.0.0.1`(gRPC 7859 TLS, ComfyUI 8188 HTTP)이며 작업 후 종료한다. ComfyUI 그래프의 `DrawThingsSampler`는 `server=localhost`, `port=7859`, `use_tls=true`, 모델 `sd_xl_base_1.0_f16.ckpt`를 쓴다.
- **영구 경로 재검증(2026-12-17)**: 이동 후 새로 기동(PID gRPC 43429·ComfyUI 43430)해 `/dt_grpc/files_info`에서 `sd_xl_base_1.0_f16.ckpt` 조회 및 동일 프롬프트·설정으로 1장 생성 → `Prompt executed in 145.16 seconds`(`execution_start`→`success` 145,153 ms, 벽시계 147,091 ms), 출력 `~/ComfyUI/output/sdxl_drawthings_adopted_2026-12-17_00001_.png` 1,235,843 B·1024×1024·md5 `857decfb60ab5f02385c1f79ac9d82d9`·육안 확인, 샘플 72회 스왑 used 8,068.62M 고정(증가 없음), RSS 최대 ComfyUI 576,672 KB+gRPC 490,272 KB. 두 서버 종료·8188 응답 없음 확인. 로그·결과: `~/DrawThings/logs/{grpc-server.log,comfyui.log,adopted-check.json,adopted-check.png}`.

관련: [기본 SDXL 스모크](comfyui-sdxl-smoke-2026-12-17.md) · [M1 도구 조합 조사](../research/m1-toolchain-fit-2026-12-17.md)
