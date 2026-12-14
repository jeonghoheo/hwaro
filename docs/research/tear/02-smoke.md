# 우리 손에서 실제로 돌려본 결과

환경: macOS arm64, Node 22.23.5, Bun 1.3.14. 전부 `/tmp/tear-smoke`에서 실행.

## 1. 설치 (실측)

```
npm install --save-dev @anomaly/tear      # 35초, 취약점 0
```

- npm 배포본 `0.3.0`, 저장소 HEAD는 `0.3.1` — 소폭 어긋난다.
- 네이티브 바이너리는 optional dependency로 자동 선택: `@anomaly/tear-cli-darwin-arm64`(Mach-O arm64, 7.4MB) 실재 확인.
- 의존성 최소: 외부 Rust crate 8종(serde, serde_json, sha2, tempfile, proc-macro2, quote, syn, libc). chromium·sqlite 바인딩 없음.

## 2. 스캐폴드

```
npx tear init shop
→ PASS initialized test (typescript) in /tmp/tear-smoke/shop
```

생성된 모델은 **36줄**: host 정의 + 액션 2개 + 불변식 1개.

## 3. 버그 탐지 (핵심)

```
npx tear test shop/shop.tear.ts --plant-bug
→ FAIL — 0/1 passed, 1 failed (2 steps)
   assert:total failed at step 2: expected 3, observed 4
   1. Add({"n":1}) → reply {"total":1} / state {"promised":1}
   2. Add({"n":2}) → reply {"total":4} / state {"promised":3}
   replay: tear test shop/shop.tear.ts --test shop --plant-bug --replay tpbt1_VFBCVAEB…
```

- **2스텝으로 축소**됐다. 100스텝 중 최소 반례만 남긴 것.
- 상태(`promised`)와 실제(`total`) 차이를 스텝마다 보여준다.

## 4. 재현 (실측)

```
npx tear test shop/shop.tear.ts --test shop --plant-bug --replay tpbt1_VFBCVAEB…
→ FAIL — reproduced the failure (2 steps)   exit 1
```

- 첫 시도에서 `--plant-bug`를 빼고 돌렸더니 **PASS**가 나왔다(exit 0). 재현에는 버그 조건까지 같이 넘겨야 한다. 출력에 찍히는 재현 명령을 그대로 써야 하는 이유.
- `replay` 경로도 종료코드 규약을 지킨다: 실패 1.

## 5. 고친 뒤

```
npx tear test shop/shop.tear.ts --fixed --runs 50
→ PASS — 50/50 passed, 0 failed (600 steps)   exit 0
```

## 6. 비용 실측·문서값

| 항목 | 값 | 성격 |
|---|---|---|
| 모델 1개 작성 | 36줄 | 실측 |
| `--runs` 기본 | 50 | 문서(`crates/tear-cli/src/test_format.rs:28`) |
| 1회 실행 | 약 180ms | 문서(`docs/plans/…/typescript-models.md:24`) |
| 10,000 runs | 3.41초 | 문서(`pbt-bindings.md:123`) |
| 종료코드 | 0 pass / 1 fail / 2 bounded / 3 usage | 0·1만 실측, 2·3 미검증 |

## 미검증

- Rust(`tear test --host`)·Swift(`TearPBT`) 실행 경로는 이번에 돌리지 않았다.
- `--record` + `tear view` 리플레이 뷰어 미실행.
- 브라우저·Cloudflare 호스트 미실행.
- 12초 이상 장시간 모델에서의 안정성 미확인.
