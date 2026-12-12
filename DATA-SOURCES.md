# Data sources and licences

The dictionaries in `random_persona/catalog` (full: 66 dimensions, 5,269 options) and
`random_persona/starter_catalog` (starter: 8 dimensions, 51 options) are what personas are drawn from.
Every option record carries its own `provenance`, `license` and `source_url` fields; this file is the summary.

## Project-authored data: CC0-1.0

4,776 of the 5,269 options in the full dictionary, and all 51 in the starter dictionary, were written for this
project (`"provenance": "authored"`). They are dedicated to the public domain under
[CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/). So are all Korean and English labels and all tags,
except the English group titles noted under ISCO-08 below.

## Public standards used as identifiers or structure

493 options (`"provenance": "public_standard"`) take their identifier, and in one case their structure and titles,
from an international standard. Nothing is copied from these standards beyond what is listed.

| Dimension(s) | Options | Standard | What is used | Reference |
|---|---|---|---|---|
| `country` | 200 | ISO 3166-1 | The alpha-2 code as the option identifier (`country.VN`). Names and tags are project-authored. | <https://www.iso.org/iso-3166-country-codes.html> |
| `language` | 100 | ISO 639-1 | The two-letter code as the option identifier (`language.th`). Names are project-authored. | <https://www.loc.gov/standards/iso639-2/php/code_list.php> |
| `main_occupation_group`, `main_occupation_subgroup`, `main_occupation_minor`, `parental_occupation_group` | 193 | ILO ISCO-08, International Standard Classification of Occupations (International Labour Organization) | Group codes (as tags `isco:NN` and in identifiers), the three-level structure, and the English group titles. Korean labels are project-authored. | <https://www.ilo.org/public/english/bureau/stat/isco/isco08/> |

In addition, the 10 top-level groups of the `major` dimension follow the
broad fields of UNESCO ISCED-F 2013 as a structural reference; the detailed majors and all labels are
project-authored. Reference: <https://uis.unesco.org/en/topic/international-standard-classification-education-isced>

These standards belong to their publishers (ISO, ILO, UNESCO Institute for Statistics). They are credited here and
in each record. If you are a rights holder and believe something here goes beyond acceptable use, please open an
issue and it will be changed or removed.

## What the data is not

- It is not a population model. Options are drawn without regard to how common they are in the real world.
- It contains no real people, no names of real individuals and no personal data. `blocklist.json` and the
  validator reject fields and label patterns that would point at a real person.
- School and university options are categories ("Private teaching-focused university (category)"), never
  specific institutions.

## Adding data

Contributions to the dictionary are accepted under CC0-1.0. Write the entries yourself, or take them from a source
whose licence allows it and say so in the record's `source_url` and `license` fields and in this file.
See [CONTRIBUTING.md](CONTRIBUTING.md).
