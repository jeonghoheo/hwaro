# 검수 — Stage 10 저작 루프(컨택트시트·glTF loop/poseBlend·카메라 up·MCP/hwagent) + 정호·레나 사실감 스펙 (2026-12-15)

- 대상(delta): `stage3/src/{store,sheet,main,glb,engine,mcp}.rs`, `stage3/examples/{hwagent,mcp_stage10}.rs`, `stage3/scenes/stage10_scene.js`, `stage3/scenes/stage10_negative_scene.js`, `stage3/smoke_stage10.sh`, `stage3/Cargo.toml`(예제 등록만), `docs/design/stage10-plan.md`, `docs/design/character-anatomy-spec.md`, `docs/design/teaser-plan.md`(개정 8차), `docs/design/agent-pipeline-plan.md`(§3 항목 8·§4·§6·§7.4·§8), `AGENTS.md`, `README.md`, `stage3/README.md`.
- 구현: worker 2명(`opencode-go/deepseek-v4.1-flash`, 순차). 1차 worker는 핵심 구현+단위테스트(38 passed)까지 완료하고 스모크·문서·전체 회귀를 남긴 채 종료(실패 중간보고) → 2차 worker가 `smoke_stage10.sh`·`mcp_stage10` 검증·hwagent 실실행·전체 회귀·문서화 완료(`검증됨`). 판단·설계·정본 문서 반영·최종 검증은 메인.
- 검수자: reviewer (`opencode-go/hy4-flash`), 읽기 전용. **1차 판정 검증됨 + 지적 2건(medium 1·low 1)** → 메인이 문서 수정 → **2차 재확인 검증됨, 지적 0**.

## 결론

1. **S10-A 컨택트시트 검증됨**: `Params.contact_sheet {tiles, tile_width, cols}` 옵트인(serde default, None은 skip), `sheet.rs` 검증·선택 인덱스·최근접 이웃·치수·128MiB 메모리 상한, 데몬이 `contact_sheet.png` 생성 후 result.json/Job/MCP/`hwagent`에 노출. 비활성 잡은 파일·필드 없음. 320×240 8프레임·`tiles=4, tile_width=64, cols=2` → 128×96·536 B·md5 `b0998f860ed838ef7f7739b4f14e657a`·indices `[0,2,4,7]`, 2회 렌더 md5 일치, 타일 전 픽셀 최근접 공식 오차 0(`mcp_stage10 sheet`).
2. **S10-B glTF loop/poseBlend 검증됨**: `pose(t,anim,opts)`/`wrapTime` clamp·repeat·pingpong·구간 검증(기본 호출은 기존 인자로 비트 동일), `poseBlend` 1..=8 클립 가중 선형(TRS·morph)·최단경로 가중 nlerp 후 정규화·단일 클립은 `pose` 위임·CPU deform 1회·`check_deform_instances` 유지, 호스트 인자 검증·명시 에러. t0(`single_pose`)==t1(`single_blend`) PNG md5 `752f65e931c049a2b4f645eb699ce422`, skin_blend center `51,204,102`, morph +x/+y 이동, 음성 8종 에러 후 데몬 생존.
3. **S10-C 카메라 up 검증됨**: 기본 `[0,1,0]` 경로 산술 불변(baseline md5 불변), 유한·비영·시선 비평행 검증(view와 basis 동일 up). top-down(up=[0,0,-1]) red 우상단/green 좌하단, roll(up=[1,0,0]) red 상단/green 우측 픽셀 probe 통과.
4. **S10-D MCP/hwagent 검증됨**: `hwaro_render` width/height(1..4096)·contact_sheet 스키마·전달·echo, `hwaro_result` frames_dir/artifacts_dir/frame_pattern/png_count/contact_sheet(+exists)/js_log_lines/js_log_tail/texture_bytes, failed 잡 `ok:false`·`isError:true`·`note="job failed (terminal)"`(poll 안내 제거). `mcp_stage10 mcp` → `MCP10 OK pass=14 fail=0`; `hwagent --sheet-*` → `HAGENT OK`·copied sheet·summary check ok.
5. **정호·레나 사실감 스펙 검증됨**: 사용자 지시(인체 구조·최대한 사실적으로·머리카락·얼굴 세세함·신체 비율)를 `character-anatomy-spec.md`와 `teaser-plan.md` §3.3·§3.4에 반영. 기존 사용자 피드백(귀엽고 아름답게, 3D 돌출 주근깨 0, 정호 안경은 미스터리 순간만, 원본 사진 비공개·미사용) 유지. 실제 최종 캐릭터 제작·검증은 Stage 12 미착수임을 문서에 명시.

## reviewer 지적 및 처리 (2건 → 재확인 0건)

| # | 심각도 | 위치 | 문제 | 처리 |
|---|---|---|---|---|
| 1 | medium | `docs/design/teaser-plan.md:77,89` (관련 67·169·170행) | '작은 버튼 코'가 최종 캐릭터 목표인지 해부적 코 요구(`character-anatomy-spec.md:38`, `teaser-plan` §3.4)와 충돌 | §3 67·77·89행을 "과거 프록시 프리뷰/레거시 한정, 최종은 해부적 코(콧대·콧방울·콧구멍 비례, 구슬/버튼 스티커 금지)"로 명시, §9 프리뷰 기술 169·170행에도 "프리뷰 한정; 최종은 §3.4" 주석, `character-anatomy-spec.md:16` 금지 목록에 '구슬/버튼 코 금지' 추가 |
| 2 | low | `README.md:170`, `stage3/README.md:539-543,580-584`, `docs/design/stage10-plan.md:44,82` | 비유한 up 거부 위치를 '프렐루드'로 표기했으나 실제 호스트 숫자 검증(`num_at`/`opt_vec3`)의 `hw: up must be a finite number` | 4개 문서 모두 "호스트 숫자 검증(`num_at`/`opt_vec3`)"으로 정정(프렐루드는 `o.up`을 그대로 전달; 비배열/구성 오류만 프렐루드) |

- 2차 reviewer 재확인: `검증됨`, 두 지적 모두 의도대로 수정·신규 모순/과장/수치 오류 없음(`stage3/run/stage10_reviewer2_result.json`).

## 메인 최종 재검증 (2026-12-15)

```text
$ cd stage3 && cargo test --release
test result: ok. 38 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out

$ cd stage3 && /usr/bin/time -p bash smoke_stage10.sh
real 5.13
... MCP stdio: MCP10 OK pass=14 fail=0, root cleaned
STAGE10 SMOKE OK (exit 0)

$ cd stage3 && bash regress.sh
same kit 120 / same gltf 48 / same postfx 120 / same texlight 24
BASELINE OK (4)

$ cd stage3 && bash smoke_mcp.sh
MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1

$ cd stage3 && bash tear/run.sh --node
TEAR CONTRACT OK (7)
```

- 로그: `stage3/run/stage10_main_test.log`, `stage10_smoke_main.log`, `stage10_main_regress.log`, `stage10_main_smoke_mcp.log`, `stage10_main_tear.log`.
- 스모크 세부(메인 재실행 로그): 8프레임 320×240 2회 8/8 PNG md5 일치, `contact_sheet.png` 2회 md5 `b0998f860ed838ef7f7739b4f14e657a`·536 B, 타일 최근접 공식 오차 0, skin/morph/camera-up 픽셀 probe 통과, 비활성 잡 시트 없음, 부적합 contact_sheet 6종 `bad_params`, 음성 8종 명시 에러 후 정상 잡 `done`, hwagent `HAGENT OK`(summary sheet md5 일치), MCP `MCP10 OK pass=14 fail=0`.
- 기존 스모크 전부 통과(worker 로그 `run/stage10_smoke*.log`, 메인이 tail에서 GLTF7/8/EXT/HARD/PBR9/TEASER 4종 OK 확인): KIT·POSTFX·TEXLIGHT·MULTITEX·SCENEFINISH·GLTF·GLTFEXT·GLTFHARD·GLTF7·GLTF8·PBR9·TEASER CHARACTERS·ASSET·RIG·FREE ASSET.
- 기존 자산 md5 불변: `clay_matrioshka.glb` `325549f2a6281c01dffb3c909fc5d8b7`, `clay_test_character.glb` `17c11ec89a1d527874d5a55fb40238f0`, `free_lantern.glb` `01cad277a5d5d24dc28a7121807d7b5c`.
- `grep -c` 토큰: `smoke_stage10.sh` 외부 interpreter 0·JSON processor 0. `Cargo.lock` 변경 0, `Cargo.toml`은 예제 등록만. 엔진/문서 수정 외 기존 스모크·씬·자산·baseline·tear·tools 수정 0. `git diff --check` clean. 커밋 0. 원본 사진 미사용.
- 참고: 기존 `smoke.sh`/`smoke_gltf.sh`/`smoke_texlight.sh`가 `run/`을 비워 ignored `run/teaser_free_src/Lantern_01/` 원본과 `run/stage10_before.log`가 삭제됐다. worker가 Poly Haven files API md5와 일치하게 원본 5파일을 복원한 뒤 `smoke_teaser_free_asset.sh`를 재실행했고, 메인이 원본 디렉터리 존재와 결과물 md5 불변을 확인했다. 기준선 수치는 이전 로그/문서 값으로 남긴다.

## 미검증 / 남은 항목

- Khronos 10종 재프로브: `stage3/run/gltf_probe/samples` 캐시 부재로 이번 회차 미수행(Stage 8의 10/10은 과거 기록).
- 컨택트시트 텍스트/프레임 번호 라벨·GIF/썸네일 없음, 시트 md5는 같은 머신 2회 렌더만 게이트(다른 빌드/머신 일반화 불가), 메모리 상한 "초과"는 현 4096 치수 상한 조합에서 도달 불가(최대 정확히 128 MiB).
- 비유한 up은 호스트 숫자 검증에서 거부되며 그 이후 camera_op 문구까지의 경로는 별도 검증하지 않음.
- 최종 정호·레나 캐릭터(사실적 인체·얼굴·머리카락) 실제 메시·리그·표정·머리카락, Stage 11 클레이/툰 셰이딩·외곽선·AA, Stage 12 1080p 티저·오디오·타이틀·마감은 미착수.