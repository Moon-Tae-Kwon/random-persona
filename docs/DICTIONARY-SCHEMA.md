# Dictionary format (schema)

[한국어](DICTIONARY-SCHEMA.ko.md)

A dictionary is a directory of JSON files. The machine-readable schemas are in `random_persona/schema/*.schema.json`, and `python3 -m random_persona validate --catalog <directory>` checks every rule in this document.

```
manifest.json
dimensions.json
options/<dimension_id>.json    one file per dimension
blocklist.json                 (optional)
```

All files are UTF-8 JSON. Fields marked "required" in the tables below must be present even when they have no value (`null`, `[]`, `{}`). Fields that are not in the tables are not allowed.

Two dictionaries are bundled with the package: `random_persona/catalog` (name `full`, the default, 85 dimensions) and `random_persona/starter_catalog` (name `starter`, a small 8-dimension example to copy). `--catalog` (alias `--catalog-dir`) takes a directory or one of these names; without it the environment variable `RANDOM_PERSONA_CATALOG` is used, and if that is not set, `full`. For how to add options and dimensions, see [CONTRIBUTING.md](../CONTRIBUTING.md).

## manifest.json

| Field | Required | Description |
|---|---|---|
| `dictionary_version` | yes | Version string of the dictionary. Raise it whenever the content changes. It is part of the random seed, so the same seed gives a different result with a different version. |
| `sampling` | no | What the dictionary declares about itself: which of its dimensions is the age, which are the diversity axes, and so on (see "`sampling`" below). Defaults apply when absent. |
| other fields | no | Free (for example `schema_version`, `locales`, `notice`). Not checked. |

### `sampling` (optional)

The engine treats certain dimensions specially in four ways. Here the dictionary names its own dimensions for them. The machine-readable schema is `random_persona/schema/sampling.schema.json`. Items that are not in the table are not allowed.
**When an item is absent, the dimension IDs in the "Default" column are used, and if the dictionary has no dimension with that ID, that behaviour does not happen** (this is not a validation error).
When an item is present and names a dimension or tag that the dictionary does not have, validation fails.

| Item | Value | Meaning | Default (when absent) |
|---|---|---|---|
| `age_dimension` | dimension ID (range) | The age dimension that `age_min` / `age_max` in rules and `age_guards` refer to. | `"age"` |
| `diversity_axes` | list of dimension IDs | The dimensions used to judge whether a group of personas drawn together is varied enough. With fewer than 8 personas the criterion is at least 3 distinct values on 3 axes; with 8 or more, at least 5 distinct values on 5 axes. If there are fewer axes than that, all of them are required. `[]` turns the check off. Range dimensions are counted by band. | `country`, `age`, `job_family`, `thinking_style`, plus `world_region`, `upbringing_settlement`, `main_occupation_group`, `ethnocultural_background` when the dictionary has them |
| `tag_affinity` | `[{"dimension", "follows", "tag_prefix"}, ...]` | When `dimension` is drawn, the option `<dimension>.<name>` pointed to by a tag `<tag_prefix><name>` of the option already drawn for `follows` is chosen more often (70% by default). It is not a fixed mapping. `follows` must be drawn first (smaller `sampling_order`). One entry per dimension. | `[{"dimension": "language", "follows": "country", "tag_prefix": "lang:"}]` |
| `age_guards` | list of the three forms below | Keeps values that must not be attached to a young age from getting through even if the dictionary data is edited incorrectly. While drawing, a combination that breaks a guard is drawn again, and the result is checked once more afterwards (`check_constraints`; the CLI exits with code 1 if there is a violation). `[]` turns the check off. | "Default guards" below |

Forms of an `age_guards` entry (each entry is about one categorical dimension):

| Form | Meaning |
|---|---|
| `{"dimension": "craft", "min_age": 16}` | If the age is under 16, the dimension must be "not applicable". |
| `{"dimension": "schooling", "min_age": 19, "tags": ["tertiary"]}` | If the age is under 19, options of that dimension with one of these tags are not allowed. |
| `{"dimension": "career_stage", "years_tag_start_age": 15}` | A `years:N` tag (N years of experience) on an option of that dimension requires an age of at least 15 + N. |

Default guards (when `age_guards` is absent; applied to those of the following dimensions that the dictionary has): under 19, no value for `university`, `major`, `minor` and no `education_stage` option tagged `tertiary` or `tertiary_completed`; under 16, no value for `career_stage`, `industry`, `job_family`, `job_role`; a `years:N` tag on `career_stage` requires an age of at least 15 + N; a `long_career` tag requires an age of at least 30.
When `age_guards` is present, only the declared guards are used, in place of the default guards.

In a dictionary that declares `age_guards`, the guards are also enforced while drawing: a persona whose combination breaks a guard is drawn again (policy value `max_persona_attempts`, 50 by default).
If no attempt satisfies the guards, the candidate with the fewest violations is returned; on a tie, the earliest one. A record `{"constraint": "age_guards", "violations": [...], "attempts": 50, "reason": ..., "persona_id": ...}` is added to `relaxations` in the result, so the failure is never silent.
Drawing again makes young ages rarer. To keep the age and make only that dimension "not applicable", put the same condition in the `applicability_rules` of the dimension or its options (`age_min` and so on). The guard is the second barrier for when that rule is missing.
The number of violations is the number of entries in `violations`. Candidates are compared by number of violations first; groups of several personas are compared by the sum of their violations.
Among candidates or groups with the same non-zero number of violations, the earliest is chosen. When there are no violations, the usual diversity and similarity criteria apply.
`attempts` is the limit of attempts for one candidate. The number of candidates (`candidates_per_slot`) and the limit of attempts for a group (`max_cohort_attempts`) are separate.
The library returns the violating candidate together with the record; the CLI prints the violation instead of the persona and exits with code 1.
The default guards (in a dictionary that does not declare `age_guards`) do not cause drawing again; they are only checked after drawing.

Known effect: on a small example dictionary in which `job_family` is a required dimension (`"nullable": false`, no `age_min` rule), counting seeds 1–200 with 5 personas each (1,000 personas), there were 304 personas aged 7–15 without `age_guards` and 0 with `[{"dimension": "job_family", "min_age": 16}]`. The dictionary and the steps to build it are in [CONTRIBUTING.md](../CONTRIBUTING.md). These counts are not estimates of any real population.

When `history` is omitted, `None` or `[]`, no `revisit` record is added to the result.
When a non-empty history is given, the record is kept as before, including when the history only has combinations outside the recent window.
`sampling.requested_mode` and `sampling.mode` are present whether or not this record is omitted.

Example:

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

### Group (an entry of `groups`)

| Field | Required | Description |
|---|---|---|
| `group_id` | yes | Lower-case letters, digits and underscores (`^[a-z][a-z0-9_]*$`). Must be unique. |
| `labels_by_locale` | yes | `{"ko": "...", "en": "..."}` — `ko` and `en` are required. Other languages may be added. |

### Dimension (an entry of `dimensions`)

| Field | Required | Description |
|---|---|---|
| `dimension_id` | yes | Lower-case letters, digits and underscores. Must be unique. It is also the name of the options file. |
| `group_id` | yes | A group listed in `groups`. |
| `labels_by_locale` | yes | Name of the dimension. `ko` and `en` are required. |
| `value_type` | yes | `"categorical"` (one of the options) or `"range"` (an integer range — age, years of experience, commute time and so on). |
| `range` | yes for `range` | `{"min": 7, "max": 90}` — the whole range of the dimension. |
| `value_format_by_locale` | no (`range` only) | Display format (unit) of the range value. `{"ko": "{value}년", "en": "{value} years"}` — `ko` and `en` are required and each text must contain `{value}`. The default is `{value}세` / `{value} years old`. Not allowed on a categorical dimension. |
| `parent_dimension` | yes | The ID of the dimension this one depends on, or `null`. For a dependent dimension, only options whose `parent_id` is the option drawn for the parent dimension are candidates. |
| `nullable` | yes | If `true`, the dimension can be "not applicable" (when its conditions are not met or there is no candidate). If `false` and nothing can be drawn, the persona is drawn again. |
| `null_weight` | no | 0–1. Even when the dimension applies, it is left "not applicable" with this probability (only when `nullable`). |
| `sampling_order` | yes | Integer, 0 or greater. Smaller numbers are drawn first. A dimension that a rule refers to must be drawn before the one with the rule. |
| `prompt_priority` | yes | 1–3. Priority when choosing `prompt_attributes` (the attributes put into a prompt first). 1 comes first. |
| `applicability_rules` | yes | Conditions for this dimension to apply (see "Rules" below). `{}` for none. |
| `version` | yes | The dictionary version in which this definition was added or changed. |
| `active` | yes | If `false`, the dimension is not drawn. An active dimension needs at least one active option. |
| `target_count` | no | Target number of options (an integer, for reference). Has no effect on drawing. |

## options/<dimension_id>.json

`{"dimension_id": "<same ID as the file name>", "options": [...]}`

### Option (an entry of `options`)

| Field | Required | Description |
|---|---|---|
| `dimension_id` | yes | The dimension ID, same as the file name. |
| `option_id` | yes | Of the form `<dimension_id>.<name>`. Must be unique in the whole dictionary. The name may contain letters, digits, `_`, `.` and `-`. |
| `parent_id` | yes | The `option_id` of the parent option, or `null`. (1) If the dimension has a `parent_dimension`, an option of that dimension (required). (2) Otherwise, a grouping option in the same dimension. An option that is the parent of another option in the same dimension is a **group heading** and is never drawn. |
| `labels_by_locale` | yes | Display name. `ko` and `en` are required. A label is a single line: line breaks and other control characters are rejected (labels are put into prompts line by line). |
| `tags` | yes | List of strings. Rules refer to them. `[]` for none. |
| `applicability_rules` | yes | Conditions under which this option can be chosen. `{}` for none. |
| `range` | yes for a `range` dimension | `{"min": 7, "max": 12}` — a band. The active bands must cover the dimension's range with no gap and no overlap. Not allowed on a categorical dimension. |
| `source_url` | yes | Address of the public source that was used, or `null`. |
| `license` | yes | Terms of use of this item (must not be an empty string). Items written for this project use `"CC0-1.0 (project-authored)"`. |
| `version` | yes | The dictionary version in which this item was added or changed. |
| `active` | yes | If `false`, the option is not drawn (turn an option off instead of deleting it). |
| `provenance` | yes | `"authored"` (written for the dictionary), `"public_standard"` (a public classification) or `"imported"` (imported material). |

## Rules (`applicability_rules`)

| Key | Value | Meaning |
|---|---|---|
| `age_min` | integer | Only when the age (the value of the age dimension — `age` by default, changed with `sampling.age_dimension`) is at least this value. |
| `age_max` | integer | Only when the age is at most this value. |
| `requires_tags` | `{"<dimension_id>": ["tag", ...]}` | Only when the option drawn for that dimension has one of these tags. |
| `excludes_tags` | `{"<dimension_id>": ["tag", ...]}` | Excluded when the option drawn for that dimension has one of these tags. |

A dimension that a rule refers to must have a smaller `sampling_order` (be drawn earlier). Validation fails if a referenced dimension or tag is not in the dictionary.
It also fails if `age_min` is greater than `age_max`, and if `age_min` / `age_max` is used in a dictionary without a (range) age dimension, because such a rule could never be satisfied.

## blocklist.json (optional)

| Field | Description |
|---|---|
| `forbidden_fields` | List of field names that an option record must not have. |
| `terms` | Strings that must not appear in a label (case-insensitive, substring match). |
| `patterns` | List of regular expressions that a label must not match. |

A label that hits the blocklist fails validation; if one is hit while drawing, drawing stops with an error.

## Values in a drawn result

Each value in `attributes` is one of three things: an option ID string, a range value `{"min": 34, "max": 34}` (one integer of a range dimension — `min` and `max` are equal), or `null` (not applicable).
