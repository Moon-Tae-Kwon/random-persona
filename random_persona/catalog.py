"""Dictionary loader and validator.

Dictionary directory layout:
    manifest.json                 dictionary version and languages, (optional) "sampling" — which of this dictionary's
                                  dimensions are the age, diversity axes, etc.
    dimensions.json               group and dimension definitions
    options/<dimension ID>.json   one file per dimension (list of options)
    blocklist.json                (optional) blocklist that prevents reproducing real people

The validation result is a list of Issue(file, item, reason) — which item in which file is wrong, and why.
See docs/DICTIONARY-SCHEMA.md for a description of the format.
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import schema_check
from .blocklist import check_fields, check_text

SCHEMA_DIR = Path(__file__).resolve().parent / "schema"
STARTER_CATALOG_DIR = Path(__file__).resolve().parent / "starter_catalog"
FULL_CATALOG_DIR = Path(__file__).resolve().parent / "catalog"
# Bundled dictionaries by name. "full" is the default; "starter" is a small 8-dimension example to copy when writing your own.
BUNDLED_CATALOGS = {"full": FULL_CATALOG_DIR, "starter": STARTER_CATALOG_DIR}
DEFAULT_CATALOG = "full"
CATALOG_ENV = "RANDOM_PERSONA_CATALOG"   # bundled name or a directory path; used when no catalog is given
RULE_TAG_KEYS = ("requires_tags", "excludes_tags")
DIMENSIONS_FILE = "dimensions.json"
MANIFEST_FILE = "manifest.json"
BLOCKLIST_FILE = "blocklist.json"
# Dictionary strings are put into prompts line by line: one that carries its own line breaks could smuggle in
# instructions. Checked: every label, the dictionary version, range display formats and tags. (U+FFFE / U+FFFF are
# not allowed in XML, which the SVG card is.)
_CONTROL = re.compile("[\\x00-\\x1f\\x7f\\u0085\\u2028\\u2029\\ufffe\\uffff]")
_ONE_LINE = "must be a single line without control characters"
SAMPLING_KEY = "sampling"
AGE_DIMENSION = "age"     # the age dimension when the dictionary does not declare a different one via sampling.age_dimension


@dataclass(frozen=True)
class Issue:
    """One validation issue: file path relative to the dictionary directory, the item inside it, and the reason."""

    file: str
    item: str
    reason: str

    def __str__(self) -> str:
        return f"{self.file}: {self.item}: {self.reason}"


class CatalogError(ValueError):
    """The dictionary is invalid. issues holds the list of violations."""

    def __init__(self, issues: list[Issue]):
        super().__init__(f"{len(issues)} dictionary problem(s); first: {issues[0]}")
        self.issues = issues


@dataclass
class Catalog:
    """A dictionary loaded into memory. dimensions/options are dicts holding the records exactly as they are in the files."""

    dictionary_version: str
    groups: list[dict]
    dimensions: list[dict]
    options: list[dict]
    manifest: dict = field(default_factory=dict)
    blocklist: dict = field(default_factory=dict)
    root: Path | None = None

    def __post_init__(self) -> None:
        self._dims = {d["dimension_id"]: d for d in self.dimensions}
        self._opts = {o["option_id"]: o for o in self.options}
        self._by_dim: dict[str, list[dict]] = {d: [] for d in self._dims}
        for o in self.options:
            self._by_dim.setdefault(o["dimension_id"], []).append(o)
        self._selectable: dict[str, list[dict]] = {}
        self._active_dims: list[dict] | None = None
        self._inner_parents = {
            o["parent_id"] for o in self.options
            if o.get("parent_id") and o["parent_id"] in self._opts
            and self._opts[o["parent_id"]]["dimension_id"] == o["dimension_id"]
        }

    @property
    def sampling(self) -> dict:
        """The values the dictionary itself declares under "sampling" in manifest.json (an empty dict when nothing is declared — the code defaults are used)."""
        return self.manifest.get(SAMPLING_KEY) or {}

    def dimension(self, dimension_id: str) -> dict:
        return self._dims[dimension_id]

    def has_dimension(self, dimension_id: str) -> bool:
        return dimension_id in self._dims

    def option(self, option_id: str) -> dict | None:
        return self._opts.get(option_id)

    def options_for(self, dimension_id: str, active_only: bool = True) -> list[dict]:
        opts = self._by_dim.get(dimension_id, [])
        return [o for o in opts if o["active"]] if active_only else list(opts)

    def is_group_node(self, option_id: str) -> bool:
        """Whether this is the parent of another option in the same dimension (= a group node). Group nodes are never drawn."""
        return option_id in self._inner_parents

    def selectable_options(self, dimension_id: str) -> list[dict]:
        if dimension_id not in self._selectable:
            self._selectable[dimension_id] = [o for o in self.options_for(dimension_id) if not self.is_group_node(o["option_id"])]
        return list(self._selectable[dimension_id])

    def active_dimensions(self) -> list[dict]:
        if self._active_dims is None:
            self._active_dims = sorted((d for d in self.dimensions if d["active"]), key=lambda d: (d["sampling_order"], d["dimension_id"]))
        return list(self._active_dims)


def resolve_catalog_dir(root: str | Path | None = None) -> Path:
    """Directory of the dictionary to read: a bundled name ("full", "starter"), a path, or — when nothing is given —
    the RANDOM_PERSONA_CATALOG environment variable, falling back to the bundled full dictionary."""
    if root is None or root == "":
        root = os.environ.get(CATALOG_ENV) or DEFAULT_CATALOG
    if isinstance(root, str) and root in BUNDLED_CATALOGS:
        return BUNDLED_CATALOGS[root]
    return Path(root)


def load_catalog(root: str | Path | None = None) -> Catalog:
    """Read and validate a dictionary. Raises CatalogError if there is even one violation.

    root: path to a dictionary directory, or the name of a dictionary bundled in the package ("full" · "starter").
    If omitted, RANDOM_PERSONA_CATALOG; if that is unset too, "full"."""
    catalog, issues = read_catalog(root)
    if issues:
        raise CatalogError(issues)
    return catalog


def validate_dir(root: str | Path | None = None) -> list[Issue]:
    """List of violations in a dictionary directory (empty list = valid)."""
    return read_catalog(root)[1]


def read_catalog(root: str | Path | None = None) -> tuple[Catalog | None, list[Issue]]:
    root = resolve_catalog_dir(root)
    if not root.is_dir():
        return None, [Issue(str(root), "(directory)", "dictionary directory not found")]
    issues: list[Issue] = []
    schemas = {name: json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))
               for name in ("group", "dimension", "option", "sampling")}

    manifest = _read_json(root, MANIFEST_FILE, issues)
    if manifest is not None and not (isinstance(manifest, dict) and isinstance(manifest.get("dictionary_version"), str)
                                     and manifest["dictionary_version"]):
        issues.append(Issue(MANIFEST_FILE, "dictionary_version", "must be a non-empty string"))
    if isinstance(manifest, dict) and SAMPLING_KEY in manifest:
        issues.extend(Issue(MANIFEST_FILE, SAMPLING_KEY, e.removeprefix("$: ").removeprefix("$."))
                      for e in schema_check.validate(manifest[SAMPLING_KEY], schemas["sampling"]))

    groups, dimensions = _read_dimensions(root, schemas, issues)
    options, sources = _read_options(root, schemas, issues)

    blocklist: Any = {}
    if (root / BLOCKLIST_FILE).exists():
        blocklist = _read_json(root, BLOCKLIST_FILE, issues)
        if blocklist is not None:
            issues.extend(_check_blocklist_shape(blocklist))
    if issues:  # if any record is malformed, do not go on to the reference checks (checking on top of a malformed shape produces misleading errors)
        return None, issues

    catalog = Catalog(dictionary_version=manifest["dictionary_version"], groups=groups, dimensions=dimensions,
                      options=options, manifest=manifest, blocklist=blocklist, root=root)
    issues = _check_references(catalog, sources)
    return (None if issues else catalog), issues


# ---- file reading + record shape ----------------------------------------------
def _read_json(root: Path, rel: str, issues: list[Issue]) -> Any:
    try:
        return json.loads((root / rel).read_text(encoding="utf-8"))
    except FileNotFoundError:
        issues.append(Issue(rel, "(file)", "file not found"))
    except json.JSONDecodeError as exc:
        issues.append(Issue(rel, f"line {exc.lineno} column {exc.colno}", f"invalid JSON: {exc.msg}"))
    except (OSError, UnicodeDecodeError) as exc:
        issues.append(Issue(rel, "(file)", f"cannot read: {exc}"))
    return None


def _records(data: Any, key: str, rel: str, issues: list[Issue]) -> list:
    if not isinstance(data, dict) or not isinstance(data.get(key), list):
        issues.append(Issue(rel, key, f"file must be an object with a '{key}' list"))
        return []
    return data[key]


def _check_record(record: Any, schema: dict, rel: str, kind: str, id_key: str, index: int, issues: list[Issue]) -> bool:
    name = record.get(id_key) if isinstance(record, dict) else None
    item = f"{kind} {name}" if isinstance(name, str) and name else f"{kind}s[{index}]"
    errors = schema_check.validate(record, schema)
    issues.extend(Issue(rel, item, e.removeprefix("$: ").removeprefix("$.")) for e in errors)
    return not errors


def _read_dimensions(root: Path, schemas: dict, issues: list[Issue]) -> tuple[list[dict], list[dict]]:
    data = _read_json(root, DIMENSIONS_FILE, issues)
    if data is None:
        return [], []
    groups = [g for i, g in enumerate(_records(data, "groups", DIMENSIONS_FILE, issues))
              if _check_record(g, schemas["group"], DIMENSIONS_FILE, "group", "group_id", i, issues)]
    dimensions = [d for i, d in enumerate(_records(data, "dimensions", DIMENSIONS_FILE, issues))
                  if _check_record(d, schemas["dimension"], DIMENSIONS_FILE, "dimension", "dimension_id", i, issues)]
    return groups, dimensions


def _read_options(root: Path, schemas: dict, issues: list[Issue]) -> tuple[list[dict], dict[str, str]]:
    options: list[dict] = []
    sources: dict[str, str] = {}
    if not (root / "options").is_dir():
        issues.append(Issue("options/", "(directory)", "directory not found"))
        return options, sources
    for path in sorted((root / "options").glob("*.json")):
        rel = f"options/{path.name}"
        data = _read_json(root, rel, issues)
        if data is None:
            continue
        records = _records(data, "options", rel, issues)
        if isinstance(data, dict) and data.get("dimension_id") != path.stem:
            issues.append(Issue(rel, "dimension_id", f"must equal the file name '{path.stem}' (one file per dimension)"))
        for i, record in enumerate(records):
            if not _check_record(record, schemas["option"], rel, "option", "option_id", i, issues):
                continue
            if record["dimension_id"] != path.stem:
                issues.append(Issue(rel, f"option {record['option_id']}", f"dimension_id '{record['dimension_id']}' does not match the file name '{path.stem}'"))
                continue
            if record["option_id"] in sources:
                issues.append(Issue(rel, f"option {record['option_id']}", f"duplicated (also in {sources[record['option_id']]})"))
                continue
            sources[record["option_id"]] = rel
            options.append(record)
    return options, sources


def _check_blocklist_shape(blocklist: Any) -> list[Issue]:
    if not isinstance(blocklist, dict):
        return [Issue(BLOCKLIST_FILE, "(file)", "must be an object")]
    issues = []
    for key in ("forbidden_fields", "terms", "patterns"):
        values = blocklist.get(key, [])
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            issues.append(Issue(BLOCKLIST_FILE, key, "must be a list of strings"))
        elif key == "patterns":
            for i, pattern in enumerate(values):
                try:
                    re.compile(pattern)
                except re.error as exc:
                    issues.append(Issue(BLOCKLIST_FILE, f"patterns[{i}]", f"invalid regular expression: {exc}"))
    return issues


# ---- referential integrity (only when every record is well-formed) ------------
def _check_references(catalog: Catalog, sources: dict[str, str]) -> list[Issue]:
    issues: list[Issue] = []

    def dim_issue(dimension_id: str, reason: str) -> None:
        issues.append(Issue(DIMENSIONS_FILE, f"dimension {dimension_id}", reason))

    group_ids = Counter(g["group_id"] for g in catalog.groups)
    for dup, n in group_ids.items():
        if n > 1:
            issues.append(Issue(DIMENSIONS_FILE, f"group {dup}", f"duplicated {n} times"))
    dim_ids = Counter(d["dimension_id"] for d in catalog.dimensions)
    for dup, n in dim_ids.items():
        if n > 1:
            dim_issue(dup, f"duplicated {n} times")
    for dim in catalog.dimensions:
        did = dim["dimension_id"]
        if dim["group_id"] not in group_ids:
            dim_issue(did, f"unknown group_id {dim['group_id']} (add it to 'groups' first)")
        if dim["value_type"] == "range" and "range" not in dim:
            dim_issue(did, "range dimension without range")
        if dim["value_type"] != "range" and "value_format_by_locale" in dim:
            dim_issue(did, "value_format_by_locale on a categorical dimension (it is the display format of a range value)")
        if dim["parent_dimension"] and dim["parent_dimension"] not in dim_ids:
            dim_issue(did, f"unknown parent_dimension {dim['parent_dimension']}")
        for reason in _check_rules(dim["applicability_rules"], catalog):
            dim_issue(did, reason)
        if dim["active"] and not catalog.options_for(did):
            dim_issue(did, f"no active option (add options/{did}.json with at least one active option)")

    for opt in catalog.options:
        oid, did = opt["option_id"], opt["dimension_id"]
        rel = sources[oid]

        def opt_issue(reason: str) -> None:
            issues.append(Issue(rel, f"option {oid}", reason))

        if did not in dim_ids:
            opt_issue(f"unknown dimension {did} (define it in {DIMENSIONS_FILE} first)")
            continue
        dim = catalog.dimension(did)
        if not oid.startswith(did + "."):
            opt_issue(f"option_id must start with '{did}.'")
        for hit in check_fields(opt, catalog.blocklist):
            opt_issue(f"forbidden {hit}")
        for reason in _check_parent(opt, dim, catalog) + _check_rules(opt["applicability_rules"], catalog):
            opt_issue(reason)
        if dim["value_type"] == "range":
            rng, bounds = opt.get("range"), dim.get("range")
            if not rng:
                opt_issue("option of a range dimension needs a range")
            elif bounds and not (bounds["min"] <= rng["min"] <= rng["max"] <= bounds["max"]):
                opt_issue(f"range {rng} outside dimension range {bounds}")
        elif "range" in opt:
            opt_issue("range on a categorical dimension")
        for locale, text in opt["labels_by_locale"].items():
            for hit in check_text(text, catalog.blocklist):
                opt_issue(f"label[{locale}] hits the blocklist ({hit})")
            if _CONTROL.search(text):
                opt_issue(f"label[{locale}] {_ONE_LINE}")
        if any(_CONTROL.search(tag) for tag in opt["tags"]):
            opt_issue(f"tags: each tag {_ONE_LINE}")
    for kind, records, key in (("group", catalog.groups, "group_id"), ("dimension", catalog.dimensions, "dimension_id")):
        for record in records:
            texts = [(f"label[{locale}]", text) for locale, text in record["labels_by_locale"].items()]
            texts += [(f"value_format_by_locale[{locale}]", text) for locale, text in (record.get("value_format_by_locale") or {}).items()]
            for where, text in texts:
                if isinstance(text, str) and _CONTROL.search(text):
                    issues.append(Issue(DIMENSIONS_FILE, f"{kind} {record[key]}", f"{where} {_ONE_LINE}"))
    if _CONTROL.search(catalog.dictionary_version):
        issues.append(Issue(MANIFEST_FILE, "dictionary_version", _ONE_LINE))
    for did, reason in _check_range_cover(catalog):
        dim_issue(did, reason)
    issues.extend(Issue(MANIFEST_FILE, f"{SAMPLING_KEY}.{item}", reason) for item, reason in _check_sampling(catalog))
    return issues


def _check_parent(opt: dict, dim: dict, catalog: Catalog) -> list[str]:
    pid, oid = opt["parent_id"], opt["option_id"]
    parent_dim = dim["parent_dimension"]
    if pid is None:
        return [f"parent_id required (parent_dimension={parent_dim})"] if parent_dim else []
    parent = catalog.option(pid)
    if parent is None:
        return [f"parent_id {pid} not found"]
    allowed = parent_dim or dim["dimension_id"]
    if parent["dimension_id"] != allowed:
        return [f"parent {pid} must belong to dimension {allowed}"]
    if pid == oid:
        return ["parent_id points to itself"]
    return []


def age_dimension(catalog: Catalog) -> str:
    """ID of the dimension that the age rules (age_min, age_max) and the age guards are based on.

    Rule evaluation asks this millions of times, so the answer is remembered on the catalog object: what a dictionary
    declares does not change once it is loaded. Catalog-like objects that cannot hold the note are simply asked again."""
    try:
        return catalog._age_dimension_id
    except AttributeError:
        pass
    value = catalog.sampling.get("age_dimension", AGE_DIMENSION)
    try:
        catalog._age_dimension_id = value
    except (AttributeError, TypeError):
        pass
    return value


def declared_age_guards(catalog: Catalog):
    """The age guards the dictionary declares (sampling.age_guards), or None when it declares none. Remembered on the
    catalog object for the same reason as age_dimension()."""
    try:
        return catalog._declared_age_guards
    except AttributeError:
        pass
    guards = catalog.sampling.get("age_guards")
    try:
        catalog._declared_age_guards = guards
    except (AttributeError, TypeError):
        pass
    return guards


def _has_age_dimension(catalog: Catalog) -> bool:
    age_id = age_dimension(catalog)
    return catalog.has_dimension(age_id) and catalog.dimension(age_id)["value_type"] == "range"


def _check_rules(rules: dict, catalog: Catalog) -> list[str]:
    errors = []
    if "age_min" in rules and "age_max" in rules and rules["age_min"] > rules["age_max"]:
        errors.append("applicability_rules: age_min > age_max")
    if ("age_min" in rules or "age_max" in rules) and not _has_age_dimension(catalog):
        errors.append(f"applicability_rules: age_min/age_max need an age dimension, but there is no range dimension "
                      f"'{age_dimension(catalog)}' (name yours in {MANIFEST_FILE} \"{SAMPLING_KEY}\": {{\"age_dimension\": ...}})")
    for key in RULE_TAG_KEYS:
        for did, tags in (rules.get(key) or {}).items():
            if not catalog.has_dimension(did):
                errors.append(f"applicability_rules: {key} references unknown dimension {did}")
                continue
            known = {t for o in catalog.options_for(did, active_only=False) for t in o["tags"]}
            errors.extend(f"applicability_rules: {key} references unknown tag {did}:{tag}" for tag in tags if tag not in known)
    return errors


def _check_range_cover(catalog: Catalog) -> list[tuple[str, str]]:
    """Whether the active bands of a range dimension cover the dimension's range with no overlaps and no gaps."""
    errors = []
    for dim in catalog.dimensions:
        if dim["value_type"] != "range" or "range" not in dim:
            continue
        did = dim["dimension_id"]
        bands = sorted((o["range"]["min"], o["range"]["max"]) for o in catalog.options_for(did) if o.get("range"))
        if not bands:
            continue
        expect = dim["range"]["min"]
        for lo, hi in bands:
            if lo != expect:
                errors.append((did, f"range bands gap/overlap at {lo} (expected {expect})"))
            expect = hi + 1
        if expect != dim["range"]["max"] + 1:
            errors.append((did, f"range bands end at {expect - 1}, expected {dim['range']['max']}"))
    return errors


# ---- the "sampling" declaration in manifest.json (its shape is checked first by schema/sampling.schema.json) ----------
def _check_sampling(catalog: Catalog) -> list[tuple[str, str]]:
    """Whether the dimensions and tags the declaration points to actually exist in the dictionary.
    If they do not, that behaviour would silently drop out, so it is reported here."""
    sampling = catalog.sampling
    errors: list[tuple[str, str]] = []

    def known(item: str, dimension_id: str, value_type: str | None = None) -> bool:
        if not catalog.has_dimension(dimension_id):
            errors.append((item, f"unknown dimension {dimension_id}"))
            return False
        if value_type and catalog.dimension(dimension_id)["value_type"] != value_type:
            errors.append((item, f"dimension {dimension_id} must be a {value_type} dimension"))
            return False
        return True

    def tags_of(dimension_id: str) -> set[str]:
        return {t for o in catalog.options_for(dimension_id, active_only=False) for t in o["tags"]}

    if "age_dimension" in sampling:
        known("age_dimension", sampling["age_dimension"], "range")
    axes = sampling.get("diversity_axes", [])
    for dimension_id in axes:
        known("diversity_axes", dimension_id)
    for dup, n in Counter(axes).items():
        if n > 1:
            errors.append(("diversity_axes", f"dimension {dup} listed {n} times"))

    seen: set[str] = set()
    for i, rule in enumerate(sampling.get("tag_affinity", [])):
        item = f"tag_affinity[{i}]"
        if rule["dimension"] in seen:
            errors.append((item, f"dimension {rule['dimension']} already has a tag_affinity entry"))
        seen.add(rule["dimension"])
        if not (known(item, rule["dimension"], "categorical") & known(item, rule["follows"], "categorical")):
            continue
        dim, followed = catalog.dimension(rule["dimension"]), catalog.dimension(rule["follows"])
        if followed["sampling_order"] >= dim["sampling_order"]:
            errors.append((item, f"{rule['follows']} must be sampled before {rule['dimension']} (smaller sampling_order)"))
        names = {t[len(rule["tag_prefix"]):] for t in tags_of(rule["follows"]) if t.startswith(rule["tag_prefix"])}
        targets = {o["option_id"].split(".", 1)[1] for o in catalog.options_for(rule["dimension"], active_only=False)}
        if not names:
            errors.append((item, f"no option of {rule['follows']} has a tag starting with '{rule['tag_prefix']}'"))
        errors.extend((item, f"tag {rule['tag_prefix']}{name} of {rule['follows']} points to no option {rule['dimension']}.{name}")
                      for name in sorted(names - targets))

    guards = sampling.get("age_guards", [])
    if guards and not _has_age_dimension(catalog):
        errors.append(("age_guards", f"age guards need an age dimension, but there is no range dimension '{age_dimension(catalog)}'"))
    for i, guard in enumerate(guards):
        item = f"age_guards[{i}]"
        if ("min_age" in guard) == ("years_tag_start_age" in guard):
            errors.append((item, "needs exactly one of min_age / years_tag_start_age"))
        if "tags" in guard and "min_age" not in guard:
            errors.append((item, "tags can only be used together with min_age"))
        if known(item, guard["dimension"], "categorical"):
            errors.extend((item, f"unknown tag {guard['dimension']}:{tag}")
                          for tag in guard.get("tags", []) if tag not in tags_of(guard["dimension"]))
    return errors
