<p align="center">
  <img src="docs/assets/banner.svg" alt="random-persona: 가끔, 낯선 사람의 시각" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> · <b>한국어</b>
</p>

<p align="center">
  <a href="https://github.com/Moon-Tae-Kwon/random-persona/releases"><img alt="release" src="https://img.shields.io/github/v/tag/Moon-Tae-Kwon/random-persona?label=release&color=3d5a80"></a>
  <a href="LICENSE"><img alt="code: MIT" src="https://img.shields.io/badge/code-MIT-3d5a80"></a>
  <a href="LICENSE-DATA.md"><img alt="data: CC0-1.0" src="https://img.shields.io/badge/data-CC0--1.0-3d5a80"></a>
  <img alt="dependencies: 0" src="https://img.shields.io/badge/dependencies-0-2a9d8f">
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-98c1d9">
  <img alt="Node 18+" src="https://img.shields.io/badge/node-18%2B-98c1d9">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-ee6c4d">
  <img alt="MCP server" src="https://img.shields.io/badge/MCP-server-ee6c4d">
</p>

**내 데이터는 한쪽으로 기울어 있습니다. 내 생각의 습관도 그렇습니다. `random-persona` 는 가끔, 낯선 사람 한 명이 내 작업을 보게 합니다.**

**분류 85개 · 선택지 5,762개**의 사전에서 무작위로 뽑힌 가상 인물 한 명이 AI 세션에 또 하나의 시각으로 함께하며,
자기 눈에 보이는 것을 말합니다. 여럿이 토론하는 것도, 역할극도 아니고, 매번 나타나지도 않습니다.

<p align="center">
  <img src="docs/assets/demo-session.svg" alt="실제 Claude Code 세션: 페르소나가 한 줄로 자기를 소개하고, 답이 이어지고, 'Persona view' 곁말이 계획을 바꾼다" width="860">
</p>

<sub>실제 세션 그대로입니다(Claude Code, seed 13). 원문은 <a href="docs/assets/transcripts">docs/assets/transcripts</a> 에 있습니다.</sub>

## 30초 설치

Claude Code 에서:

```
/plugin marketplace add Moon-Tae-Kwon/random-persona
/plugin install random-persona@random-persona
```

그다음 새 세션을 시작하거나, `/persona` 를 입력해 바로 한 명을 만납니다. PATH 에 `python3`(3.9 이상)만 있으면 되고
그 밖에 설치되는 것은 없습니다.

Claude Code 를 쓰지 않아도 같은 엔진을 [MCP 서버 · 명령줄 · 라이브러리](#어디서-쓸-수-있나)로 쓸 수 있습니다.

```console
$ uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona lens --locale ko
$ npx github:Moon-Tae-Kwon/random-persona lens --locale ko
```

## 왜 필요한가

이유는 하나이고, 단순합니다.

- **내 데이터가 기울어 있습니다.** 붙여 넣는 예시, 만나 본 사용자, 기억나는 사례는 모두 내가 이미 서 있는
  자리에서 나옵니다.
- **내 생각이 기울어 있습니다.** 나는 내가 물을 줄 아는 질문만 합니다. 에이전트도 같습니다. 내가 준 틀 안에서
  유창하게 답하고, 그 틀은 보이지 않은 채 남습니다.
- **생각하지 못한 것은 목록으로 적을 수 없습니다.** "다른 사용자도 고려해 줘"라고 하면, 이미 떠올렸던 사용자가
  돌아옵니다.

무작위 추첨에는 이 문제가 없습니다. 내가 고르지 않았을 사람을 건네줍니다. 다른 사람이 휴대폰을 대신 다뤄 주는 77세, 거실의
가족 공용 컴퓨터를 쓰는 13세, 화면이 깨진 휴대전화를 든 야간 근무자. 그런 사람 한 명이 계획을 보는 것만으로도
그 계획이 무엇을 당연하게 여겼는지 드러나는 일이 많습니다.

**같은 질문, 있을 때와 없을 때.** 두 답 모두 실제 세션의 답을 고치지 않고 옮겼습니다([원문](docs/assets/transcripts)).
질문: *"동네 공구 대여 앱을 만들고 있어. 가입 양식을 설계해 줘: 어떤 항목을 어떤 순서로 받고, 본인 확인은 어떻게 할지. 150단어 이내로."*

<table>
<tr><th width="50%">페르소나 없이</th><th width="50%">무작위 페르소나 한 명과 함께 (seed 13)</th></tr>
<tr><td valign="top">

*"본인인증(PASS 또는 카드사)으로 실명을 확인하고, 보증금·연체료용 결제 수단을 등록"*, 고가 장비에는
*"신분증 촬영을 추가"*.

자기 휴대폰을 직접 다루고 본인인증에 익숙한 사람에게는 빈틈없는 계획입니다.

</td><td valign="top">

*"이번 세션에는 가상 인물이 함께합니다: 77세, 조지아 거주, 기기를 대신 다뤄 주는 사람과 함께 쓰고, 같은 사실도
표현에 따라 다르게 받아들이는 분."*

**페르소나 시각:** *"남이 기기를 대신 다뤄 주면 신분증 촬영과 얼굴 대조에서 막히고, "결제수단 등록"은 돈이
빠져나간다는 말로 읽힙니다."* → 항목마다 왜 받는지 한 줄, "반납하면 전액 돌려받는 보증금"이라고 표기, 첫 대여 때
대면 신분증 확인을 대안으로.

</td></tr>
</table>

<details>
<summary>두 답 전문</summary>

페르소나 없이:

```text
**가입 흐름 (3단계, 뒤로 갈수록 민감한 정보)**

1. **계정 생성**: 휴대폰 번호 → SMS 인증 → 닉네임. 휴대폰 인증이 중복 가입 방지와 연락처 확보를 겸하므로, 이메일과 비밀번호는 받지 않습니다.
2. **동네 인증**: GPS로 현재 위치를 확인해 동 단위로 설정합니다. 상세 주소는 받지 않고, 거래 시 당사자끼리 공유합니다.
3. **프로필(선택)**: 사진, 한 줄 소개. 건너뛰기를 허용합니다.

여기까지만 하면 둘러보기가 가능합니다.

**본인 확인은 첫 거래 직전에**

- **빌리는 사람**: 본인인증(PASS 또는 카드사)으로 실명을 확인하고, 보증금·연체료용 결제 수단을 등록합니다.
- **빌려주는 사람**: 같은 본인인증에 정산 계좌를 등록하며, 예금주 실명이 일치해야 합니다.
- **고가 장비(예: 50만 원 이상)**: 신분증 촬영을 추가합니다.

가입 때 본인인증까지 요구하면 이탈이 크므로, 대여 의사가 생긴 시점으로 미룹니다. 주민등록번호는 저장하지 않고 인증기관의 CI 값만 보관합니다.
```

무작위 페르소나 한 명과 함께:

```text
이번 세션에는 가상 인물이 함께합니다: 77세, 조지아 거주, 기기를 대신 다뤄 주는 사람과 함께 쓰고, 같은 사실도 표현에 따라 다르게 받아들이는 분.

**가입 순서 (한 화면에 한 항목)**
1. 휴대폰 번호와 SMS 인증: 계정 생성 겸 1차 본인 확인
2. 이름·닉네임
3. 동네: 주소 검색 후 GPS로 확인
4. 약관·파손 책임 동의

여기서 가입을 끝내고 바로 둘러보게 합니다.

**본인 확인은 단계적으로**
- **둘러보기:** 전화 인증만
- **첫 대여·공구 등록:** 신분증 촬영과 보증금용 결제수단 등록
- **고가 공구:** 얼굴 대조 추가

**페르소나 시각:** 남이 기기를 대신 다뤄 주면 신분증 촬영과 얼굴 대조에서 막히고, "결제수단 등록"은 돈이 빠져나간다는 말로 읽힙니다. 그래서 세 가지를 바꿉니다.
- 항목마다 왜 받는지 한 줄을 붙입니다.
- "반납하면 전액 돌려받는 보증금"이라고 표기합니다.
- 첫 대여 때 대면 신분증 확인을 대안으로 둡니다.
```

</details>

각각 한 번 실행한 결과이지 성능 비교 실험이 아닙니다. 그리고 요점이 잘 드러나는 예를 골랐습니다. 이 질문에 페르소나
네 명을 써 봤고, 그중 계획을 가장 많이 바꾼 경우입니다. 모델의 답은 실행마다 달라지고, 세부 하나만 보태는
페르소나도 있으며, 보탤 것이 없는 페르소나는 아무 말도 하지 않습니다.

> 페르소나는 무작위 조합입니다. 실제 인구 분포를 모사하지 **않고**, 설문 데이터가 **아니며**, 실존 인물을 재현하지
> 않습니다. 페르소나는 사람에 대한 답이 아니라 질문을 떠올리게 하는 장치입니다.

## 들어 있는 것

| | |
|---|---|
| **가끔 나타나는 페르소나** | 새 세션 셋 중 하나꼴로, 새로 뽑힌 한 명이 맥락에 들어옵니다. 한 줄로 자기를 소개한 뒤, 보탤 것이 있을 때만 말합니다("페르소나 시각: ..."). |
| **`/persona`** | 지금 바로 한 명. `/persona age>=60` · `/persona today` · `/persona seed 42` · `/persona full ko` |
| **조건** | "이번엔 나보다 훨씬 나이 많은 사람": 몇 개 축만 고정하거나 빼고(`age>=60`, `generation!=gen_z`, `country!=kr`) 나머지는 우연에 맡깁니다. |
| **오늘의 페르소나** | `daily`: 같은 사전을 쓰는 사람은 오늘 모두 같은 사람을 만납니다. 팀이 같은 출발점을 갖기 좋습니다. |
| **카드** | 페르소나 한 명을 마크다운 표나 SVG 이미지로. 문서에 붙이거나 건네줄 수 있고, 카드의 seed 로 같은 사람을 다시 부릅니다. |
| **분류 85개** | 누구인지, 어떻게 사는지, 그리고 어떻게 결정하고·말하고·믿고·돈을 쓰고·화면을 읽는지. 한국어·영어. |
| **말이 되는 사람** | 서로 모순되는 조합은 규칙이 걸러 냅니다. 성향이 국가·문화권·장애·세대에 묶이지 않고, 태도가 나이로 제한되지 않게 시험이 지킵니다. |
| **재현 가능** | seed 와 사전 버전이 같으면 Python 에서도 JavaScript 에서도 같은 사람입니다. |
| **조용한 설계** | 네트워크 없음, 모델 호출 없음, 파일 쓰기 없음, 의존성 없음. [SECURITY.md](SECURITY.md) |

<p align="center">
  <img src="docs/assets/card-ko.svg" alt="페르소나 카드: seed 42 로 뽑힌 사람의 속성" width="620">
</p>

<sub>`random-persona card --seed 42 --format svg --locale ko` (이 이미지가 그 명령의 출력입니다).</sub>

## '가끔'은 설정입니다

세션마다 나오는 페르소나는 벽지가 됩니다. 기본값으로는 새 세션 셋 중 하나꼴로 나타나고, 이어 하거나 압축된
세션은 원래 상태를 유지합니다.

| `RANDOM_PERSONA_FREQUENCY` | 동작 |
|---|---|
| `1/3` (기본값) | 새 세션 셋 중 하나꼴로 페르소나가 나타남 |
| `always` | 새 세션마다 |
| `0.1` · `10%` · `1/10` | 원하는 비율 |
| `daily` | 세션마다, 하루 종일 같은 페르소나(날짜가 seed) |
| `never` · `manual` | `/persona` 를 입력할 때만 |

알아볼 수 없는 값을 넣으면 그 세션에서는 페르소나가 꺼지고 표준 오류에 그 사실을 알립니다.
통째로 끄려면 `RANDOM_PERSONA=off`. 셸 프로필에 두거나 Claude Code 의 `settings.json` 에 둡니다:

```json
{ "env": { "RANDOM_PERSONA_FREQUENCY": "1/5" } }
```

<details>
<summary>모든 설정</summary>

환경 변수이며 모두 선택입니다.

| 변수 | 기본값 | 뜻 |
|---|---|---|
| `RANDOM_PERSONA` | 켜짐 | `off` 면 세션 시작 페르소나를 완전히 끔 |
| `RANDOM_PERSONA_FREQUENCY` | `1/3` | 새 세션에 페르소나가 나타나는 빈도(위 표) |
| `RANDOM_PERSONA_COUNT` | `1` | 한 번에 나타나는 인원 |
| `RANDOM_PERSONA_DETAIL` | `brief` | `brief` = 프롬프트용으로 고른 12~20개 속성, `full` = 전체 |
| `RANDOM_PERSONA_LOCALE` | `en`(한국어 시스템이면 `ko`) | 카드와 안내문의 언어 |
| `RANDOM_PERSONA_CATALOG` | `full` | 함께 들어 있는 사전 이름(`full`, `starter`) 또는 내 사전 경로 |
| `RANDOM_PERSONA_SEED` | 세션에서 계산 | 추첨 고정 |

</details>

## 어디서 쓸 수 있나

엔진은 하나이고 들어가는 문이 여럿입니다. '가끔'이 자동이 아닌 곳에서는 도구가 동전을 던집니다. 에이전트가 대화
시작 때 `draw_persona` 를 `chance: "1/3"` 로 한 번 부르면 셋 중 한 번꼴로 페르소나를 받습니다.

| 어디서 | 방법 | '가끔' | 확인한 방법 |
|---|---|---|---|
| **Claude Code** | 플러그인(위) | 자동(세션 훅) | 실제 세션: 설치, 새 세션, `/persona`, MCP 도구 |
| **Claude Desktop** | MCP 서버: [`examples/clients/mcp.json`](examples/clients/mcp.json) | 직접 요청하거나 프로젝트 지침에 한 문장 | stdio MCP 프로토콜 시험 |
| **Cursor** | MCP 서버 + [`cursor-rule.mdc`](examples/clients/cursor-rule.mdc) | 규칙이 `chance` 로 도구를 부름 | MCP 프로토콜 시험. Cursor 안에서는 실행해 보지 않음 |
| **Codex CLI** | MCP 서버([`codex-config.toml`](examples/clients/codex-config.toml)) + [`AGENTS.md`](examples/clients/AGENTS.md) | 규칙이 `chance` 로 도구를 부름 | MCP 프로토콜 시험. Codex 안에서는 실행해 보지 않음 |
| **그 밖의 MCP 클라이언트** | `random-persona mcp`(stdio) | 시스템 프롬프트에 한 문장 | stdio MCP 프로토콜 시험 |
| **셸 · 스크립트** | `random-persona lens --chance 1/3` | 명령이 페르소나를 출력하거나 아무것도 출력하지 않음 | 시험 |
| **Python** | `from random_persona import draw` | 내 코드가 결정 | 시험(3.9, 3.11, 3.13) |
| **JavaScript** | `import { draw } from "random-persona"` | 내 코드가 결정 | 시험(Node 18, 20, 22), Python 과 같은 사람 |

자세한 내용과 복사해 쓸 파일: [examples/clients](examples/clients).

**다른 스킬·플러그인과 함께.** `random-persona` 는 맥락과 곁말 한 줄을 더할 뿐 작업 흐름을 넘겨받지 않습니다.
그래서 계획·리뷰·브레인스토밍 스킬 옆에 그대로 둘 수 있습니다. 쓸 만한 습관: 다른 스킬이 계획이나 설계를
확정하려는 순간에 `/persona` 를 먼저 입력해 낯선 사람 한 명이 보게 합니다.

<details>
<summary>MCP 서버</summary>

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

Claude Code 에서 플러그인 없이: `claude mcp add random-persona -- uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona mcp`.
서버는 stdio 로 MCP 를 말하고, 네트워크를 쓰지 않고, 모델을 호출하지 않습니다.

| 도구 | 인자 | 돌려주는 것 |
|---|---|---|
| `draw_persona` | `count`, `format`(`lens` · `roleplay` · `text` · `json`), `detail`, `locale`, `seed`, `where`, `daily`, `chance`, `catalog` | 고른 형식의 페르소나. `chance` 에 걸리지 않으면 "이번에는 페르소나 없음" |
| `list_dimensions` | `locale`, `catalog` | 사전이 다루는 분류 |

MCP 프롬프트를 보여 주는 클라이언트를 위해 `persona_lens` 프롬프트도 제공합니다.

</details>

<details>
<summary>명령줄</summary>

| 명령 | 하는 일 |
|---|---|
| `random-persona lens [--chance P] [--where C] [--daily]` | 에이전트에게 줄 '또 하나의 시각'으로 페르소나를 뽑음 |
| `random-persona card [--format md\|svg]` | 한 명을 간직하거나 나눌 카드로 |
| `random-persona sample [-n N] [--json]` | 뽑아서 모든 속성을 출력 |
| `random-persona prompt` | 한 명을 역할극 시스템 프롬프트로(프롬프트는 stdout, seed 는 stderr) |
| `random-persona options [분류]` | 분류 목록, 또는 한 분류의 선택지(`--where` 가 받는 값) |
| `random-persona validate [--catalog DIR]` | 사전 검사. 문제는 파일 · 항목 · 이유로 알려 줌 |
| `random-persona coverage` | 분류별 선택지 수와 뽑힌 횟수 |
| `random-persona mcp` | MCP 서버 실행 |

공통 옵션: `--seed N`(같은 seed, 같은 결과), `--locale en|ko`, `--catalog full|starter|<경로>`,
`--where 'age>=60'`(여러 번 가능), `--not country=kr,us`, `--daily`. 조건이 있으면 맞는 사람이 나올 때까지 다시
뽑습니다. 드문 조합은 몇 초가 걸리고, 1,000번(약 20초) 뽑아도 없으면 그만둡니다.
종료 코드: `0` 정상 · `1` 검사 실패 또는 뽑힌 페르소나가 사전 제약을 어김 · `2` 인자가 잘못됐거나 사전이 유효하지 않아 뽑지 않음.

<p align="center">
  <img src="docs/assets/demo-cli.svg" alt="random-persona lens, 조건 추첨, options 명령의 실제 출력" width="860">
</p>

에이전트가 받는 글:

```console
$ random-persona lens --seed 42 --locale ko
# 랜덤 페르소나  (seed 42 · 사전 버전 0.3.0)

가상 인물 한 명이 무작위로 뽑혀 이번 세션에 또 하나의 시각으로 함께한다. 목적: 이 작업 뒤에 있는 데이터와 생각의 습관은 한쪽으로 기울어 있다. 낯선 사람의 시각이 거기서 빠진 것을 드러낸다.

## 페르소나  [p_cda098b2c09ea65f]
- 나이: 62세
- 국가·지역: 콜롬비아
- 거주 도시: 보고타
- 교육 단계: 석사 졸업
- 고용 형태: 건강 사유로 일하지 않음
- 취미: 가구 리폼
- 사고 스타일: 사람의 마음부터 헤아리는 사고
- 가치 우선순위: 믿음직함
- 생활 목표: 동료들이 찾아와 묻는 전문가 되기
- 불편 상황: 밤길이 불안함
- 성장기 거주 환경: 대도시 외곽 주거지
- 판단 습관: 모두가 칭찬하면 오히려 수상하게 본다
- 소통 방식: 웬만한 말은 농담에 섞어서 한다
- 무엇을 믿는가: 질문에 빨리 답해 주는 쪽
- 주로 쓰는 상황: 어린아이를 무릎에 앉힌 채

## 이 페르소나가 함께하는 방식
1. 일은 평소대로 본인으로서 한다. 페르소나가 대화를 넘겨받지 않으며, 이 인물의 말투를 흉내 내지 않는다.
...
```

</details>

<details>
<summary>Python 과 JavaScript</summary>

```console
$ pip install git+https://github.com/Moon-Tae-Kwon/random-persona
```

```python
from random_persona import draw, load_catalog, render_lens, render_card_markdown

catalog = load_catalog()                              # 함께 들어 있는 전체 사전. "starter" 나 폴더 경로도 가능
cohort = draw(catalog, locale="ko")                   # 한 명. cohort["seed"] 로 같은 사람을 다시 부름
print(render_lens(cohort, catalog, "ko"))             # 에이전트에게 건넬 글

older = draw(catalog, where=["age>=65", "digital_access!=full"])   # 조건. 나머지는 우연에 맡김
print(render_card_markdown(older["personas"][0], catalog, "ko"))
```

```js
import { loadCatalog, draw, renderLens } from "random-persona";

const catalog = loadCatalog();
const cohort = draw(catalog, { locale: "ko", where: ["age>=65"] });
console.log(renderLens(cohort, catalog, "ko"));
```

JavaScript 엔진은 Python 엔진을 난수 생성기까지 그대로 옮긴 것입니다. seed 와 사전이 같으면 두 언어에서 같은
페르소나가 나옵니다. `tests/vectors/` 의 공용 기준 벡터와 무작위 seed 실시간 대조가 둘을 묶어 둡니다.

</details>

## 사전

14개 그룹 · 85개 분류: 인구·환경(8) · 교육(8) · 경제·직업(8) · 생활(8) · 기술·인지(8) · 가치·상황(8) · 살아온 환경(7) ·
문화권·지역(5) · 직업 분류 ISCO-08(3) · 세대·디지털(3) · **판단·성향(6) · 소통·협업(5) · 신뢰·돈·프라이버시(4) ·
사용 상황·삶의 국면(4)**. 굵게 표시한 네 그룹(분류 19개 · 선택지 493개)이 0.3.0 에서 새로 들어왔습니다.
모든 선택지에 한국어·영어 라벨이 있습니다.

| 새 그룹 | 분류 |
|---|---|
| 판단·성향 | 판단 습관(기준점·확증·매몰 비용·현상 유지 같은 인지 편향 성향 포함), 불확실할 때의 반응, 시간 관점, 움직이게 하는 것, 압박을 받을 때, 새것을 받아들이는 태도 |
| 소통·협업 | 소통 방식, 의견이 부딪칠 때, 함께 일하는 방식, 피드백을 받는 방식, 막혔을 때 하는 행동 |
| 신뢰·돈·프라이버시 | 무엇을 믿는가, 개인정보를 대하는 태도, 돈을 대하는 태도, 지금의 돈 걱정 |
| 사용 상황·삶의 국면 | 주로 쓰는 상황, 글·화면을 읽는 방식, 주된 분야에서의 깊이, 최근 삶의 변화 |

엔진은 분류마다 주사위를 굴리는 것 이상을 합니다.

- **서로 모순되는 조합은 뽑히지 않습니다.** 9세에게는 경력 단계가 없고, 은퇴한 사람이 막 첫 직장을 시작하지 않으며,
  기본 기능에도 도움이 필요한 사람이 비밀번호 관리 도구를 운영하지 않습니다. 이 약속은 파일
  [`tests/vectors/consistency.json`](tests/vectors/consistency.json) 로 적혀 있고 Python · JavaScript 시험이 같이 읽습니다.
- **성향은 그 사람이 누구인지에 묶이지 않습니다.** 결정하고·말하고·믿고·돈 쓰는 방식이 국가·문화권·언어·이주·장애·세대
  때문에 더 잘 뽑히거나 덜 뽑히게 하는 규칙은 만들 수 없습니다. 그런 규칙이 생기면 시험이 실패하고, 성향 라벨이
  사람 집단을 가리키는 말을 담아도 시험이 실패합니다.
- **태도는 나이로 제한하지 않습니다.** 열다섯 살도 다음 세대를 생각할 수 있고, 일흔 살도 새 도구를 가장 먼저 써 볼 수
  있습니다. 태도 분류에 남은 나이 규칙은 법·계정·결제 때문에 필요한 것뿐이고, 시험이 그 상태를 지킵니다.
- **여러 명은 흩어지게 뽑습니다.** 이미 뽑힌 국가·연령대·직업군·성장 환경과 겹치는 후보는 밀려납니다.
- **실존 인물 없음.** 이름도, 실제 기관도, 약력도 없습니다. 실존 인물을 가리키는 표현 형태는 차단 목록이 거릅니다.

내 사전을 쓰려면 `--catalog <폴더>`: `random_persona/starter_catalog`(분류 8개 · 선택지 51개)를 복사해 고칩니다.
형식: [docs/DICTIONARY-SCHEMA.ko.md](docs/DICTIONARY-SCHEMA.ko.md).

## 이것이 아닌 것

- **인구 표본이 아닙니다.** "X 나라" 페르소나는 X 나라 사람들에 대해 아무것도 말해 주지 않습니다.
- **리서치가 아닙니다.** 질문과 사각지대를 찾는 데 쓰고, 그다음에는 실제 사람에게 물어보세요.
- **실존 인물이 아닙니다.** 역할극 프롬프트는 모델이 가상 인물을 연기하는 AI 라는 사실을 숨기지 않게 합니다.
- **토론장이 아닙니다.** 이전 버전에는 여러 페르소나가 서로 토론하는 기능이 있었습니다. 0.3.0 에서 뺐습니다.
  목적은 *내* 대화에 뜻밖의 한 사람이 끼어드는 것입니다.

## 자주 묻는 것

<details>
<summary>설치했는데 아무 일도 일어나지 않습니다.</summary>

기본값으로는 새 세션 셋 중 하나꼴로 나타납니다. `/persona` 를 입력하면 바로 만날 수 있고, 써 보는 동안은
`RANDOM_PERSONA_FREQUENCY=always` 로 두면 됩니다. `/persona` 자체가 안 되면 `python3 --version` 이 3.9 이상인지
확인하세요.

</details>

<details>
<summary>내 대화를 어딘가로 보내나요?</summary>

아니요. 네트워크 코드가 아예 없고, 세션에서 읽는 것은 세션 ID 뿐이며, 파일을 쓰지 않습니다.
[SECURITY.md](SECURITY.md) 를 보세요.

</details>

<details>
<summary>무작위 페르소나는 결국 고정관념 생성기 아닌가요?</summary>

성향이 정체성을 따라간다면 그렇습니다. 여기서는 따라가지 않습니다. 두 속성이 정면으로 모순되지 않는 한 모든
속성은 따로 뽑히고, 성향을 국가·문화권·언어·이주·장애·세대에 묶는 규칙은 시험이 금지하며, 태도에는 법이나 계정이
요구하는 것 말고는 나이 제한이 없습니다. 페르소나와 함께 가는
안내문도 에이전트에게 "지어낸 한 사람일 뿐 어떤 집단의 대표가 아니다"라고 말합니다.

</details>

<details>
<summary>페르소나가 내 작업과 아무 상관이 없습니다.</summary>

그게 요점인 경우가 많습니다. 내가 골랐을 사람은 이미 내 머릿속에 있던 사람입니다. 조금만 방향을 잡고 싶으면
조건을 쓰고(`/persona age>=60`) 나머지는 우연에 맡기세요.

</details>

<details>
<summary>맥락을 얼마나 쓰나요?</summary>

안내문을 포함한 간략 페르소나 한 명이 영문 기준 약 2,000자이고, 페르소나가 나타난 세션에서만 한 번 들어갑니다.

</details>

## 로드맵

- 더 많은 언어의 안내문(지금 사전 라벨은 한국어·영어)
- 선택형 추첨 기억: 자주 만난 시각은 덜 나오게
- 플러그인 Windows 실행기(지금은 macOS · Linux. 명령줄과 라이브러리는 Python 이나 Node 가 도는 곳이면 어디든)
- 분류와 선택지 확장: 사전은 계속 자라는 부분입니다

## 기여

사전에 선택지나 분류를 더하는 것이 가장 쓸모 있는 기여이고, 프로그래밍이 아니라 JSON 편집입니다:
[CONTRIBUTING.ko.md](CONTRIBUTING.ko.md). 어떤 집단을 깎아내리거나 실존 인물을 가리키는 라벨을 발견했다면 그것은
버그입니다. 이슈로 알려 주세요.

```console
$ python3 -m pytest                    # Python 시험(개발 의존성은 pytest 하나)
$ node --test js/test/*.test.mjs       # JavaScript 시험(Python/JS 일치 포함)
$ python3 scripts/gen_vectors.py       # 엔진이나 사전을 바꾼 뒤 공용 기준 벡터 다시 만들기
$ python3 scripts/make_assets.py       # README 이미지를 실제 출력에서 다시 만들기
```

## 라이선스

코드: [MIT](LICENSE). 사전 데이터: [CC0-1.0](LICENSE-DATA.md). 공개 표준에서 가져온 식별자·구조의 출처는
[DATA-SOURCES.md](DATA-SOURCES.md) 에 있습니다.
