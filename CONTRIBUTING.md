# Contributing

[한국어](CONTRIBUTING.ko.md)

`random-persona` draws random fictional personas from an attribute dictionary. **The more dimensions and options the dictionary has, the more varied the personas are.** Most contributions are edits to JSON files and need no knowledge of the code.

The file format is described in [docs/DICTIONARY-SCHEMA.md](docs/DICTIONARY-SCHEMA.md).

## Setup

- Python 3.9 or later. The package uses the standard library only, so there is nothing to install.
- From a checkout, run commands as `python3 -m random_persona <command>` in the repository root. If the package is installed, `random-persona <command>` is the same thing.
- Two dictionaries are bundled:
  - `random_persona/catalog` — name `full`, the default (85 dimensions). Contributions of options and dimensions go here.
  - `random_persona/starter_catalog` — name `starter`, a small 8-dimension example to copy when you write your own dictionary.
- `--catalog <directory|full|starter>` (alias `--catalog-dir`) chooses the dictionary. Without it, the environment variable `RANDOM_PERSONA_CATALOG` is used, and if that is not set, `full`.
- `--locale en|ko` chooses the output language. Without it, the environment variable `RANDOM_PERSONA_LOCALE` is used; if that is not set, Korean on a Korean system and English otherwise. The examples below pass `--locale en` so that the output is the same everywhere.
- Validation messages are in English regardless of the locale.

## Licensing of contributions

- Code is licensed under MIT. Dictionary data (the JSON files in `random_persona/catalog` and `random_persona/starter_catalog`) is dedicated to the public domain under CC0-1.0. See [LICENSE](LICENSE) and [LICENSE-DATA.md](LICENSE-DATA.md).
- By opening a pull request you agree that your code is contributed under MIT and your dictionary data under CC0-1.0.
- Dictionary data must be either written by you, or taken from an openly licensed source. In the second case, record the source in the `source_url` and `license` fields of each record and add the source to [DATA-SOURCES.md](DATA-SOURCES.md).

## Rules

1. **No real people.** Do not add names of people, expressions that point to a specific person, or profiles of actual individuals. Institutions such as universities and companies are written as a type or category, not by their real name.
2. **No stereotypes or demeaning labels.** An option describes one person's situation or taste. Generalisations such as "people from country X are ..." and labels that demean a sensitive attribute (nationality, religion, gender, disability, age and so on) are not accepted.
3. **Record the source and its terms of use.** Items you wrote yourself have `provenance: "authored"`. If you followed a public classification, use `provenance: "public_standard"` and put the source in `source_url` and its terms of use in `license`, and list it in [DATA-SOURCES.md](DATA-SOURCES.md). Do not add material whose terms of use you could not confirm.
4. **Traits do not depend on who someone is.** A rule may not make a trait (how someone decides, talks, trusts, pays, uses a device ...) more or less likely because of country, culture, language, migration, disability or generation. `tests/test_consistency.py` fails on such a rule. Rules are for combinations that contradict each other (a retired person who has just started a first job), not for what seems typical. For the same reason an attitude may not be limited by age: an age rule in an attitude dimension needs a law, an account or a payment behind it.
5. **Combinations that cannot go together are written down.** If your option contradicts an option of an earlier dimension, add an `excludes_tags` / `requires_tags` rule and list the pair in `tests/vectors/consistency.json`; the Python and JavaScript tests both read that file.
6. **Do not make it look like statistics.** This tool does not model any real population distribution. Do not add items that imitate rates or probabilities.

## The most common contribution: adding an option

Add one record to the `options` list in `random_persona/catalog/options/<dimension_id>.json`. For example, adding "Kite flying" to hobbies (`random_persona/catalog/options/hobby.json`):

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

Then:

1. Raise `dictionary_version` in `random_persona/catalog/manifest.json` (here `"0.2.0"` → `"0.2.1"`) and use that version in the `version` field of the records you added or changed.
2. Validate. Without `--catalog`, the bundled full dictionary is checked:

   ```console
   $ python3 -m random_persona validate
   OK: dictionary is valid
   ```

3. Regenerate the shared test vectors and run the tests (see [Tests](#tests)). A change to a bundled dictionary changes the personas drawn for a given seed, so the vectors have to be regenerated.

## Adding a dimension, step by step (worked example)

This example adds a "Favorite season" dimension to a copy of the starter dictionary. The steps are the same for the full dictionary in `random_persona/catalog`; a copy of the small one keeps the output short.

```console
$ cp -r random_persona/starter_catalog my-dictionary
```

### Step 1 — add the dimension definition to the `dimensions` list in `dimensions.json`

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

- `group_id` must be a group listed under `groups` in the same file. If you need a new group, add it to `groups` first.
- `sampling_order` is the order in which dimensions are drawn (smaller numbers first). A dimension that depends on the value of another dimension needs a larger number than that dimension.

### Step 2 — create `options/favorite_season.json`

The file name must be `<dimension_id>.json`.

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

### Step 3 — raise `dictionary_version` in `manifest.json`

`"0.1.0"` → `"0.1.1"`. Raise the version whenever the dictionary content changes. The version is part of the random seed, so it is expected that the same seed gives a different result with a different dictionary version. Records that you add or change carry that dictionary version in their `version` field.

### Step 4 — validate

```console
$ python3 -m random_persona validate --catalog my-dictionary
OK: dictionary is valid
```

If something is wrong, each problem is printed on one line as **file: item: reason**, and the command exits with code 1. For example, when `license` is missing from an option:

```console
$ python3 -m random_persona validate --catalog my-dictionary
options/favorite_season.json: option favorite_season.spring: missing required field 'license'
FAIL: 1 problem(s)
```

### Step 5 — draw a persona

```console
$ python3 -m random_persona sample --catalog my-dictionary --seed 3 --locale en
Fictional persona 1/1  [p_c81e19d727d8ff43]
  - Age: 59 years old
  - Living environment: Rural village
  - Job family: Healthcare
  - Daily pattern: Early bird
  - Hobby: Hiking
  - Digital proficiency: Uses basic features only
  - Thinking style: Big-picture
  - Value priority: Growth
  - Favorite season: Spring

seed 3 · dictionary 0.1.1
This persona is a fictional person assembled at random from an attribute dictionary. It does not model real population distributions or consumer statistics and does not reproduce any real person or real personal profile.
```

### Step 6 — open a pull request

In the description, state (1) what you added, (2) where it comes from (written by you, or the public source you used and its terms of use), and (3) the last line of the `validate` output.

## Adding a numeric dimension (a range dimension other than age)

A range dimension (`value_type: "range"`) is not only for age. It can hold any integer value, such as commute time or years of experience. This example adds "Commute (minutes)" to the same `my-dictionary`.

Add to the `dimensions` list in `dimensions.json`:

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

- `value_format_by_locale` is how the value is written. The drawn number replaces `{value}`. Without it, the value is written like an age (`{value}세` / `{value} years old`).

Create `options/commute_minutes.json`. The options of a range dimension are **bands**, and the bands must cover the dimension's range (0–120) with no gap and no overlap. One band is chosen first, then one integer inside it.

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

Validate, then draw:

```console
$ python3 -m random_persona validate --catalog my-dictionary
OK: dictionary is valid
$ python3 -m random_persona sample --catalog my-dictionary --seed 3 --locale en
Fictional persona 1/1  [p_cc826e4c1d2329fa]
  - Age: 59 years old
  - Living environment: Rural village
  - Job family: Healthcare
  - Daily pattern: Early bird
  - Hobby: Hiking
  - Digital proficiency: Uses basic features only
  - Thinking style: Big-picture
  - Value priority: Growth
  - Favorite season: Spring
  - Commute: 42 minutes

seed 3 · dictionary 0.1.1
This persona is a fictional person assembled at random from an attribute dictionary. It does not model real population distributions or consumer statistics and does not reproduce any real person or real personal profile.
```

## What the dictionary declares about itself (`sampling` in `manifest.json`, optional)

The engine treats certain dimensions specially in four ways: the dimension that age rules refer to, the axes used to judge diversity when several personas are drawn, an affinity that makes one dimension follow an earlier one (for example country → language), and guards that keep certain dimensions away from young ages. If the dictionary does not declare them, default dimension IDs are used (`age`, `country`, `language` and others — see the table in [docs/DICTIONARY-SCHEMA.md](docs/DICTIONARY-SCHEMA.md)), and where the dictionary has no dimension with that ID, that behaviour does not happen. **If your dictionary uses different dimension names, declare them in `manifest.json`.** `validate` reports any declared dimension or tag that the dictionary does not have.

Example: in `my-dictionary` from above, choose the diversity axes yourself and add a second barrier so that a job family is never attached to anyone under 16. Add `sampling` to `manifest.json`:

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

If a dimension name is wrong (for example `"diversity_axes": ["age", "thinking_style", "commute"]`):

```console
$ python3 -m random_persona validate --catalog my-dictionary
manifest.json: sampling.diversity_axes: unknown dimension commute
FAIL: 1 problem(s)
```

Declared `age_guards` are also enforced while drawing. When a combination breaks a guard (for example, under 16 with a job family), that persona is drawn again, up to 50 times by default. If no attempt satisfies the guards, the candidate with the fewest violations is returned (the earliest one on a tie) and an `age_guards` record is added to `relaxations` in the result. In that case the CLI prints the violation instead of the persona and exits with code 1 (details in [docs/DICTIONARY-SCHEMA.md](docs/DICTIONARY-SCHEMA.md)).

Be aware of the effect on the age distribution. Drawing again makes young ages rarer. Measured on `my-dictionary` with `job_family` changed to a required dimension (`"nullable": false`, `"applicability_rules": {}`), over seeds 1–200 with 5 personas each (1,000 personas): without `age_guards`, 304 personas were aged 7–15; with the `age_guards` above, 0. To keep young ages, give the dimension `"nullable": true` and `"applicability_rules": {"age_min": 16}`, as the starter dictionary does for `job_family`. With that rule in place the guard never has to draw again (316 personas aged 7–15 in the same measurement, none with a job family). These counts describe this example dictionary only; they are not estimates of any real population.

## Common validation messages

| Message | Meaning / how to fix |
|---|---|
| `missing required field 'x'` | The record has no field `x`. Required fields are written even when empty (`null`, `[]`, `{}`). |
| `unexpected field 'x'` | Only the defined fields are allowed (no name fields and the like). |
| `line N column M: invalid JSON: ...` | JSON syntax error. Look for a missing comma or quote near that line. |
| `must equal the file name '...' (one file per dimension)` | The file name and the file's `dimension_id` differ. |
| `option_id must start with '<dimension_id>.'` | Option IDs have the form `<dimension_id>.<name>`. |
| `unknown dimension ... (define it in dimensions.json first)` | There is an `options/` file but no definition of the dimension in `dimensions.json`. |
| `no active option (add options/<dimension_id>.json with at least one active option)` | The dimension is defined but has no active option. |
| `unknown group_id ... (add it to 'groups' first)` | The group is not listed under `groups`. |
| `parent_id ... not found` | The parent option it points to does not exist. |
| `range bands gap/overlap at N (expected M)` | The bands of a range dimension (age and so on) leave a gap or overlap. |
| `range bands end at N, expected M` | The bands do not reach the end of the dimension's range. |
| `'...' does not match pattern \{value\}` | A text in `value_format_by_locale` has no `{value}` placeholder. |
| `sampling.<item>: unknown dimension ...` | A dimension named under `sampling` in `manifest.json` is not in the dictionary. |
| `age_min/age_max need an age dimension, but there is no range dimension 'age' ...` | An age rule is used but there is no age dimension. Add a range dimension `age`, or name your age dimension in `sampling.age_dimension`. |
| `label[..] hits the blocklist (...)` | A label matches a form of expression that points to a real person. |
| `dictionary directory not found` | The path given to `--catalog` (or `RANDOM_PERSONA_CATALOG`) is not a directory. |

## Code contributions

- Standard library only. Do not add dependencies. The code must run on Python 3.9.
- The same seed must give the same result. Do not use the clock or the global random generator.
- A JavaScript port of the engine lives in `js/`. It must produce the same personas as the Python engine for the same seed. Both read the shared golden vectors in `tests/vectors/`.
- If a change is not meant to alter results, the personas for a given seed (IDs, attributes, labels, prompt attributes) and the `relaxations` records must stay the same. The golden vectors check this.

### Tests

```console
$ python3 -m pytest
$ node --test js/test/*.test.mjs
```

After any change to the engine or to a bundled dictionary, regenerate the golden vectors and commit them with the change:

```console
$ python3 scripts/gen_vectors.py
```
