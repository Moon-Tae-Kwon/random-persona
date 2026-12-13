# 기여하기

[English](CONTRIBUTING.md)

`random-persona` 는 속성 사전에서 가상 페르소나를 무작위로 조합합니다. **사전(분류와 선택지)이 늘어날수록 더 다양한 페르소나가 나옵니다.** 기여의 대부분은 JSON 파일을 고치는 일이라 코드를 몰라도 할 수 있습니다.

파일 형식은 [docs/DICTIONARY-SCHEMA.ko.md](docs/DICTIONARY-SCHEMA.ko.md) 에 있습니다.

## 준비

- Python 3.9 이상. 표준 라이브러리만 쓰므로 따로 설치할 것이 없습니다.
- 저장소를 받은 상태에서는 저장소 최상위에서 `python3 -m random_persona <명령>` 으로 실행합니다. 패키지를 설치했다면 `random-persona <명령>` 이 같은 것입니다.
- 사전 두 개가 함께 들어 있습니다.
  - `random_persona/catalog` — 이름 `full`, 기본 사전(분류 85개). 선택지·분류 기여는 여기에 합니다.
  - `random_persona/starter_catalog` — 이름 `starter`, 내 사전을 만들 때 복사해서 쓰는 작은 예시 사전(분류 8개).
- `--catalog <디렉터리|full|starter>`(별칭 `--catalog-dir`)로 사전을 고릅니다. 주지 않으면 환경 변수 `RANDOM_PERSONA_CATALOG`, 그것도 없으면 `full` 입니다.
- `--locale en|ko` 로 출력 언어를 고릅니다. 주지 않으면 환경 변수 `RANDOM_PERSONA_LOCALE`, 그것도 없으면 한국어 시스템에서는 한국어, 그 밖에는 영어입니다. 아래 예시는 어디서나 같은 출력이 나오도록 `--locale ko` 를 붙였습니다.
- 검사 메시지는 출력 언어와 관계없이 영어입니다.

## 기여물의 이용조건

- 코드는 MIT, 사전 데이터(`random_persona/catalog` 와 `random_persona/starter_catalog` 의 JSON 파일)는 CC0-1.0(퍼블릭 도메인 기증)입니다. [LICENSE](LICENSE) 와 [LICENSE-DATA.md](LICENSE-DATA.md) 를 보세요.
- 변경 요청(PR)을 올리면 코드는 MIT 로, 사전 데이터는 CC0-1.0 으로 기여하는 데 동의한 것으로 봅니다.
- 사전 데이터는 직접 작성한 것이거나, 공개 이용조건이 붙은 자료에서 온 것이어야 합니다. 뒤의 경우 레코드의 `source_url` 과 `license` 필드에 출처를 적고 [DATA-SOURCES.md](DATA-SOURCES.md) 에도 그 자료를 더합니다.

## 지켜야 할 것

1. **실존 인물 금지.** 사람 이름, 특정 인물을 가리키는 표현, 실제 개인의 프로필을 넣지 않습니다. 대학·회사 같은 기관은 실명이 아니라 유형·범주로 적습니다.
2. **집단에 대한 고정관념·비하 금지.** 선택지는 한 사람의 상황·취향을 묘사합니다. '어느 나라 사람은 ~하다' 같은 일반화, 민감한 속성(국적·종교·성별·장애·나이 등)을 깎아내리는 표현은 받지 않습니다.
3. **출처와 이용조건을 적습니다.** 직접 지어낸 항목은 `provenance: "authored"`. 공개 분류체계를 참고했다면 `provenance: "public_standard"` 와 함께 `source_url` 에 출처를, `license` 에 그 자료의 이용조건을 적고 [DATA-SOURCES.md](DATA-SOURCES.md) 에 올립니다. 이용조건을 확인하지 못한 자료는 넣지 않습니다.
4. **성향은 그 사람이 누구인지에 묶지 않습니다.** 어떤 규칙도 성향(결정하고·말하고·믿고·돈 쓰고·기기를 쓰는 방식 …)이 국가·문화권·언어·이주·장애·세대 때문에 더 잘 뽑히거나 덜 뽑히게 해서는 안 됩니다. 그런 규칙이 있으면 `tests/test_consistency.py` 가 실패합니다. 규칙은 서로 모순되는 조합(은퇴했는데 막 첫 직장을 시작)을 거르는 데만 씁니다. "그럴 법하다"는 이유로는 쓰지 않습니다. 같은 이유로 태도를 나이로 제한하지 않습니다. 태도 분류의 나이 규칙에는 법·계정·결제 같은 근거가 있어야 합니다.
5. **같이 나올 수 없는 조합은 적어 둡니다.** 새 선택지가 앞선 분류의 선택지와 모순되면 `excludes_tags` / `requires_tags` 규칙을 넣고, 그 짝을 `tests/vectors/consistency.json` 에 올립니다. Python · JavaScript 시험이 같은 파일을 읽습니다.
6. **통계처럼 보이게 하지 않습니다.** 이 도구는 실제 인구 분포를 모사하지 않습니다. 비율·확률을 흉내 내는 항목을 넣지 않습니다.

## 가장 흔한 기여: 선택지 추가

`random_persona/catalog/options/<분류 ID>.json` 의 `options` 목록에 레코드 하나를 더합니다. 예) 취미(`random_persona/catalog/options/hobby.json`)에 '연날리기' 추가:

```json
{
 "dimension_id": "hobby",
 "option_id": "hobby.kite_flying",
 "parent_id": null,
 "labels_by_locale": {"ko": "연날리기", "en": "Kite flying"},
 "tags": [],
 "applicability_rules": {},
 "source_url": null,
 "license": "CC0-1.0 (project-authored)",
 "version": "0.2.1",
 "active": true,
 "provenance": "authored"
}
```

그다음:

1. `random_persona/catalog/manifest.json` 의 `dictionary_version` 을 올리고(여기서는 `"0.2.0"` → `"0.2.1"`), 새로 넣거나 고친 레코드의 `version` 에 그 버전을 적습니다.
2. 검사합니다. `--catalog` 를 주지 않으면 함께 들어 있는 기본 사전(`full`)을 검사합니다.

   ```console
   $ python3 -m random_persona validate
   OK: dictionary is valid
   ```

3. 공용 시험 벡터를 다시 만들고 테스트를 돌립니다([테스트](#테스트)). 함께 들어 있는 사전이 바뀌면 같은 seed 로 뽑히는 페르소나가 달라지므로 벡터를 다시 만들어야 합니다.

## 분류 하나를 추가하는 전 과정(실제 예시)

시작용 사전을 복사한 것에 '좋아하는 계절' 분류를 추가해 봅니다. `random_persona/catalog` 의 기본 사전에서도 순서는 같습니다. 작은 사전의 복사본을 쓰면 출력이 짧습니다.

```console
$ cp -r random_persona/starter_catalog my-dictionary
```

### 1단계 — `dimensions.json` 의 `dimensions` 목록에 분류 정의를 더한다

<!-- example:dimension -->
```json
{
 "dimension_id": "favorite_season",
 "group_id": "life",
 "labels_by_locale": {"ko": "좋아하는 계절", "en": "Favorite season"},
 "value_type": "categorical",
 "parent_dimension": null,
 "nullable": false,
 "sampling_order": 80,
 "prompt_priority": 2,
 "applicability_rules": {},
 "version": "0.1.1",
 "active": true
}
```

- `group_id` 는 같은 파일 `groups` 에 있는 그룹이어야 합니다. 새 그룹이 필요하면 `groups` 에 먼저 더합니다.
- `sampling_order` 는 뽑는 순서입니다(작은 수가 먼저). 다른 분류의 값에 따라 달라지는 분류는 그 분류보다 큰 수를 줍니다.

### 2단계 — `options/favorite_season.json` 파일을 새로 만든다

파일 이름은 반드시 `<분류 ID>.json` 입니다.

<!-- example:options -->
```json
{
 "dimension_id": "favorite_season",
 "options": [
  {
   "dimension_id": "favorite_season",
   "option_id": "favorite_season.spring",
   "parent_id": null,
   "labels_by_locale": {"ko": "봄", "en": "Spring"},
   "tags": [],
   "applicability_rules": {},
   "source_url": null,
   "license": "CC0-1.0 (project-authored)",
   "version": "0.1.1",
   "active": true,
   "provenance": "authored"
  },
  {
   "dimension_id": "favorite_season",
   "option_id": "favorite_season.autumn",
   "parent_id": null,
   "labels_by_locale": {"ko": "가을", "en": "Autumn"},
   "tags": [],
   "applicability_rules": {},
   "source_url": null,
   "license": "CC0-1.0 (project-authored)",
   "version": "0.1.1",
   "active": true,
   "provenance": "authored"
  }
 ]
}
```

### 3단계 — `manifest.json` 의 `dictionary_version` 을 올린다

`"0.1.0"` → `"0.1.1"`. 사전 내용이 바뀌면 버전을 올립니다. 버전은 난수의 씨앗에 들어가므로, 같은 seed 라도 사전 버전이 다르면 다른 결과가 나오는 것이 정상입니다. 새로 넣거나 고친 레코드의 `version` 에는 그 사전 버전을 적습니다.

### 4단계 — 검사

```console
$ python3 -m random_persona validate --catalog my-dictionary
OK: dictionary is valid
```

틀린 곳이 있으면 **파일: 항목: 이유** 순서로 한 줄씩 알려 주고 종료 코드 1 로 끝납니다. 예) 선택지에서 `license` 를 빼먹었을 때:

```console
$ python3 -m random_persona validate --catalog my-dictionary
options/favorite_season.json: option favorite_season.spring: missing required field 'license'
FAIL: 1 problem(s)
```

### 5단계 — 뽑아 본다

```console
$ python3 -m random_persona sample --catalog my-dictionary --seed 3 --locale ko
가상 페르소나 1/1  [p_c81e19d727d8ff43]
  - 나이: 59세
  - 거주 환경: 농촌 마을
  - 직군: 보건·의료
  - 일과 패턴: 아침형
  - 취미: 등산
  - 디지털 숙련도: 기본 기능만 사용
  - 사고 스타일: 큰 그림형
  - 가치 우선순위: 성장
  - 좋아하는 계절: 봄

seed 3 · 사전 버전 0.1.1
이 페르소나는 속성 사전에서 무작위로 조합한 가상 인물이다. 실제 인구 분포·소비자 통계를 모사하지 않으며 실존 인물이나 실제 개인 프로필을 재현하지 않는다.
```

### 6단계 — 변경 요청(PR)을 올린다

PR 설명에 ① 무엇을 추가했는지 ② 출처(직접 작성인지, 참고한 공개 자료와 그 이용조건) ③ `validate` 출력의 마지막 줄을 적습니다.

## 숫자로 된 분류를 추가하는 예시(나이가 아닌 범위형 분류)

범위형(`value_type: "range"`) 분류는 나이만이 아니라 '통근 시간', '경력 연수' 같은 정수 값에 쓸 수 있습니다. 같은 `my-dictionary` 에 '통근 시간(분)' 분류를 추가해 봅니다.

`dimensions.json` 의 `dimensions` 목록에:

<!-- example:range-dimension -->
```json
{
 "dimension_id": "commute_minutes",
 "group_id": "life",
 "labels_by_locale": {"ko": "통근 시간", "en": "Commute"},
 "value_type": "range",
 "range": {"min": 0, "max": 120},
 "value_format_by_locale": {"ko": "{value}분", "en": "{value} minutes"},
 "parent_dimension": null,
 "nullable": false,
 "sampling_order": 90,
 "prompt_priority": 2,
 "applicability_rules": {},
 "version": "0.1.1",
 "active": true
}
```

- `value_format_by_locale` 는 값을 어떻게 적을지입니다. `{value}` 자리에 뽑힌 숫자가 들어갑니다. 적지 않으면 나이처럼 적습니다(`{value}세` / `{value} years old`).

`options/commute_minutes.json` 을 새로 만듭니다. 범위형 분류의 선택지는 **구간**이고, 구간들은 분류 범위(0~120)를 빈틈·겹침 없이 덮어야 합니다. 구간 하나를 고른 뒤 그 안의 정수 하나를 뽑습니다.

<!-- example:range-options -->
```json
{
 "dimension_id": "commute_minutes",
 "options": [
  {
   "dimension_id": "commute_minutes",
   "option_id": "commute_minutes.short",
   "parent_id": null,
   "labels_by_locale": {"ko": "짧은 통근", "en": "Short commute"},
   "tags": [],
   "applicability_rules": {},
   "range": {"min": 0, "max": 20},
   "source_url": null,
   "license": "CC0-1.0 (project-authored)",
   "version": "0.1.1",
   "active": true,
   "provenance": "authored"
  },
  {
   "dimension_id": "commute_minutes",
   "option_id": "commute_minutes.medium",
   "parent_id": null,
   "labels_by_locale": {"ko": "보통 통근", "en": "Medium commute"},
   "tags": [],
   "applicability_rules": {},
   "range": {"min": 21, "max": 60},
   "source_url": null,
   "license": "CC0-1.0 (project-authored)",
   "version": "0.1.1",
   "active": true,
   "provenance": "authored"
  },
  {
   "dimension_id": "commute_minutes",
   "option_id": "commute_minutes.long",
   "parent_id": null,
   "labels_by_locale": {"ko": "긴 통근", "en": "Long commute"},
   "tags": [],
   "applicability_rules": {},
   "range": {"min": 61, "max": 120},
   "source_url": null,
   "license": "CC0-1.0 (project-authored)",
   "version": "0.1.1",
   "active": true,
   "provenance": "authored"
  }
 ]
}
```

검사한 뒤 뽑아 봅니다.

```console
$ python3 -m random_persona validate --catalog my-dictionary
OK: dictionary is valid
$ python3 -m random_persona sample --catalog my-dictionary --seed 3 --locale ko
가상 페르소나 1/1  [p_cc826e4c1d2329fa]
  - 나이: 59세
  - 거주 환경: 농촌 마을
  - 직군: 보건·의료
  - 일과 패턴: 아침형
  - 취미: 등산
  - 디지털 숙련도: 기본 기능만 사용
  - 사고 스타일: 큰 그림형
  - 가치 우선순위: 성장
  - 좋아하는 계절: 봄
  - 통근 시간: 42분

seed 3 · 사전 버전 0.1.1
이 페르소나는 속성 사전에서 무작위로 조합한 가상 인물이다. 실제 인구 분포·소비자 통계를 모사하지 않으며 실존 인물이나 실제 개인 프로필을 재현하지 않는다.
```

## 사전이 스스로 알려 주는 값(`manifest.json` 의 `sampling`, 선택)

엔진에는 특정 분류를 특별히 다루는 동작이 네 가지 있습니다: 나이 규칙의 기준 분류, 여러 명을 뽑을 때 다양성을 보는 축, 앞서 뽑힌 분류를 따라가는 맞춤(예: 국가 → 언어), 어린 나이에 붙으면 안 되는 분류를 막는 안전장치. 사전이 적지 않으면 기본 분류 ID(`age`, `country`·`language` 등 — [docs/DICTIONARY-SCHEMA.ko.md](docs/DICTIONARY-SCHEMA.ko.md) 의 표)를 쓰고, 사전에 그 ID 의 분류가 없으면 그 동작은 일어나지 않습니다. **분류 이름이 다른 사전은 `manifest.json` 에 직접 적어 주세요.** 적은 분류·태그가 사전에 없으면 `validate` 가 알려 줍니다.

예) 위의 `my-dictionary` 에서 다양성을 볼 축을 직접 고르고, 16세 미만에는 직군이 붙지 않게 한 번 더 막기 — `manifest.json` 에 `sampling` 을 더합니다:

<!-- example:sampling -->
```json
{
 "diversity_axes": ["age", "thinking_style", "commute_minutes"],
 "age_guards": [
  {"dimension": "job_family", "min_age": 16}
 ]
}
```

```console
$ python3 -m random_persona validate --catalog my-dictionary
OK: dictionary is valid
```

분류 이름을 틀리게 적으면(예: `"diversity_axes": ["age", "thinking_style", "commute"]`):

```console
$ python3 -m random_persona validate --catalog my-dictionary
manifest.json: sampling.diversity_axes: unknown dimension commute
FAIL: 1 problem(s)
```

`age_guards` 를 적으면 뽑을 때에도 지켜집니다. 어기는 조합(예: 16세 미만인데 직군이 있음)이 나오면 그 사람을 다시 뽑습니다(기본 50회까지). 그 안에 지키는 조합이 나오지 않으면 시도한 후보 중 위반 수가 가장 적은 후보(같으면 먼저 나온 후보)를 돌려주고 결과의 `relaxations` 에 `age_guards` 기록을 남깁니다. 이때 CLI 는 인물 대신 위반 내용을 출력하고 종료 코드 1 로 끝납니다(자세한 내용은 [docs/DICTIONARY-SCHEMA.ko.md](docs/DICTIONARY-SCHEMA.ko.md)).

나이 분포에 주는 영향도 알아 두세요. 다시 뽑으면 그만큼 어린 나이가 덜 나옵니다. `my-dictionary` 에서 `job_family` 를 필수 분류로 바꾸고(`"nullable": false`, `"applicability_rules": {}`) seed 1~200 에 5명씩(1,000명) 뽑아 세어 보면, `age_guards` 가 없을 때 7~15세가 304명, 위의 `age_guards` 를 적었을 때 0명이었습니다. 어린 나이를 유지하려면 그 분류에 `"nullable": true` 와 `"applicability_rules": {"age_min": 16}` 을 적습니다(시작용 사전의 `job_family` 가 그렇게 되어 있습니다). 이 규칙이 있으면 안전장치 때문에 다시 뽑는 일이 없습니다(같은 측정에서 7~15세 316명, 직군이 붙은 사람 0명). 이 숫자는 이 예시 사전의 값일 뿐 실제 인구 추정값이 아닙니다.

## 자주 나오는 검사 메시지

| 메시지 | 뜻 / 고치는 법 |
|---|---|
| `missing required field 'x'` | 레코드에 필드 `x` 가 없습니다. 값이 없어도 필드는 적습니다(`null`, `[]`, `{}`). |
| `unexpected field 'x'` | 정해진 필드 외에는 넣을 수 없습니다(이름·실명 필드 등). |
| `line N column M: invalid JSON: ...` | JSON 문법 오류. 그 줄 근처의 쉼표·따옴표를 봅니다. |
| `must equal the file name '...' (one file per dimension)` | 파일 이름과 파일의 `dimension_id` 가 다릅니다. |
| `option_id must start with '<분류 ID>.'` | 선택지 ID 는 `<분류 ID>.<이름>` 꼴입니다. |
| `unknown dimension ... (define it in dimensions.json first)` | `options/` 파일은 있는데 `dimensions.json` 에 분류 정의가 없습니다. |
| `no active option (add options/<분류 ID>.json with at least one active option)` | 분류는 정의했는데 활성 선택지가 없습니다. |
| `unknown group_id ... (add it to 'groups' first)` | `groups` 에 없는 그룹입니다. |
| `parent_id ... not found` | 가리키는 부모 선택지가 없습니다. |
| `range bands gap/overlap at N (expected M)` | 범위형 분류(나이 등)의 구간 사이에 빈틈이나 겹침이 있습니다. |
| `range bands end at N, expected M` | 구간이 분류 범위의 끝까지 닿지 않습니다. |
| `'...' does not match pattern \{value\}` | `value_format_by_locale` 의 글에 `{value}` 자리가 없습니다. |
| `sampling.<항목>: unknown dimension ...` | `manifest.json` 의 `sampling` 에 적은 분류가 사전에 없습니다. |
| `age_min/age_max need an age dimension, but there is no range dimension 'age' ...` | 나이 규칙을 썼는데 나이 분류가 없습니다. 범위형 분류 `age` 를 두거나 `sampling.age_dimension` 에 나이 분류 이름을 적습니다. |
| `label[..] hits the blocklist (...)` | 라벨이 실존 인물을 가리키는 표현 형태에 걸렸습니다. |
| `dictionary directory not found` | `--catalog`(또는 `RANDOM_PERSONA_CATALOG`)에 준 경로가 디렉터리가 아닙니다. |

## 코드 기여

- 표준 라이브러리만 씁니다. 의존 패키지를 추가하지 않습니다. Python 3.9 에서 돌아야 합니다.
- 같은 seed 는 같은 결과를 내야 합니다. 시계·전역 난수를 쓰지 않습니다.
- 엔진의 JavaScript 판이 `js/` 에 있습니다. 같은 seed 에 대해 Python 엔진과 같은 페르소나를 내야 합니다. 둘 다 `tests/vectors/` 의 공용 기준 벡터를 읽습니다.
- 결과를 바꾸려는 변경이 아니라면, 같은 seed 의 인물(ID·속성·라벨·프롬프트 속성)과 `relaxations` 기록이 그대로여야 합니다. 기준 벡터가 이것을 검사합니다.

### 테스트

```console
$ python3 -m pytest
$ node --test js/test/*.test.mjs
```

엔진이나 함께 들어 있는 사전을 바꾼 뒤에는 기준 벡터를 다시 만들어 그 변경과 함께 커밋합니다.

```console
$ python3 scripts/gen_vectors.py
```
