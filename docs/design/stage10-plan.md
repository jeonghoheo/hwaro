# Stage 10 계획 — 씬 저작·애니메이션·산출물 완성도 (컨택트시트, glTF loop/poseBlend, 카메라 up, MCP/hwagent 표면)

작성일: 2026-12-15. 설계 후보: `docs/design/stage9-options.md` 후보 C(컨택트시트·애니메이션 저작·카메라 up·MCP 표면)를 Stage 10 파일명으로 구현한 기록이다.
기준: 신규 Rust/Python 의존성 0, 옵트인 기능만 추가해 기존 4씬 baseline md5와 기존 스모크 합격 문자열을 불변 유지, 기존 스모크/씬/자산/tear/tools 수정 0.

## 구현 범위 (4개 델리버러블 + hwagent 확장 + 회귀 게이트)

- **S10-A 컨택트시트(옵트인)**: `src/store.rs` Params/ParamsOverride/Job 확장, `src/sheet.rs` 신규, `src/main.rs` 렌더 완료 후 시트 생성·result.json/Job 기록.
- **S10-B glTF 애니메이션 저작**: `src/glb.rs` `ClipRef`·`Scene::pose_blend`·`AnimData::validate_clips`과 pose 샘플/조립 공유, `src/engine.rs` 프렐루드 `wrapTime`·`pose(t, anim, opts)`·`poseBlend(clips)` 및 호스트 op `__hw.gltfPoseBlend`.
- **S10-C 카메라 up**: `src/engine.rs` 프렐루드 `hw.kit.camera`가 `opts.up`을 전달하고 `camera_op`가 유한·비영·시선 비평행 검증 후 view/basis에 동일 up 적용(기본 `[0,1,0]` 경로 산술 불변).
- **S10-D MCP 저작·결과·오류 표면**: `src/mcp.rs` `hwaro_render` width/height/contact_sheet 스키마·전달·응답 에코, `hwaro_result` frames_dir/artifacts_dir/frame_pattern/png_count/contact_sheet(+exists)/js_log_lines/js_log_tail/texture_bytes, failed 잡 `ok:false`·`isError:true`·`note="job failed (terminal)"`(poll 안내 제거).
- **hwagent 확장**: `examples/hwagent.rs` `--sheet-tiles/--sheet-tile-width/--sheet-cols` 요청·copied `contact_sheet.png`·summary contact_sheet 객체·check `contact_sheet`, 범용 `FRAME` 로그 인식, `--expect-same A,B`(의도적 동일 프레임 쌍), `--min-nonbg-pct P`(장면별 비배경 샘플 임계).
- **검증 도구**: `examples/mcp_stage10.rs`(Rust, 외부 인터프리터 불필요) subcommand `sheet`(타일 픽셀 최근접 공식 ±0 대조 + result.json 메타), `pixel`(PNG 단일 픽셀 색 검증), `mcp`(실제 `hwarod mcp` stdio JSON-RPC E2E).
- **씬/스모크**: `scenes/stage10_scene.js`(8프레임 검증 씬), `scenes/stage10_negative_scene.js`(seed로 음성 케이스 선택), `smoke_stage10.sh`(외부 해석기/JSON 프로세서 토큰 0, 자기 `run/stage10_*`·`artifacts/stage10*` 네임스페이스만).
- **회귀 게이트**: `cargo test --release`, `regress.sh`, `smoke_mcp.sh`, `smoke_stage10.sh`, `tear/run.sh --node`, 기존 스모크 전부.

## 실제 API와 의미론

### S10-A 컨택트시트

- `Params.contact_sheet: Option<ContactSheetCfg>` (serde default, 없으면 비활성). `ContactSheetCfg { tiles: u32 (기본 12), tile_width: u32 (기본 160), cols: Option<u32> }`; ParamsOverride는 `contact_sheet`가 있으면 세션 값 전체를 교체한다. Job에는 `contact_sheet: Option<String>`(생성된 경로)를 serde default로 추가.
- 검증(`Params::validate` → `sheet::validate_cfg`, 모든 오류는 `"contact sheet: "` 접두사 + `bad_params`):
  - `tiles` 1..=32, `tile_width` 16..=512, `cols`(있으면) 1..=8.
  - 프레임/프레임 치수 0 거부.
  - 시트 치수가 가로/세로 각각 4096 이하.
  - 메모리 상한 `MAX_SHEET_MEM_BYTES = 128 MiB`: `memory_estimate = sheet_w*sheet_h*4 + frame_w*frame_h*4` ≤ 상한. (현재 width/height≤4096·시트≤4096 상한 조합에서는 최대 추정치가 정확히 128 MiB라 "초과"는 도달 불가; 단위 테스트가 상한 경계를 고정하고, 스모크는 다른 6종 거부를 검증한다.)
- 선택/배치(결정적): `T = min(tiles, frames)`, `idx_k = floor(k*(frames-1)/(T-1))` (`T==1`이면 `[0]`). `cols = cfg.cols` 또는 `min(T, ceil(sqrt(T)))`, `rows = ceil(T/cols)`. `tile_height = max(1, floor((tile_width*frame_h + frame_w/2)/frame_w))`(반올림 half-up, 프레임 종횡비 보존). 시트 크기 `cols*tile_width x rows*tile_height`.
- 픽셀: 최근접 이웃 `src_x = min(frame_w-1, floor(x*frame_w/tile_width))`, `src_y = min(frame_h-1, floor(y*frame_h/tile_height))`, 행우선 타일, 배경 `[16,16,16,255]`, 텍스트/번호 라벨 없음.
- 산출: 선택 프레임 PNG를 순차 디코드해 `artifacts/<job>/contact_sheet.png` 생성(엔진 `encode_png` 재사용). `result.json`에 항상 `frame_pattern:"frame_%04d.png"`, 옵트인 잡만 `contact_sheet:{path,bytes,width,height,tiles,cols,rows,tile_width,tile_height,frame_indices,ms}`. 비활성 잡은 파일/필드 모두 없음.

### S10-B glTF loop/구간·poseBlend

- JS: `gltf.wrapTime(animation, time, opts)`와 `gltf.pose(time, animation, opts)`; `opts = {loop: "clamp"|"repeat"|"pingpong", start, end}`(기본 loop clamp, start 0, end=클립 duration). `time` 유한, `0 <= start < end <= duration` 검증, 위반 시 `hw: gltf pose range must satisfy 0 <= start < end <= duration ...`, 잘못된 loop는 `hw: gltf pose loop must be clamp, repeat or pingpong (got ...)`.
  - clamp: `clamp(time, start, end)`.
  - repeat: `u=time-start; u=u-floor(u/len)*len; start+u`.
  - pingpong: `period=2*len; p=u-floor(u/period)*period; p<=len ? start+p : start+(period-p)`.
  - `opts`가 없는 기존 `pose(time, animation)`는 기존과 같은 인자로 `__hw.gltfPose(handle,time,animation)`를 호출해 비트 동일. 정적 glb는 기존처럼 무시(pose) / poseBlend는 명시적 에러.
- `gltf.poseBlend(clips)` → `__hw.gltfPoseBlend(handle, clips)`: 클립 1..=8, 각 `{animation: 인덱스|이름|생략(0), time: 유한 초, weight: 유한 >=0}`. 합 >0 유한 검증. 위반 메시지: `hw: gltfPoseBlend needs 1..=8 clips (got N)`, `... clip i weight must be a finite number >= 0`, `hw: pose_blend clips need a positive finite weight sum (got ...)`.
  - 샘플링: 클립별 채널 샘플 후 가중치 합으로 정규화. translation/scale/morph weights는 가중 선형 평균; rotation은 첫 비영 가중치 클립 기준 최단경로 부호 정렬 후 클립 순서대로 가중 nlerp 후 정규화. 정규화 가중치 합 1. 단일 클립은 기존 `pose`에 위임해 비트 동일.
  - CPU deform는 기존 `apply_gltf_deform` 1회만 적용, `check_deform_instances` 한계 유지.

### S10-C 카메라 up

- `hw.kit.camera({fov, near, far, pos, lookAt, up})`: `up` 생략 시 `[0,1,0]`. 비배열/구성 오류는 프렐루드에서, 비유한 성분은 호스트 숫자 검증(`num_at`/`opt_vec3`)에서 `hw: up must be a finite number`로 거부; 호스트는 영벡터(`hw: kit.camera up must be a finite non-zero vector`)와 시선 평행(`hw: kit.camera up must not be parallel to the view direction`, `|fwd×up|^2 < 1e-8`)을 명시적 에러로 거부. 통과 시 `m4_look_at(pos, lookAt, up)`와 `right/up` basis 모두 같은 up을 사용한다. 기본 `[0,1,0]` 경로는 산술 순서 유지로 baseline md5 불변.

### S10-D MCP 표면과 hwagent 확장

- `hwaro_render` 입력 스키마: `width`/`height` 정수 1..=4096, `contact_sheet` 객체(`additionalProperties:false`; tiles 1..=32, tile_width 16..=512, cols 1..=8). 응답에 width/height/contact_sheet 에코. script 설명은 `hw.kit.*`, `pose(time, animation, opts)`, `wrapTime`, `poseBlend`, `hw.renderFramePng`, `hw.frames()`를 안내하고 initialize instructions도 갱신.
- `hwaro_result`: 성공 시 `frames_dir`/`artifacts_dir`/`frame_pattern`/`png_count`/`contact_sheet`(result.json의 객체 + exists)/`js_log_lines`/`js_log_tail`(마지막 20줄)/`texture_bytes` 포함. failed 잡은 `ok:false`, `isError:true`, `status:"failed"`, `frames_done/frames_total`, `error`, `note:"job failed (terminal)"`(poll 문구 없음) 반환. `tools_call`은 payload.ok==false도 isError=true.
- `hwagent run-scene`: 기존 플래그에 더해 `--sheet-tiles N --sheet-tile-width W --sheet-cols C`(하나라도 있으면 `contact_sheet` 요청, 생략 필드는 12/160), `--expect-same A,B`(지정 쌍은 md5 동일해야 하고 다른 프레임은 유일), `--min-nonbg-pct P`(기본 미지정=기존 1/3 규칙, 지정 시 샘플 `n*100 > total*P`), `FRAME` 로그는 두 번째 토큰이 FRAME인 줄을 셈. 시트 활성 시 `contact_sheet.png`를 out으로 복사하고 summary.json에 contact_sheet{path,bytes,width,height,md5,cols,rows,tiles,frame_indices}와 check `contact_sheet`를 기록.
- `mcp_stage10`: `mcp <hwarod> <root>`, `sheet <sheet> <artifacts_dir> <frames> <tiles> <tile_width> <cols|auto>`, `pixel <png> <x> <y> <r> <g> <b> [tol]`.

## 실행 검증 (2026-12-15, Apple M1, Metal, 이 작업 트리)

모든 로그는 `stage3/run/stage10_*.log`. 실행 명령과 핵심 출력:

- `cd stage3 && cargo build --release --bins --examples` → exit 0 (`run/stage10_cargo_build.log`).
- `cargo test --release` → exit 0, `test result: ok. 38 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out`.
- `bash smoke_stage10.sh` → exit 0, 마지막 줄 `STAGE10 SMOKE OK`.
  - 320x240 8프레임 2회 렌더: 8/8 PNG md5 일치, `contact_sheet.png` md5 `b0998f860ed838ef7f7739b4f14e657a` / 536 B 일치. 시트 `width=128 height=96 tiles=4 cols=2 rows=2 tile_width=64 tile_height=48 frame_indices=[0, 2, 4, 7]`; `mcp_stage10 sheet`가 선택 프레임 대비 전 타일 픽셀 최근접 공식 오차 0 확인.
  - t=0(`single_pose`)과 t=1(`single_blend`) PNG md5 동일: `752f65e931c049a2b4f645eb699ce422`. 8프레임 md5: t0/t1 `752f65e9...`, t2 `fc154961...`, t3 `5faf73c4...`, t4 `88e06f2c...`, t5 `619e3cd2...`, t6 `d56c4b08...`, t7 `967f2c65...` (전체는 `artifacts/stage10_hwagent/summary.json`).
  - 씬 로그: `S10 WRAP repeat=0.650000 pingpong=0.350000 clamp_hi=0.800000 clamp_lo=0.200000 repeat_default=0.300000`; `S10 WRAP_POSE repeat_x=0.300000 repeat_ref=0.300000 match=true pingpong_x=-0.300000 pingpong_ref=-0.300000 match=true`; `S10 BLEND_TRS pos=0.000000,0.000000,0.000000 rot=0.000000,0.000000,0.246542 scale=1.083333`; `S10 FRAME` 8줄(8 probe 이름 모두 존재).
  - 픽셀(`mcp_stage10 pixel`): t3 skin_blend center (160,120)=`51,204,102`, corner 배경 `8,10,15`. t4 morph_blend: center `51,204,102`, (116,120) 배경·(216,120) 초록·(160,64) 초록·(160,160) 배경으로 +x/+y(화면 right/up) 0.2 이동 확인. t5 topdown(up=[0,0,-1]): red(238,40)=`229,51,51` 우상단, green(80,198)=`51,229,51` 좌하단, 반대 사분면 배경. t6 roll(up=[1,0,0]): red(159,53) 상단, green(225,119) 우측, 배경 확인.
  - 컨택트시트 비활성 잡: `contact_sheet.png` 미생성, result.json에 `contact_sheet` 없음.
  - 부적합 contact_sheet 6종(`tiles=0`, `tiles=33`, `tile_width=8`, `tile_width=513`, `cols=9`, 시트 치수 `512x4916 > 4096`) 모두 `bad_params` + `contact sheet: ...`로 거부, 이후 ping 성공.
  - 음성 8종(seed 1..8): 9클립, 음수 weight, 합 0, `start=0.8/end=0.2`, loop `bounce`, up 평행, up 영벡터, up NaN → 각각 job `status:"failed"`와 명시적 오류 메시지(`gltfPoseBlend needs 1..=8 clips`, `weight must be a finite number >= 0`, `positive finite weight sum`, `pose range must satisfy 0 <= start < end <= duration`, `pose loop must be clamp, repeat or pingpong`, `kit.camera up must not be parallel to the view direction`, `kit.camera up must be a finite non-zero vector`, `up must be a finite number`), 이후 정상 잡 `done`.
  - hwagent(기존 데몬 소켓, `--scene scenes/stage10_scene.js --out artifacts/stage10_hwagent --run-root <daemon root> --width 320 --height 240 --frames 8 --fps 24 --seed 20261010 --runs 2 --sheet-tiles 4 --sheet-tile-width 64 --sheet-cols 2 --min-nonbg-pct 3 --expect-same 0,1`): `HAGENT OK`, copied `contact_sheet.png` 128x96 536 B md5 `b0998f860ed838ef7f7739b4f14e657a`, summary contact_sheet 객체/치수/md5 및 check `contact_sheet` ok, 8/8 결정론·7 유일 md5(의도 쌍 0,1).
  - MCP stdio: `mcp_stage10 mcp target/release/hwarod run/stage10_mcp_root` → `MCP10 OK pass=14 fail=0`(initialize schema/설명, render echo, result.json/contact_sheet, hwaro_result 필드, failed 잡 isError/note, 데몬 생존) 및 root 정리.
- `bash regress.sh` → `BASELINE OK (4)` (4씬 모두 `same`, PNG md5 불변).
- `bash smoke_mcp.sh` → `MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1`.
- `bash tear/run.sh --node` → `TEAR CONTRACT OK (7)`.
- 기존 스모크 전부 exit 0: `KIT SMOKE OK`, `POSTFX SMOKE OK`, `TEXLIGHT SMOKE OK`, `MULTITEX SMOKE OK`, `SCENEFINISH SMOKE OK`, `GLTF SMOKE OK`, `GLTFEXT SMOKE OK`, `GLTFHARD SMOKE OK`, `GLTF7 SMOKE OK`, `GLTF8 SMOKE OK`, `PBR9 SMOKE OK`, `TEASER CHARACTERS OK`, `TEASER ASSET OK`, `TEASER RIG OK`, `TEASER FREE ASSET OK`. (각 로그 `run/stage10_smoke*.log`; `smoke.sh`/`smoke_texlight.sh`/`smoke_gltf.sh`는 자신이 `run/`을 비우므로 출력을 밖에 받아 실행 후 `run/stage10_*.log`로 복사했다. `smoke_teaser_free_asset.sh`는 `smoke.sh`가 지운 ignored `run/teaser_free_src/Lantern_01/` 원본 5파일을 Poly Haven files API에서 md5 일치(gltf `61fbf9f6...`, bin `857a8687...`, jpg 3종 API md5 일치)로 복원한 뒤 실행했고, `assets/teaser/free_lantern.glb` md5 `01cad277a5d5d24dc28a7121807d7b5c` 불변.)
- `git diff --check` 출력 없음; `Cargo.lock` 변경 0; `Cargo.toml`은 예제 등록(`hwagent`, `mcp_stage10`)만.
- `smoke_stage10.sh` 외부 해석기/JSON 프로세서 토큰 검사 각 0.

## 미검증 / 한계

- Khronos 10종 프로브는 이번 회차에서 재실행하지 않았다: `stage3/run/gltf_probe/samples` 캐시가 없다(이전 스모크의 `run` 정리로 소실). Stage 8의 10/10 기록은 과거 값으로만 남고 본 명령 출력으로 재확인하지 않음.
- 컨택트시트 텍스트/프레임 번호 라벨 없음(폰트·래스터라이저 의존 회피), GIF/썸네일 없음, MP4 외 신규 미디어 포맷 없음.
- 컨택트시트 PNG md5는 png crate 버전/압축 기본값과 머신에 종속: 2회 렌더 md5 일치만 게이트하고 baseline manifest에 넣지 않는다(다른 빌드/머신 md5 일반화 불가).
- 메모리 상한 "초과" 거부는 현재 dims 상한 조합에서 도달 불가(최대 추정=정확히 128 MiB). 상한 코드·단위 테스트는 존재하지만 스모크의 실제 거부 케이스는 6종(범위/치수)이다.
- 음성 "비유한 up"은 호스트 숫자 검증(`num_at`/`opt_vec3`)에서 `hw: up must be a finite number`로 거부된다(프렐루드는 `o.up`을 그대로 전달, camera_op의 `kit.camera up ...` 문구 이전 단계). 비유한 호스트 도달 경로는 이 스모크에서 별도로 검증하지 않았다.
- hwagent는 `--run-root`가 데몬 root와 같아야 기존 산출물 경로를 읽는다(현재 스모크는 기존 데몬 root를 그대로 전달). 장면별로 의도적 동일 프레임/비배경 임계는 `--expect-same`/`--min-nonbg-pct`로 명시해야 한다.
- 다른 머신/다른 ffmpeg/빌드의 MP4 md5, `run/stage10_before.log`(스모크 실행 중 `run` 정리로 삭제됨 — 기준선 수치는 이전 기록: cargo test 29, BASELINE OK (4), smoke_mcp md5 `aad847a8...`/78573B)는 본 실행에서 재생성하지 않았다.
