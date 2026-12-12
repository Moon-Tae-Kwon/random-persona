# random-persona

[English](README.md)

**새 AI 세션마다 무작위로 뽑힌 가상 인물 한 명 — 이미 떠올리고 있던 사람들 쪽으로 사고가 좁아지지 않게.**

팀도, 팀을 위해 일하는 AI 에이전트도 늘 같은 몇 명의 사용자를 상상하며 만듭니다. `random-persona` 는
**분류 66개 · 선택지 5,269개**(나이·국가·직업·성장 환경·습관·제약·가치관 …)의 사전에서 사람을 무작위로 뽑아
에이전트에게 *렌즈*로 건넵니다. 연기할 역할이 아니라, 계획·설계·문구를 비춰 보는 관점입니다. 모델은 부르지 않습니다.

- **Claude Code 플러그인**: 새 세션이 시작될 때마다 새 페르소나 주입, `/persona`, `/persona 8`, `/persona-panel <주제>`
- **MCP 서버**: 같은 엔진을 어떤 에이전트에서든 도구로
- **CLI · 라이브러리**: 파이썬(표준 라이브러리만, 3.9+)과 자바스크립트(Node 18+, 의존 패키지 없음) — 같은 seed 면 같은 사람
- **패널 모드**: 여러 페르소나가 한 주제를 토론하고, 이견을 평균 내어 지우지 않고 남깁니다

```console
$ random-persona lens --seed 42 --locale ko
# 랜덤 페르소나 렌즈  (seed 42 · 사전 버전 0.2.0)

가상 인물 한 명이 이번 세션에 무작위로 뽑혔다. 목적은 사고가 좁아지는 것을 막는 것이다. 연기할 역할이 아니라 참고할 관점이다.

## 페르소나  [p_3ef3790796c2d0d9]
- 나이: 55세
- 국가·지역: 남아프리카공화국
- 가구 구성: 3세대 동거 가구
...
```

> 페르소나는 무작위 조합입니다. 실제 인구 분포를 모사하지 **않고**, 설문 자료가 **아니며**, 실존 인물을 재현하지 않습니다.

## 설치

### Claude Code 플러그인

```
/plugin install random-persona --marketplace Moon-Tae-Kwon/random-persona
```

예전 버전의 Claude Code 에서는 `/plugin marketplace add Moon-Tae-Kwon/random-persona` 다음 `/plugin install random-persona@random-persona`.
PATH 에 `python3`(3.9 이상)만 있으면 됩니다. 따로 설치되는 것은 없습니다.

| | |
|---|---|
| **세션 시작** | 새 세션마다 새로 뽑은 페르소나 렌즈 한 명이 맥락에 들어갑니다. 세션을 이어 가거나 압축해도 같은 페르소나가 유지되고, `/clear` 하면 새로 뽑습니다. |
| `/persona` | 다시 뽑기. `/persona 8` 은 8명, `/persona 3 full ko` 는 전체 속성을 한국어로, `/persona seed 42` 는 같은 사람 다시. 진행 중인 작업이 있으면 바로 그 작업에 렌즈를 적용합니다. |
| `/persona-panel <주제>` | 패널 토론: 페르소나마다 하위 에이전트가 따로 의견을 내고 → 서로 답하고 → 합의·남은 이견·사각지대·바꿀 것을 종합합니다. `/persona-panel 7 <주제>` 는 7명. |
| `persona-panelist` 에이전트 | 뽑힌 한 사람으로서 말하는 하위 에이전트 |
| `random-persona` 스킬 | 에이전트가 언제·어떻게 페르소나를 뽑을지 스스로 판단하게 하는 안내 |
| MCP 도구 | `draw_persona`, `persona_panel`, `list_dimensions` |

설정은 환경 변수입니다(모두 선택).

| 변수 | 기본값 | 뜻 |
|---|---|---|
| `RANDOM_PERSONA` | 켜짐 | `off` 면 세션 시작 주입을 끕니다 |
| `RANDOM_PERSONA_COUNT` | `1` | 세션 시작 때 넣을 인원 |
| `RANDOM_PERSONA_DETAIL` | `brief` | `brief` = 프롬프트용으로 고른 속성 12~20개, `full` = 전체 속성 |
| `RANDOM_PERSONA_LOCALE` | `en`(한국어 시스템이면 `ko`) | 카드와 안내문의 언어 |
| `RANDOM_PERSONA_CATALOG` | `full` | 들어 있는 사전 이름(`full`, `starter`) 또는 직접 만든 사전의 경로 |
| `RANDOM_PERSONA_SEED` | 세션마다 새로 | 뽑기를 고정 |

### MCP 서버(어떤 에이전트든)

```json
{
  "mcpServers": {
    "random-persona": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Moon-Tae-Kwon/random-persona", "random-persona", "mcp"]
    }
  }
}
```

Claude Code 에서는 `claude mcp add random-persona -- uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona mcp`.
이미 설치했다면 명령은 `random-persona mcp` 입니다. stdio 로 MCP 를 말하고, 네트워크를 쓰지 않고, 모델을 부르지 않습니다.

| 도구 | 인자 | 돌려주는 것 |
|---|---|---|
| `draw_persona` | `count`, `format`(`lens` · `roleplay` · `text` · `json`), `detail`, `locale`, `seed`, `catalog` | 뽑은 페르소나(고른 형식으로) |
| `persona_panel` | `topic`, `count`, `detail`, `locale`, `seed`, `catalog` | 패널 토론 진행 지시문 |
| `list_dimensions` | `locale`, `catalog` | 사전에 어떤 분류가 있는지 |

### 파이썬

```console
$ pip install git+https://github.com/Moon-Tae-Kwon/random-persona
$ random-persona sample --locale ko
```

```python
from random_persona import draw, load_catalog, render_lens, render_panel

catalog = load_catalog()                      # 들어 있는 전체 사전. "starter" 나 디렉터리 경로도 됩니다
cohort = draw(catalog, count=5, locale="ko")  # seed=... 를 주면 같은 결과. 쓴 seed 는 cohort["seed"]
print(render_lens(cohort, catalog, "ko"))
print(render_panel(cohort, catalog, "가입할 때 전화번호를 받아야 할까?", "ko"))
```

### 자바스크립트

```console
$ npx github:Moon-Tae-Kwon/random-persona lens --locale ko
```

```js
import { loadCatalog, draw, renderLens } from "random-persona";
const catalog = loadCatalog();
console.log(renderLens(draw(catalog, { count: 3, locale: "ko" }), catalog, "ko"));
```

자바스크립트 엔진은 파이썬 엔진을 난수 생성기까지 그대로 옮긴 것입니다. seed 와 사전이 같으면 두 언어에서 같은 페르소나가 나옵니다(`tests/vectors/` 의 공용 기준값으로 묶어 둠).

## 명령줄

| 명령 | 하는 일 |
|---|---|
| `random-persona sample [-n N] [--json]` | 페르소나를 뽑아 모든 속성을 출력 |
| `random-persona lens [-n N] [--detail full]` | 에이전트용 렌즈로 출력 |
| `random-persona prompt` | 한 명을 역할 연기용 시스템 프롬프트로(표준 출력엔 프롬프트만, seed 는 표준 오류) |
| `random-persona panel [-n N] <주제>` | 패널을 뽑아 토론 지시문 출력 |
| `random-persona validate [--catalog DIR]` | 사전 검사 — 어느 파일의 어느 항목이 왜 틀렸는지 |
| `random-persona coverage` | 분류별 선택지 수와 노출 횟수 세기 |
| `random-persona mcp` | MCP 서버 실행 |

공통 옵션: `--seed N`(같은 seed, 같은 결과), `--locale en|ko`, `--catalog full|starter|<디렉터리>`.
종료 코드: `0` 정상 · `1` 검증 실패 또는 뽑은 결과가 사전 제약 위반 · `2` 사전이 유효하지 않아 뽑지 않음.

## 사전

10개 그룹 · 66개 분류: 인구·환경(8) · 교육(8) · 경제·직업(8) · 생활(8) · 기술·인지(8) · 가치·상황(8) · 살아온 환경(7) · 문화권·지역(5) · 직업 분류 ISCO-08(3) · 세대·디지털(3). 모든 선택지에 한국어·영어 라벨이 있습니다.

분류마다 주사위를 굴리는 것 이상을 합니다.

- **적용 규칙**으로 조합이 말이 되게 합니다(9살에게는 경력 단계가 없고, 언어는 뽑힌 국가 쪽으로 기웁니다).
- **여러 명을 뽑으면 흩어지게** 합니다 — 이미 뽑힌 사람과 국가·나이대·직업군·성장 환경이 겹치는 후보는 밀립니다.
- 과거 뽑기 기록을 주면 **덜 나온 선택지**를 더 뽑습니다.
- **차단 목록**이 실존 인물을 가리키는 필드·표현을 막습니다.
- **재현 가능**: seed + 사전 버전이 결과를 완전히 결정합니다.

내 사전을 쓰려면 `random_persona/starter_catalog`(분류 8 · 선택지 51)를 복사해 고친 뒤 `--catalog <디렉터리>`.
형식은 [docs/DICTIONARY-SCHEMA.ko.md](docs/DICTIONARY-SCHEMA.ko.md), 선택지·분류 추가 기여는 [CONTRIBUTING.ko.md](CONTRIBUTING.ko.md).

## 이것이 아닌 것

- **인구 표본이 아닙니다.** "X 나라" 페르소나는 X 나라 사람들에 대해 아무것도 말해 주지 않습니다.
- **조사가 아닙니다.** 질문과 사각지대를 찾는 데 쓰고, 그다음엔 실제 사람에게 물어보세요.
- **실존 인물이 아닙니다.** 이름도, 실제 기관도, 이력도 없습니다.

## 개발

```console
$ python3 -m pytest
$ node --test js/test/*.test.mjs
$ python3 scripts/gen_vectors.py   # 엔진·사전을 바꾼 뒤 공용 기준값 다시 만들기
```

## 라이선스

코드: [MIT](LICENSE). 사전 데이터: [CC0-1.0](LICENSE-DATA.md) — 공개 표준에서 가져온 식별자·구조는 [DATA-SOURCES.md](DATA-SOURCES.md)에 출처를 적었습니다.
