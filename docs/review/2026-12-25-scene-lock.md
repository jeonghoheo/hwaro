# stage3 S4 씬 잠금 게이트 1단계(C0~C3) 증거 — 2026-12-25

- 상태: C0~C3 실행 완료 · **C4(G1 사용자 시각 승인) 대기** · 커밋 안 함
- 잠금 대상 쌍: `stage3/assets/Box.glb` + `stage3/scenes/gltf_scene.js`
- 선택지 A 채택: Python stdlib 검증기 신규(`stage3/tools/scene_lock.py`) + 래퍼(`stage3/lock_check.sh`) · Rust·Cargo 무변경
- 신규 파일: `stage3/tools/scene_lock.py`, `stage3/lock_check.sh`, `stage3/state/scene_lock.json`(gitignore 대상 생성물), 이 문서
- 기존 추적 파일 수정 0: `git status --porcelain | grep -v '^??'` → 출력 없음
- 되돌림: 신규 파일 삭제로 되돌림(계획 §5 "문서 신규분: 삭제로 되돌림"). 변조 사본·임시 레코드 사본은 저장소 밖 시스템 임시 폴더(`/private/var/folders/.../T/scenelock.BJOaPz/`)에서만 만들었고, 삭제 명령(`rm`·`find -delete`)이 하네스 권한 거부로 실행되지 않아 그 임시 폴더에 그대로 남아 있다(저장소 밖이라 허용 범위).
- **`lock` 서브커맨드는 구현만 하고 실행하지 않았다.** `state/scene_lock.json`은 `status:"candidate"`, `g1_approval:null` 유지(G1 통과 전 잠금 금지). locked 상태는 임시 사본(T3)에만 존재했다.

## C0 — planner 인용 재대조 해소표 (7/7)

기준 파일: `stage3/src/glb.rs`(행 번호는 실제 파일 기준)

| # | 항목 | planner 인용 | 실제 확인 | 판정 |
|---|---|---|---|---|
| 1 | extensions 거부 | glb.rs 458-470 · 659-661 | glb.rs:457-472 루프(extensionsUsed/Required/extensions 검사, 468-470 Err 메시지) · glb.rs:659-663 `reject_extensions`(660 검사, 661 Err) | 일치 |
| 2 | 단일 BIN | glb.rs 474-480 | glb.rs:473-482 (외부 uri 거부 475-477, `buffers.len() > 1` 거부 479-480) | 일치 |
| 3 | JOINTS_0 4영향 | glb.rs 1172-1173 | glb.rs:1172 주석 + 1173 `fn joints4` · 1180-1183 VEC4 강제 · 1201 `elem = width * 4`(컴포넌트 4개) | 일치 |
| 4 | 조인트 128 | glb.rs 44 · 1432-1435 | glb.rs:44 `const MAX_SKIN_JOINTS: usize = 128;` · 1432-1436 검사와 Err | 일치 |
| 5 | sparse 거부 | glb.rs 1068-1069 | glb.rs:1068-1070 `if a.get("sparse").is_some()` → Err | 일치 |
| 6 | 128MiB 상한 **미구현** | 미구현 | glb.rs에 GLB 파일 크기 상한 없음. `grep -rn "MiB\|128 \* 1024\|1024 \* 1024\|..." src/*.rs` → store.rs:8 `TEXTURE_CAP_BYTES = 128 * 1024 * 1024`(텍스처 상한), sheet.rs:19 `MAX_SHEET_MEM_BYTES`(시트 메모리), engine.rs:4361 주석뿐. glb.rs 상한은 42-45행 MAX_VERTS 4M·MAX_DEPTH 32·MAX_SKIN_JOINTS 128·MAX_MORPH_TARGETS 32뿐 | 일치(미구현 확인) |
| 7 | BASELINE (4)=4씬 | regress.sh 145-148 · 319 | regress.sh:144-149 here-doc 4개 씬(kit·gltf·postfx·texlight) · 319 `echo "BASELINE OK (4)"` | 일치 |

추가 대조(planner 인용 정밀 확인, 정정 1건):

| 항목 | planner 인용 | 실제 확인 | 판정 |
|---|---|---|---|
| 카메라=Psychoscript 씬 | glb.rs:456 · gltf_scene.js:26-31 | glb.rs:456 `// glTF cameras are accepted and ignored: scene cameras come from hw.kit.camera.` · gltf_scene.js:26-30 `const cam = hw.kit.camera({ fov: 50, pos: [...], lookAt: [...] });` | 일치. 정밀 범위는 **26-30**(31행은 주석) |
| main.rs 서브커맨드 | daemon\|mcp뿐 | main.rs:56 `"daemon"` · :60 `"mcp"` · :82-94 match·usage | 일치 |
| state/ .gitignore | .gitignore됨 | stage3/.gitignore:5 `state/` · `git check-ignore -v state/scene_lock.json` → `stage3/.gitignore:5:state/` | 일치 |
| 자산 실물 | — | assets/Box.glb 1664B · sha256 `ed52f719…` · meshes 1/primitive 1(attrs NORMAL:1, POSITION:2, indices:0, material 0) · skins 없음 · materials 1("Red") | 참고 |

## 구현 요약

- `scene_lock.py` 서브커맨드: `candidate` | `lock` | `verify`. imports: argparse·hashlib·json·os·re·struct·sys (stdlib만). `subprocess|socket|urllib|os.system` 0건(단일 grep 매치는 21행 주석 문장뿐).
- 5필드 해시 정의(코드 docstring과 동일):
  - `glb.sha256` = GLB 파일 전체 바이트
  - `geometry.sha256` = mesh primitive 접근자 바이트를 정규 순서(태그·길이·바이트)로 해시: indices → POSITION → NORMAL → TEXCOORD_0 → JOINTS_0 → WEIGHTS_0 → 기타 속성 알파벳순 → morph target 배열 순서
  - `skin.sha256` = skins 정규 JSON + inverseBindMatrices 접근자 바이트
  - `material.sha256` = materials 정규 JSON
  - `initial_camera.sha256` = 씬 파일의 `hw.kit.camera( ... )` 호출 구간 원문(공백 접기)을 파일 순서로 해시, 없으면 에러
- 종료코드: 0 LOCK OK / 2 사용·입력 오류 / 3 해시 불일치 / 4 status·g1_approval 불충족. 불일치 시 stderr `FAIL <필드>.sha256: expected=<기대> observed=<관측>`.
- `lock_check.sh`: `exec python3 "$ROOT/tools/scene_lock.py" verify "$@"` — 종료코드 그대로 전파, 렌더 호출 없음.

## C1 — candidate 2회 실행 · 해시 동일 · shasum 일치

| 명령 | 종료코드 | 출력 1줄 |
|---|---|---|
| `python3 tools/scene_lock.py candidate` (1회차) | 0 | `CANDIDATE OK glb=ed52f719… geometry=50bbe4e8… skin=cb363faa… material=11e04767… initial_camera=062a39e6… status=candidate g1_approval=null record=state/scene_lock.json` |
| `python3 tools/scene_lock.py candidate` (2회차) | 0 | 위와 동일한 5해시 |
| `cmp run1.json run2.json` (임시 백업 비교) | 0 | `CANDIDATE RECORD IDENTICAL (byte-identical)` |
| `shasum -a 256 assets/Box.glb` | 0 | `ed52f7192b8311d700ac0ce80644e3852cd01537e4d62241b9acba023da3d54e  assets/Box.glb` → glb.sha256와 일치(`SHASUM MATCH`) |
| `find artifacts -newer marker \( -name '*.png' -o -name '*.mp4' \) | wc -l` | 0 | `0` (렌더 호출 0) |

5필드 해시(2회 동일):

| 필드 | 값 |
|---|---|
| glb.sha256 | `ed52f7192b8311d700ac0ce80644e3852cd01537e4d62241b9acba023da3d54e` |
| geometry.sha256 | `50bbe4e8a1e0e985e311fcf76a89aa970cf81636d7b2a44815497437d0b6f8eb` |
| skin.sha256 | `cb363faa9c9713e6ee8ceb0f8e3ecc3ecb7baea3aa5d75b6f028cedeab9b40b7` |
| material.sha256 | `11e04767403afd454696da4e7f4ac348d149f2e3487553ce6b6d68757578af3a` |
| initial_camera.sha256 | `062a39e6039860800361df5ba17f70ef0a367b047707e87fdb4de3f490f30c37` |

## C2 — 변조 입력 거부 사례 T1~T3 (모두 fail-closed, 렌더 0)

임시 폴더에서 준비한 사본만 사용. `state/scene_lock.json`은 바뀌지 않음(`cmp`로 C1 run1과 byte-identical, `"status": "candidate"`, `"g1_approval": null` 유지).

| 케이스 | 준비(임시 사본) | 명령 | 종료코드 | stderr 1줄 | 신규 PNG/MP4 |
|---|---|---|---|---|---|
| T1 GLB 1바이트 반전 | Box.glb 사본 마지막 바이트 `0x00→0xff` | `./lock_check.sh --record state/scene_lock.json --glb $TMP/Box_tampered.glb` | **3** | `FAIL glb.sha256: expected=ed52f7192b8311d700ac0ce80644e3852cd01537e4d62241b9acba023da3d54e observed=72ddd0191f4c03b4acef354991027024bbb796ce4e15448a020d1dcde7ff5340` | 0 |
| T2 레코드 해시 1자 변조 | 레코드 사본의 `geometry.sha256` 첫 글자 `5→0` | `./lock_check.sh --record $TMP/rec_t2.json` | **3** | `FAIL geometry.sha256: expected=00bbe4e8a1e0e985e311fcf76a89aa970cf81636d7b2a44815497437d0b6f8eb observed=50bbe4e8a1e0e985e311fcf76a89aa970cf81636d7b2a44815497437d0b6f8eb` | 0 |
| T3 g1_approval 없는 locked 사본 | 레코드 사본의 `status`만 `locked`, `g1_approval: null` 유지 | `./lock_check.sh --record $TMP/rec_t3.json` | **4** | `FAIL g1_approval: locked record has no approval (G1 통과 전 잠금 금지) observed=null` | 0 |

- T1의 전체 stderr(4줄): glb.sha256 불일치 · geometry.sha256 불일치(바이트 반전이 BIN 접근자에도 걸림) · `FAIL status: expected=locked observed=candidate` · `FAIL g1_approval: … observed=null`. T2의 전체 stderr(3줄): geometry.sha256 불일치 · status · g1_approval. T3의 stderr(1줄): g1_approval.
- 렌더 0 증거: `find artifacts -newer marker_c2 \( -name '*.png' -o -name '*.mp4' \) | wc -l` → `0`, 총 PNG/MP4 `1069`(C2 전후 동일).

## C3 — smoke_gltf.sh

- 스크립트 헤더(smoke_gltf.sh:2-6): clean → assets/Box.glb present → kit-only gltf scene → 48-frame MP4 → ffprobe → pixel coverage → analytic colour → 두 렌더 byte-identical(md5 per PNG) → path confinement → `GLTF SMOKE OK`. 10-11행에서 스크립트가 스스로 `ROOT`(stage3)로 `cd`한다.
- 명령: `bash smoke_gltf.sh` (cwd=`stage3`) → **rc=0**, `ok` 27건 · `FAIL` 0건 · wall 3s
- 핵심 출력:
  - `ok    pass 1: session=s1 job=j1 render done in 241ms` / `ok    pass 2: session=s2 job=j2 render done in 246ms`
  - `ok    determinism: 48/48 PNGs identical across two renders (frame_0000 md5=648be2f0c7b328f792fa5f3affe2a469)`
  - `ok    mp4 determinism: anim.mp4 md5=2d87139aee8f0bfbba1a4b878e2eb9e7 equal on pass1/pass2`
  - `== GLTF SMOKE OK`
- 부작용 1건: smoke_gltf.sh:46 `rm -rf run sessions state artifacts/gltf`가 C1의 `state/scene_lock.json`을 지운다 → 실행 전 임시 백업 후 복원. 복원본은 C1 run1과 byte-identical(`cmp` 0), sha256 `1ae5efc9fbc049bcae7649819797ddd570959bfcad602839f8bd717fec1754d1`, `status:"candidate"`·`g1_approval:null`. run/·sessions/·state/jobs.json·artifacts/gltf는 스모크가 정상 재생성(전부 gitignore 대상).

## C4 — G1 사용자 시각 판정 (대기)

- 상태: **사용자 시각 승인 대기**
- 승인일: (공란)
- 승인자: (공란)
- 승인 산출물 경로: (공란)
- TASTE: (공란) — 시각 승인 시 같은 승인자·같은 날 1줄("좋음|보통|싫음 — 이유 1구절"), 별도 파일 없음.
- 비고: 승인 전에는 `python3 tools/scene_lock.py lock --approval ...`를 실행하지 않는다(G1 통과 전 잠금 금지). 승인 기록 후 잠금 → `./lock_check.sh` → `LOCK OK` 확인, 이어서 BASELINE 칸으로 진행.

## 남은 일 (이번 범위 밖)

1. C4 사용자 시각 승인 기록 후에만 잠금(`lock`) 생성 — 승인일|승인자|산출물경로 필요.
2. L0-B 런타임 2회 md5 재실행 증거를 잠금 레코드 옆에 첨부.
3. BASELINE 칸(`regress.sh` → `BASELINE OK (4)`) 실행.
