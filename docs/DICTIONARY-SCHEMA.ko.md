# 사전 형식(스키마)

[English](DICTIONARY-SCHEMA.md)

사전은 디렉터리 하나에 든 JSON 파일 묶음입니다. 기계가 읽는 스키마는 `random_persona/schema/*.schema.json` 에 있고,
`python3 -m random_persona validate --catalog <디렉터리>` 가 이 문서의 규칙을 전부 검사합니다.

```
manifest.json
dimensions.json
options/<dimension_id>.json    분류 하나당 파일 하나
blocklist.json                 (선택)
```

모든 파일은 UTF-8 JSON 입니다. 아래 표에서 '필수'인 필드는 값이 없어도 반드시 적습니다(`null`, `[]`, `{}`).
표에 없는 필드는 넣을 수 없습니다.

패키지에는 사전 두 개가 함께 들어 있습니다: `random_persona/catalog`(이름 `full`, 기본 사전, 분류 85개)와 `random_persona/starter_catalog`(이름 `starter`, 복사해서 쓰는 작은 예시 사전, 분류 8개).
`--catalog`(별칭 `--catalog-dir`)에는 디렉터리나 이 이름을 줍니다. 주지 않으면 환경 변수 `RANDOM_PERSONA_CATALOG`, 그것도 없으면 `full` 입니다.
선택지·분류를 추가하는 방법은 [CONTRIBUTING.ko.md](../CONTRIBUTING.ko.md) 에 있습니다.

## manifest.json

| 필드 | 필수 | 설명 |
|---|---|---|
| `dictionary_version` | 예 | 사전 버전 문자열. 사전 내용이 바뀌면 올린다. 난수의 씨앗에 들어가므로, 버전이 다르면 같은 seed 도 다른 결과를 낸다. |
| `sampling` | 아니오 | 이 사전의 어느 분류가 나이·다양성 축 등인지 사전이 스스로 적는 값(아래 '`sampling`'). 없으면 기본값. |
| 그 밖의 필드 | 아니오 | 자유(예: `schema_version`, `locales`, `notice`). 검사하지 않는다. |

### `sampling` (선택)

엔진이 특정 분류를 특별히 다루는 동작 네 가지를, 사전이 자기 분류 이름으로 적습니다.
기계가 읽는 스키마는 `random_persona/schema/sampling.schema.json` 입니다. 표에 없는 항목은 넣을 수 없습니다.
**항목을 적지 않으면 '기본값' 칸의 분류 ID 를 쓰고, 사전에 그 ID 가 없으면 그 동작은 일어나지 않습니다**(검사에 걸리지 않습니다).
항목을 적었는데 가리킨 분류·태그가 사전에 없으면 검사에서 걸립니다.

| 항목 | 값 | 뜻 | 기본값(적지 않았을 때) |
|---|---|---|---|
| `age_dimension` | 분류 ID(범위형) | 규칙의 `age_min`·`age_max` 와 `age_guards` 가 보는 나이 분류. | `"age"` |
| `diversity_axes` | 분류 ID 목록 | 여러 명을 뽑을 때 '서로 다른 값이 충분한지' 보는 분류들. 8명 미만이면 3개 축에서 서로 다른 값이 3개 이상, 8명 이상이면 5개 축에서 5개 이상이면 충족. 축이 그보다 적으면 있는 축 전부를 요구한다. `[]` 이면 보지 않는다. 범위형 분류는 구간 단위로 센다. | `country`, `age`, `job_family`, `thinking_style`, 그리고 사전에 있으면 `world_region`, `upbringing_settlement`, `main_occupation_group`, `ethnocultural_background` |
| `tag_affinity` | `[{"dimension", "follows", "tag_prefix"}, ...]` | `dimension` 을 뽑을 때, 앞서 뽑힌 `follows` 선택지의 태그 `<tag_prefix><이름>` 이 가리키는 선택지 `<dimension>.<이름>` 을 더 자주(기본 70%) 고른다. 고정 대응이 아니다. `follows` 가 먼저 뽑혀야 한다(`sampling_order` 가 더 작게). 분류 하나에 한 항목. | `[{"dimension": "language", "follows": "country", "tag_prefix": "lang:"}]` |
| `age_guards` | 아래 세 꼴의 목록 | 사전 데이터를 잘못 고쳐도 어린 나이에 붙으면 안 되는 값이 통과하지 못하게 한다. 뽑을 때 어기는 조합이 나오면 다시 뽑고, 뽑힌 결과를 한 번 더 검사한다(`check_constraints`, CLI 는 위반이 있으면 종료 코드 1). `[]` 이면 검사하지 않는다. | 아래 '기본 안전장치' |

`age_guards` 항목의 꼴(항목 하나는 범주형 분류 하나에 대한 것):

| 꼴 | 뜻 |
|---|---|
| `{"dimension": "craft", "min_age": 16}` | 나이가 16 미만이면 그 분류는 '해당 없음'이어야 한다. |
| `{"dimension": "schooling", "min_age": 19, "tags": ["tertiary"]}` | 나이가 19 미만이면 그 분류에서 이 태그를 가진 선택지는 안 된다. |
| `{"dimension": "career_stage", "years_tag_start_age": 15}` | 그 분류 선택지의 `years:N` 태그(경력 N년)는 나이가 15 + N 이상이어야 한다. |

기본 안전장치(`age_guards` 를 적지 않았을 때, 아래 분류가 사전에 있으면 적용): 19세 미만에 `university`·`major`·`minor` 값과 `education_stage` 의 `tertiary`·`tertiary_completed` 태그 금지,
16세 미만에 `career_stage`·`industry`·`job_family`·`job_role` 값 금지, `career_stage` 의 `years:N` 태그는 나이 15 + N 이상, `long_career` 태그는 30세 이상.
`age_guards` 를 적으면 기본 안전장치 대신 적은 것만 씁니다.

`age_guards` 를 적은 사전에서는 추출 때에도 안전장치를 지킵니다: 어기는 조합이 나오면 그 사람을 다시 뽑습니다(정책값 `max_persona_attempts`, 기본 50회까지).
그 횟수 안에 지키는 조합이 나오지 않으면 시도한 후보 중 위반 수가 가장 적은 후보를 돌려줍니다. 위반 수가 같으면 먼저 나온 후보를 고릅니다. 결과의 `relaxations` 에 `{"constraint": "age_guards", "violations": [...], "attempts": 50, "reason": ..., "persona_id": ...}` 기록을 남깁니다 — 조용히 넘어가지 않습니다.
다시 뽑으면 그만큼 어린 나이가 덜 나옵니다. 나이는 그대로 두고 그 분류만 '해당 없음'이 되게 하려면 분류·선택지의 `applicability_rules`(`age_min` 등)에도 같은 조건을 적습니다(안전장치는 그 규칙이 빠졌을 때의 두 번째 막입니다).
위반 수는 `violations` 목록의 항목 수입니다. 후보끼리 비교할 때도 위반 수를 먼저 봅니다. 여러 명의 묶음끼리는 위반 수의 합을 비교합니다.
위반이 남은 후보·묶음의 위반 수가 같으면 먼저 나온 것을 고릅니다. 위반이 없을 때는 기존 다양성·유사도 기준을 씁니다.
`attempts` 는 후보 하나의 시도 한도입니다. 후보 개수(`candidates_per_slot`)와 묶음 시도 한도(`max_cohort_attempts`)는 별도입니다.
라이브러리는 위반 후보를 기록과 함께 반환하고, CLI 는 인물 대신 위반 내용을 출력하고 종료 코드 1 로 끝납니다.
기본 안전장치(`age_guards` 를 적지 않은 사전)는 추출 때 다시 뽑지 않고 뽑은 뒤의 검사에서만 봅니다.

알려진 영향: `job_family` 가 필수 분류(`"nullable": false`, `age_min` 규칙 없음)인 작은 예시 사전에서 seed 1~200 에 5명씩(1,000명) 뽑아 세면, `age_guards` 가 없을 때 7~15세가 304명, `[{"dimension": "job_family", "min_age": 16}]` 을 적었을 때 0명이었습니다.
그 사전과 만드는 순서는 [CONTRIBUTING.ko.md](../CONTRIBUTING.ko.md) 에 있습니다. 실제 인구 추정값이 아닙니다.

`history` 를 생략하거나 `None`·`[]` 로 주면 반환값에 `revisit` 기록을 남기지 않습니다.
비어 있지 않은 과거 조합을 주면 기존 기록을 유지합니다. 최근 창 밖의 조합만 있어도 유지합니다.
`sampling.requested_mode` 와 `sampling.mode` 는 이 기록의 생략 여부와 무관하게 남습니다.

예:

```json
{
 "dictionary_version": "1.0.0",
 "sampling": {
  "age_dimension": "years_lived",
  "diversity_axes": ["region", "craft", "experience_years"],
  "tag_affinity": [{"dimension": "dialect", "follows": "region", "tag_prefix": "dialect:"}],
  "age_guards": [{"dimension": "craft", "min_age": 16}]
 }
}
```

## dimensions.json

`{"groups": [...], "dimensions": [...]}`

### 그룹(`groups` 의 항목)

| 필드 | 필수 | 설명 |
|---|---|---|
| `group_id` | 예 | 소문자·숫자·밑줄(`^[a-z][a-z0-9_]*$`). 중복 불가. |
| `labels_by_locale` | 예 | `{"ko": "...", "en": "..."}` — `ko`, `en` 필수. 다른 언어 추가 가능. |

### 분류(`dimensions` 의 항목)

| 필드 | 필수 | 설명 |
|---|---|---|
| `dimension_id` | 예 | 소문자·숫자·밑줄. 중복 불가. 선택지 파일 이름이 된다. |
| `group_id` | 예 | `groups` 에 있는 그룹. |
| `labels_by_locale` | 예 | 분류 이름. `ko`, `en` 필수. |
| `value_type` | 예 | `"categorical"`(선택지 중 하나) 또는 `"range"`(정수 범위 — 나이, 경력 연수, 통근 시간 등). |
| `range` | `range` 형이면 예 | `{"min": 7, "max": 90}` — 분류 전체 범위. |
| `value_format_by_locale` | 아니오(`range` 형만) | 범위 값의 표시 형식(단위). `{"ko": "{value}년", "en": "{value} years"}` — `ko`, `en` 필수이고 글마다 `{value}` 자리가 있어야 한다. 없으면 `{value}세` / `{value} years old`. 범주형 분류에는 쓸 수 없다. |
| `parent_dimension` | 예 | 다른 분류에 딸린 분류면 그 분류 ID, 아니면 `null`. 딸린 분류의 선택지는 부모 분류에서 뽑힌 선택지를 `parent_id` 로 가진 것만 후보가 된다. |
| `nullable` | 예 | `true` 면 '해당 없음'이 될 수 있다(적용 조건이 안 맞거나 후보가 없을 때). `false` 인데 뽑을 수 없으면 다시 뽑는다. |
| `null_weight` | 아니오 | 0~1. 적용할 수 있어도 이 확률로 '해당 없음'으로 둔다(`nullable` 일 때만). |
| `sampling_order` | 예 | 0 이상 정수. 작은 수부터 뽑는다. 규칙이 참조하는 분류가 먼저 뽑혀야 한다. |
| `prompt_priority` | 예 | 1~3. `prompt_attributes`(프롬프트에 먼저 실을 속성)를 고를 때의 우선순위. 1 이 가장 먼저. |
| `applicability_rules` | 예 | 이 분류를 적용할 조건(아래 '규칙'). 조건 없음은 `{}`. |
| `version` | 예 | 이 정의가 들어오거나 바뀐 사전 버전. |
| `active` | 예 | `false` 면 뽑지 않는다. 활성 분류에는 활성 선택지가 하나 이상 있어야 한다. |
| `target_count` | 아니오 | 선택지 목표 수(참고용 정수). 뽑기에 영향 없음. |

## options/<dimension_id>.json

`{"dimension_id": "<파일 이름과 같은 ID>", "options": [...]}`

### 선택지(`options` 의 항목)

| 필드 | 필수 | 설명 |
|---|---|---|
| `dimension_id` | 예 | 파일 이름과 같은 분류 ID. |
| `option_id` | 예 | `<dimension_id>.<이름>` 꼴. 사전 전체에서 중복 불가. 이름에는 영문·숫자·`_`·`.`·`-`. |
| `parent_id` | 예 | 부모 선택지의 `option_id` 또는 `null`. ① 분류에 `parent_dimension` 이 있으면 그 분류의 선택지(필수) ② 없으면 같은 분류 안의 묶음 선택지. 같은 분류 안에서 누군가의 부모인 선택지는 **묶음 제목**이라 뽑히지 않는다. |
| `labels_by_locale` | 예 | 표시 이름. `ko`, `en` 필수. 라벨은 한 줄이어야 합니다. 줄바꿈과 제어 문자는 거부됩니다(라벨은 프롬프트에 한 줄씩 들어갑니다). |
| `tags` | 예 | 문자열 목록. 규칙이 참조한다. 없으면 `[]`. |
| `applicability_rules` | 예 | 이 선택지를 고를 수 있는 조건. 없으면 `{}`. |
| `range` | `range` 형 분류면 예 | `{"min": 7, "max": 12}` — 구간. 활성 구간들은 분류 범위를 빈틈·겹침 없이 덮어야 한다. 범주형 분류에는 쓸 수 없다. |
| `source_url` | 예 | 참고한 공개 자료 주소 또는 `null`. |
| `license` | 예 | 이 항목의 이용조건(빈 문자열 불가). 이 프로젝트를 위해 직접 작성한 항목은 `"CC0-1.0 (project-authored)"`. |
| `version` | 예 | 이 항목이 들어오거나 바뀐 사전 버전. |
| `active` | 예 | `false` 면 뽑지 않는다(지우는 대신 끈다). |
| `provenance` | 예 | `"authored"`(직접 작성) · `"public_standard"`(공개 분류체계) · `"imported"`(가져온 자료). |

## 규칙(`applicability_rules`)

| 키 | 값 | 뜻 |
|---|---|---|
| `age_min` | 정수 | 나이(나이 분류의 값 — 기본 `age`, `sampling.age_dimension` 으로 바꿀 수 있다)가 이 값 이상일 때만. |
| `age_max` | 정수 | 나이가 이 값 이하일 때만. |
| `requires_tags` | `{"<분류 ID>": ["태그", ...]}` | 그 분류에서 뽑힌 선택지가 이 태그 중 하나를 가질 때만. |
| `excludes_tags` | `{"<분류 ID>": ["태그", ...]}` | 그 분류에서 뽑힌 선택지가 이 태그를 가지면 제외. |

규칙이 참조하는 분류는 `sampling_order` 가 더 작아야(먼저 뽑혀야) 합니다. 참조한 분류·태그가 사전에 없으면 검사에서 걸립니다.
`age_min` 이 `age_max` 보다 크면 걸립니다. `age_min`·`age_max` 를 썼는데 사전에 나이 분류(범위형)가 없어도 걸립니다(그 규칙은 언제나 불충족이 되기 때문).

## blocklist.json (선택)

| 필드 | 설명 |
|---|---|
| `forbidden_fields` | 선택지 레코드에 있으면 안 되는 필드 이름 목록. |
| `terms` | 라벨에 들어가면 안 되는 문자열(대소문자 무시, 부분 일치). |
| `patterns` | 라벨에 걸리면 안 되는 정규식 목록. |

라벨이 차단 목록에 걸리면 검사에서 걸리고, 뽑는 중에 걸리면 오류를 내고 뽑기를 중단합니다.

## 뽑힌 결과의 값

`attributes` 의 값은 세 가지 중 하나입니다: 선택지 ID 문자열, 범위 값 `{"min": 34, "max": 34}`(범위형 분류의 정수 하나 — `min` 과 `max` 가 같다), `null`(해당 없음).
