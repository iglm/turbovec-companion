[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="DOI 카탈로그">
</p>

# turbovec-companion

[turbovec](https://github.com/RyanCodrai/turbovec)를 위한 집안 컴패니언: **Lucas Mateo Tabares Franco**의 카탈로그(DOI가 있는 논문 14.842편과 책 115권)에 대한 로컬 의미 검색으로, DOI 메타데이터, 주제와 언어 필터, 정확 검색 대비 recall 감사, 마찰 기록을 갖추었습니다.

깨끗한 fork는 [iglm/turbovec](https://github.com/iglm/turbovec)에 있어 업데이트를 받고 패치를 준비합니다. 이 컴패니언은 우리의 개선을 담고 있어 매일 사용됩니다.

## 검증된 파일럿 (2026-12-12)

| 측정 | 값 |
|---|---|
| 문서 | 논문 14.842편, 주제 24개 |
| 차원 / 비트 | 384 / 4-bit |
| Recall@10 vs 정확 | 0,9667 |
| 평균 지연 | 0,39 ms |
| turbovec 인덱스 | 3.473.620 바이트 |
| 등가 Float32 | 22.797.312 바이트 (6,6×) |
| 메타데이터 sidecar JSONL | 6.380.688 바이트 (gzip: 1.962.711) |
| 2-bit: recall@10 / 인덱스 | 0,8833 / 1.848.628 바이트 |

파일럿 embeddings: 결정적 ES/EN 해싱(유니그램 + 바이그램, 악센트 접기, 불용어)으로 모델도 외부 서비스도 없습니다. 재현 가능한 기준선이며, 실제 모델은 인덱스나 메타데이터를 바꾸지 않고 이를 교체할 수 있습니다.

## 흐름

```mermaid
flowchart LR
  A[카탈로그 CSV DOI] --> B[Embeddings 해싱 ES/EN]
  B --> C[IdMapIndex turbovec]
  A --> D[Sidecar JSONL id+DOI+주제]
  C --> E[검색 + allowlist 주제/언어]
  D --> E
  E --> F[DOI 있는 결과]
```

```mermaid
flowchart TD
  A[매일의 실제 사용] --> B{마찰?}
  B -- 아니오 --> A
  B -- 예 --> C[docs/FRICCIONES.md에 기록]
  C --> D[최소 재현]
  D --> E[관문: 라이선스, 중복, CONTRIBUTING]
  E --> F[먼저 issue; PR은 maintainer 초대 시에만]
```

```mermaid
flowchart LR
  A[생산자] --> B[다른 검증자]
  B --> C{이름 있는 테스트?}
  C -- 예 --> D[완료]
  C -- 아니오 --> A
```

## 규칙

| 규칙 | 어떻게 지키는가 |
|---|---|
| 테스트 없으면 완료 없음 | recall, 지연, 크기를 측정한 파일럿 |
| 생산자 ≠ 검증자 | 공개 전 독립 검토 |
| 깨끗한 fork, 살아 있는 컴패니언 | fork는 업데이트용; 컴패니언은 매일 사용용 |
| PR 전에 issue | 상류 CONTRIBUTING은 issue와 초대를 요구 |
| 파일에 비밀 없음 | 공개 DOI 메타데이터만 |
| DOI 유일, 실패는 닫힘 | 카탈로그 중복은 적재를 멈추며, 대소문자만 달라도 마찬가지(안정 id는 소문자로) |
| 인덱스는 결코 GitHub으로 | `.gitignore`가 `*.tv`, `indices/`, sidecar와 매니페스트를 막음; 저장소에는 코드만 살고 사적 코퍼스는 기계에 남음 |

저자: **Lucas Mateo Tabares Franco**. MIT 라이선스.

## 모든 곳에 멀티코퍼스 (2026-12-12)

Lucas의 명령: 모든 곳에, 항상 구현할 것. 코퍼스마다 인덱스 하나, 결코 섞지 않음:

| 코퍼스 | 프라이버시 | 문서 | Recall@10 | 지연 |
|---|---|---|---|---|
| 책(DOI 논문 + 카탈로그) | 공개 | 14.911 | 0,9333 | 0,56 ms |
| 뇌(규칙/방법론) | 사적 | 1.321 | 0,9000 | 0,26 ms |
| Río Pijao–Morro Azul 지구 | 사적 | 1.082 | 0,8000 | 0,21 ms |
| GemBridge(로컬 보고서) | 사적 | 2.631 | 0,9333 | 0,38 ms |

가드: 사적 코퍼스는 기계에만 살고(디렉터리 0700) `export_guard`가 공개를 거부함; 개인 열(이름, 문서, 전화, 이메일)은 결코 임베딩되거나 저장되지 않음; 비밀처럼 보이는 조각은 수집 시 거부됨; 중복 id는 닫혀 실패함. 사적 인덱스는 GitHub에 올라가지 않음: 여기에는 코드만 삶.

## maintainer를 기다리지 않고 적용한 상류 issues (v0.4.0)

turbovec의 열린 issues 26개를 읽고 유용한 완화책을 우리 층에 적용함(`upstream_guards.py`, 상세는 [docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)): sidecar `metadata.jsonl.gz`는 id+메타데이터만 스트리밍(실제 카탈로그에서 6.380.688 → 1.194.707 바이트), bit_width 2/4만, 약한 블록 차원 거부, 인덱스별 검색 직렬화, 제한된 청크의 adds, oversample 4×와 정확 코사인 rerank(ES 질의 5개에서 감사 recall@10 1,0). 18/18 테스트.

## 실제 embeddings + recall + 프라이버시 (v0.3.0, 2026-12-12)

실제 로컬 백엔드: `paraphrase-multilingual-MiniLM-L12-v2`(384d, fastembed를 통한 ONNX, extra `[real]`), 모델을 한 번 다운로드한 뒤 100% 로컬 추론; ES/EN 해싱은 다운로드 없는 기준선으로 남음. oversample ×4 + 정확 코사인 reranking 검색: 양자화는 사전 선택만 함.

결정적 카탈로그 표본 벤치마크(n=990, 동의어 있는 ES 질의 8개, 정확 대비 recall@10): 해싱 0,9500 → rerank로 0,9875; 실제 0,9625 → rerank로 **1,0000**, 지연 0,60 ms(질의가 이미 임베딩되어 캐시됨). 정직한 비용: 실제 모델로 문서 990개를 임베딩하는 데 이 VM(1,5 CPU)에서 ~177 s 걸림; 해시 캐시가 재구축 시 재임베딩을 피함. 희소한 표본에서 의미적 top-1은 엇갈렸음: 더 큰 라벨 평가 없이는 의미적 우월성을 선언하지 않음.

강화한 프라이버시: 사적 코퍼스는 외부 embedder를 거부(fail closed), 사적 인덱스 파일 0600 / 디렉터리 0700, 확장한 비밀 정규식(Bearer, JWT, Google, Slack, URL 속 자격증명)과 확장한 개인 열(휴대전화, WhatsApp, 소유자, 명의자, NIT/RUT)은 결코 임베딩되거나 저장되지 않음. 매니페스트는 사용한 embedder를 기록함.

## 하이브리드 해싱 + 실제 (v0.5.0, 2026-12-12)

큰 라벨 평가(논문 14.842편, ES 질의 70개)는 어떤 embedder도 모든 것에서 이기지 못함을 보였음: 실제는 주제에서 이기고(P@10 0,3958 vs 0,2625) 해싱은 개체/고유명사에서 이김(0,4174 vs 0,3739). `HybridIndex`는 같은 가중치 RRF와 쪽마다 풀 400으로 두 순위를 융합함(각 쪽은 여전히 oversample ×4와 정확 rerank를 갖춘 turbovec 4-bit):

| 시스템 | P@10 전체 | 주제 | 개체 | MRR | top-1 |
|---|---|---|---|---|---|
| 해싱만 | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| 실제만 | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **하이브리드 RRF 풀 400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| 천장 정확 RRF | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

더 깊은 풀이 도움됨(100 → 0,4729; 200 → 0,4914; 400 → 0,5043). 각 쪽도 더 깊이 사전 선택하기 때문임. 새 질의 지연: 평균 ~64 ms(실제 모델로 질의를 임베딩하는 것이 지배); 캐시된 질의는 ~4 ms. 실제 모델 embeddings 캐시는 이제 디스크에 지속될 수 있음(`disk_cache=`): 모델 정체성 검증, hash→벡터만, 0600, 카탈로그 하이브리드 재구축이 ~23 min에서 ~7 s로 떨어짐. 사적 코퍼스는 양쪽에서 외부 embedder를 계속 거부함.

---

*마무리(2026-12-13 개정): 활발하며 집안에서 유지함. 사용: 흐름과 규칙을 따를 것; 사적 코퍼스는 로컬에서만 인덱싱되고 결코 서로 섞이지 않음. 이 README에는 키, 토큰, 사적 데이터가 없음; 비밀은 저장소 밖 안전한 저장소에 삶. 저자: Lucas Mateo Tabares Franco.*

## 출처 크레딧

**RyanCodrai**와 [turbovec](https://github.com/RyanCodrai/turbovec) 기여자들에게 감사함. MIT 라이선스 프로젝트이며 이 컴패니언은 매일의 사용과 자체 개선을 기여함.

## Chase는 이 컴패니언을 안에 담음 (2026-12-15)

Lucas Mateo Tabares Franco의 가벼운 Go 에이전트 Chase는 turbovec 기술과 이 컴패니언의 개선을 하이브리드 메모리에 통합함(양자화 인덱스 4-bit/2-bit, oversample ×4 + 정확 rerank, BM25 + RRF 의미, 0 tokens). 단일 바이너리를 위해 순수 Go로 재구현함. 상세: [docs/CHASE.md](docs/CHASE.md).

<!-- donaciones-lucas-mateo -->
## 이 프로젝트 후원하기

이 프로젝트는 라이선스에 따라 무료이며 오픈 소스이고, 앞으로도 그럴 것입니다. 유용하다고 느끼고 Lucas Mateo Tabares Franco의 작업을 후원하고 싶다면 자발적으로 기부할 수 있습니다. 기부는 사용 조건이 아니며, 기능이나 지원을 구매하는 것도 아니고, 라이선스를 바꾸지도 않습니다.

- **Binance Pay ID(Binance UID):** `73300140`

<details>
<summary>암호화폐 기부</summary>

- **USDT(BEP20 / BNB Smart Chain 네트워크):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC(Bitcoin 네트워크):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX(Tron / TRC20 네트워크; 최소 입금 >0,99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

각 자산에 지정된 네트워크만 사용하세요. 다른 네트워크로 보내면 자금을 잃을 수 있습니다.
</details>
