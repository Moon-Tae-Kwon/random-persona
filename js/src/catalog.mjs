// Dictionary loader and validator.
//
// Dictionary directory layout:
//   manifest.json            dictionary version and locales, optional "sampling" declarations
//   dimensions.json          groups and dimension definitions
//   options/<dimension>.json one file per dimension (its options)
//   blocklist.json           optional blocklist against reproducing real people
//
// Validation returns a list of Issue(file, item, reason). The bundled dictionaries and the schemas are read from
// the Python package directory next to this one (random_persona/) — there is one copy of the data.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { checkFields, checkText } from './blocklist.mjs';
import { compareStrings, pyRepr } from './pyjson.mjs';
import { pyRegex } from './pyregex.mjs';
import { validate as schemaValidate } from './schema_check.mjs';

const DATA_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'random_persona');
export const SCHEMA_DIR = path.join(DATA_ROOT, 'schema');
// Bundled dictionaries by name. "full" is the default; "starter" is a small example to copy when writing your own.
export const BUNDLED_CATALOGS = { full: path.join(DATA_ROOT, 'catalog'), starter: path.join(DATA_ROOT, 'starter_catalog') };
export const DEFAULT_CATALOG = 'full';
export const CATALOG_ENV = 'RANDOM_PERSONA_CATALOG';   // bundled name or a directory path; used when no catalog is given
const RULE_TAG_KEYS = ['requires_tags', 'excludes_tags'];
const DIMENSIONS_FILE = 'dimensions.json';
const MANIFEST_FILE = 'manifest.json';
const BLOCKLIST_FILE = 'blocklist.json';
// Dictionary strings are put into prompts line by line: one that carries its own line breaks could smuggle in
// instructions. Checked: every label, the dictionary version, range display formats and tags. (U+FFFE / U+FFFF are
// not allowed in XML.)
const CONTROL = /[\u0000-\u001f\u007f\u0085\u2028\u2029\ufffe\uffff]/;
const ONE_LINE = 'must be a single line without control characters';
const SAMPLING_KEY = 'sampling';
const AGE_DIMENSION = 'age';     // unless the dictionary names another one in sampling.age_dimension

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const has = (object, key) => Object.hasOwn(object, key);

/** One validation problem: file path relative to the dictionary directory, the item in it, and the reason. */
export class Issue {
  constructor(file, item, reason) {
    this.file = file;
    this.item = item;
    this.reason = reason;
  }

  toString() {
    return `${this.file}: ${this.item}: ${this.reason}`;
  }
}

/** The dictionary is not valid. `issues` holds the problems. */
export class CatalogError extends Error {
  constructor(issues) {
    super(`${issues.length} dictionary problem(s); first: ${issues[0]}`);
    this.name = 'CatalogError';
    this.issues = issues;
  }
}

/** A dictionary in memory. dimensions/options are the records of the files as they are. */
export class Catalog {
  constructor({ dictionary_version, groups, dimensions, options, manifest = {}, blocklist = {}, root = null }) {
    this.dictionary_version = dictionary_version;
    this.groups = groups;
    this.dimensions = dimensions;
    this.options = options;
    this.manifest = manifest;
    this.blocklist = blocklist;
    this.root = root;
    this._dims = new Map(dimensions.map((d) => [d.dimension_id, d]));
    this._opts = new Map(options.map((o) => [o.option_id, o]));
    this._byDim = new Map(dimensions.map((d) => [d.dimension_id, []]));
    for (const o of options) {
      if (!this._byDim.has(o.dimension_id)) this._byDim.set(o.dimension_id, []);
      this._byDim.get(o.dimension_id).push(o);
    }
    this._active = new Map();
    this._selectable = new Map();
    this._activeDims = null;
    this._ruleGroups = new Map();      // sampler cache: dimension -> [[rules, Set(option ids)], ...]
    this._ruleKeys = new Map();        // sampler cache: option id -> canonical text of its rules
    this._innerParents = new Set();
    for (const o of options) {
      const parent = o.parent_id ? this._opts.get(o.parent_id) : undefined;
      if (parent && parent.dimension_id === o.dimension_id) this._innerParents.add(o.parent_id);
    }
  }

  /** What the dictionary declares in manifest.json "sampling" (empty object when it declares nothing). */
  get sampling() {
    return this.manifest[SAMPLING_KEY] || {};
  }

  dimension(dimensionId) {
    const dim = this._dims.get(dimensionId);
    if (dim === undefined) throw new Error(`unknown dimension ${dimensionId}`);
    return dim;
  }

  hasDimension(dimensionId) {
    return this._dims.has(dimensionId);
  }

  option(optionId) {
    return this._opts.get(optionId) ?? null;
  }

  /** Options of a dimension in file order (do not modify the returned array). */
  optionsFor(dimensionId, activeOnly = true) {
    const all = this._byDim.get(dimensionId) || [];
    if (!activeOnly) return all;
    let active = this._active.get(dimensionId);
    if (active === undefined) {
      active = all.filter((o) => o.active);
      this._active.set(dimensionId, active);
    }
    return active;
  }

  /** Is this option the parent of another option of the same dimension (a group node)? Group nodes are never drawn. */
  isGroupNode(optionId) {
    return this._innerParents.has(optionId);
  }

  selectableOptions(dimensionId) {
    let list = this._selectable.get(dimensionId);
    if (list === undefined) {
      list = this.optionsFor(dimensionId).filter((o) => !this.isGroupNode(o.option_id));
      this._selectable.set(dimensionId, list);
    }
    return list;
  }

  /** Active dimensions in sampling order (do not modify the returned array). */
  activeDimensions() {
    if (this._activeDims === null) {
      this._activeDims = this.dimensions.filter((d) => d.active).sort(
        (a, b) => (a.sampling_order - b.sampling_order) || compareStrings(a.dimension_id, b.dimension_id));
    }
    return this._activeDims;
  }
}

/**
 * Directory of the dictionary to read: a bundled name ("full", "starter"), a path, or — when nothing is given —
 * the RANDOM_PERSONA_CATALOG environment variable, falling back to the bundled full dictionary.
 */
export function resolveCatalogDir(root = null) {
  let chosen = root;
  if (chosen === null || chosen === undefined || chosen === '') chosen = process.env[CATALOG_ENV] || DEFAULT_CATALOG;
  if (typeof chosen === 'string' && has(BUNDLED_CATALOGS, chosen)) return BUNDLED_CATALOGS[chosen];
  return String(chosen);
}

/** Read and validate a dictionary. Throws CatalogError when there is any problem. */
export function loadCatalog(root = null) {
  const [catalog, issues] = readCatalog(root);
  if (issues.length) throw new CatalogError(issues);
  return catalog;
}

/** Problems of a dictionary directory (empty list = valid). */
export function validateDir(root = null) {
  return readCatalog(root)[1];
}

export function readCatalog(root = null) {
  const dir = resolveCatalogDir(root);
  if (!isDirectory(dir)) return [null, [new Issue(dir, '(directory)', 'dictionary directory not found')]];
  let issues = [];
  const schemas = {};
  for (const name of ['group', 'dimension', 'option', 'sampling']) {
    schemas[name] = JSON.parse(fs.readFileSync(path.join(SCHEMA_DIR, `${name}.schema.json`), 'utf8'));
  }
  const strip = (message) => {
    let text = message;
    if (text.startsWith('$: ')) text = text.slice(3);
    if (text.startsWith('$.')) text = text.slice(2);
    return text;
  };

  const manifest = readJson(dir, MANIFEST_FILE, issues);
  if (manifest !== null && !(isObject(manifest) && typeof manifest.dictionary_version === 'string' && manifest.dictionary_version)) {
    issues.push(new Issue(MANIFEST_FILE, 'dictionary_version', 'must be a non-empty string'));
  }
  if (isObject(manifest) && has(manifest, SAMPLING_KEY)) {
    for (const e of schemaValidate(manifest[SAMPLING_KEY], schemas.sampling)) issues.push(new Issue(MANIFEST_FILE, SAMPLING_KEY, strip(e)));
  }

  const [groups, dimensions] = readDimensions(dir, schemas, issues, strip);
  const [options, sources] = readOptions(dir, schemas, issues, strip);

  let blocklist = {};
  if (fs.existsSync(path.join(dir, BLOCKLIST_FILE))) {
    blocklist = readJson(dir, BLOCKLIST_FILE, issues);
    if (blocklist !== null) issues.push(...checkBlocklistShape(blocklist));
  }
  // Records with a wrong shape: stop before the reference checks (checking on top of a wrong shape gives misleading errors).
  if (issues.length) return [null, issues];

  const catalog = new Catalog({ dictionary_version: manifest.dictionary_version, groups, dimensions, options, manifest, blocklist, root: dir });
  issues = checkReferences(catalog, sources);
  return [issues.length ? null : catalog, issues];
}

// ---- reading files + record shapes -----------------------------------------
function isDirectory(dir) {
  try {
    return fs.statSync(dir).isDirectory();
  } catch {
    return false;
  }
}

function readJson(root, rel, issues) {
  let text;
  try {
    text = fs.readFileSync(path.join(root, rel), 'utf8');
  } catch (error) {
    if (error && error.code === 'ENOENT') issues.push(new Issue(rel, '(file)', 'file not found'));
    else issues.push(new Issue(rel, '(file)', `cannot read: ${error.message}`));
    return null;
  }
  try {
    return JSON.parse(text);
  } catch (error) {
    issues.push(new Issue(rel, '(file)', `invalid JSON: ${error.message}`));
    return null;
  }
}

function records(data, key, rel, issues) {
  if (!isObject(data) || !Array.isArray(data[key])) {
    issues.push(new Issue(rel, key, `file must be an object with a '${key}' list`));
    return [];
  }
  return data[key];
}

function checkRecord(record, schema, rel, kind, idKey, index, issues, strip) {
  const name = isObject(record) ? record[idKey] : null;
  const item = typeof name === 'string' && name ? `${kind} ${name}` : `${kind}s[${index}]`;
  const errors = schemaValidate(record, schema);
  for (const e of errors) issues.push(new Issue(rel, item, strip(e)));
  return errors.length === 0;
}

function readDimensions(root, schemas, issues, strip) {
  const data = readJson(root, DIMENSIONS_FILE, issues);
  if (data === null) return [[], []];
  const groups = records(data, 'groups', DIMENSIONS_FILE, issues)
    .filter((g, i) => checkRecord(g, schemas.group, DIMENSIONS_FILE, 'group', 'group_id', i, issues, strip));
  const dimensions = records(data, 'dimensions', DIMENSIONS_FILE, issues)
    .filter((d, i) => checkRecord(d, schemas.dimension, DIMENSIONS_FILE, 'dimension', 'dimension_id', i, issues, strip));
  return [groups, dimensions];
}

function readOptions(root, schemas, issues, strip) {
  const options = [];
  const sources = new Map();
  const dir = path.join(root, 'options');
  if (!isDirectory(dir)) {
    issues.push(new Issue('options/', '(directory)', 'directory not found'));
    return [options, sources];
  }
  const names = fs.readdirSync(dir).filter((name) => name.endsWith('.json')).sort(compareStrings);
  for (const name of names) {
    const rel = `options/${name}`;
    const stem = name.slice(0, -'.json'.length);
    const data = readJson(root, rel, issues);
    if (data === null) continue;
    const list = records(data, 'options', rel, issues);
    if (isObject(data) && data.dimension_id !== stem) {
      issues.push(new Issue(rel, 'dimension_id', `must equal the file name '${stem}' (one file per dimension)`));
    }
    list.forEach((record, i) => {
      if (!checkRecord(record, schemas.option, rel, 'option', 'option_id', i, issues, strip)) return;
      if (record.dimension_id !== stem) {
        issues.push(new Issue(rel, `option ${record.option_id}`, `dimension_id '${record.dimension_id}' does not match the file name '${stem}'`));
        return;
      }
      if (sources.has(record.option_id)) {
        issues.push(new Issue(rel, `option ${record.option_id}`, `duplicated (also in ${sources.get(record.option_id)})`));
        return;
      }
      sources.set(record.option_id, rel);
      options.push(record);
    });
  }
  return [options, sources];
}

function checkBlocklistShape(blocklist) {
  if (!isObject(blocklist)) return [new Issue(BLOCKLIST_FILE, '(file)', 'must be an object')];
  const issues = [];
  for (const key of ['forbidden_fields', 'terms', 'patterns']) {
    const values = has(blocklist, key) ? blocklist[key] : [];
    if (!Array.isArray(values) || !values.every((v) => typeof v === 'string')) {
      issues.push(new Issue(BLOCKLIST_FILE, key, 'must be a list of strings'));
    } else if (key === 'patterns') {
      values.forEach((pattern, i) => {
        try {
          pyRegex(pattern);
        } catch (error) {
          issues.push(new Issue(BLOCKLIST_FILE, `patterns[${i}]`, `invalid regular expression: ${error.message}`));
        }
      });
    }
  }
  return issues;
}

function countBy(values) {
  const counts = new Map();
  for (const v of values) counts.set(v, (counts.get(v) || 0) + 1);
  return counts;
}

// ---- reference integrity (only when every record has the right shape) -------
function checkReferences(catalog, sources) {
  const issues = [];
  const dimIssue = (dimensionId, reason) => issues.push(new Issue(DIMENSIONS_FILE, `dimension ${dimensionId}`, reason));

  const groupIds = countBy(catalog.groups.map((g) => g.group_id));
  for (const [dup, n] of groupIds) {
    if (n > 1) issues.push(new Issue(DIMENSIONS_FILE, `group ${dup}`, `duplicated ${n} times`));
  }
  const dimIds = countBy(catalog.dimensions.map((d) => d.dimension_id));
  for (const [dup, n] of dimIds) {
    if (n > 1) dimIssue(dup, `duplicated ${n} times`);
  }
  for (const dim of catalog.dimensions) {
    const did = dim.dimension_id;
    if (!groupIds.has(dim.group_id)) dimIssue(did, `unknown group_id ${dim.group_id} (add it to 'groups' first)`);
    if (dim.value_type === 'range' && !has(dim, 'range')) dimIssue(did, 'range dimension without range');
    if (dim.value_type !== 'range' && has(dim, 'value_format_by_locale')) {
      dimIssue(did, 'value_format_by_locale on a categorical dimension (it is the display format of a range value)');
    }
    if (dim.parent_dimension && !dimIds.has(dim.parent_dimension)) dimIssue(did, `unknown parent_dimension ${dim.parent_dimension}`);
    for (const reason of checkRules(dim.applicability_rules, catalog)) dimIssue(did, reason);
    if (dim.active && !catalog.optionsFor(did).length) {
      dimIssue(did, `no active option (add options/${did}.json with at least one active option)`);
    }
  }

  for (const opt of catalog.options) {
    const oid = opt.option_id;
    const did = opt.dimension_id;
    const rel = sources.get(oid);
    const optIssue = (reason) => issues.push(new Issue(rel, `option ${oid}`, reason));
    if (!dimIds.has(did)) {
      optIssue(`unknown dimension ${did} (define it in ${DIMENSIONS_FILE} first)`);
      continue;
    }
    const dim = catalog.dimension(did);
    if (!oid.startsWith(`${did}.`)) optIssue(`option_id must start with '${did}.'`);
    for (const hit of checkFields(opt, catalog.blocklist)) optIssue(`forbidden ${hit}`);
    for (const reason of [...checkParent(opt, dim, catalog), ...checkRules(opt.applicability_rules, catalog)]) optIssue(reason);
    if (dim.value_type === 'range') {
      const rng = opt.range;
      const bounds = dim.range;
      if (!rng) optIssue('option of a range dimension needs a range');
      else if (bounds && !(bounds.min <= rng.min && rng.min <= rng.max && rng.max <= bounds.max)) {
        optIssue(`range ${pyRepr(rng)} outside dimension range ${pyRepr(bounds)}`);
      }
    } else if (has(opt, 'range')) {
      optIssue('range on a categorical dimension');
    }
    for (const [locale, text] of Object.entries(opt.labels_by_locale)) {
      for (const hit of checkText(text, catalog.blocklist)) optIssue(`label[${locale}] hits the blocklist (${hit})`);
      if (CONTROL.test(text)) optIssue(`label[${locale}] ${ONE_LINE}`);
    }
    if (opt.tags.some((tag) => CONTROL.test(tag))) optIssue(`tags: each tag ${ONE_LINE}`);
  }
  for (const [kind, records, key] of [['group', catalog.groups, 'group_id'], ['dimension', catalog.dimensions, 'dimension_id']]) {
    for (const record of records) {
      const texts = Object.entries(record.labels_by_locale).map(([locale, text]) => [`label[${locale}]`, text]);
      for (const [locale, text] of Object.entries(record.value_format_by_locale || {})) texts.push([`value_format_by_locale[${locale}]`, text]);
      for (const [where, text] of texts) {
        if (typeof text === 'string' && CONTROL.test(text)) issues.push(new Issue(DIMENSIONS_FILE, `${kind} ${record[key]}`, `${where} ${ONE_LINE}`));
      }
    }
  }
  if (CONTROL.test(catalog.dictionary_version)) issues.push(new Issue(MANIFEST_FILE, 'dictionary_version', ONE_LINE));
  for (const [did, reason] of checkRangeCover(catalog)) dimIssue(did, reason);
  for (const [item, reason] of checkSampling(catalog)) issues.push(new Issue(MANIFEST_FILE, `${SAMPLING_KEY}.${item}`, reason));
  return issues;
}

function checkParent(opt, dim, catalog) {
  const pid = opt.parent_id;
  const parentDim = dim.parent_dimension;
  if (pid === null) return parentDim ? [`parent_id required (parent_dimension=${parentDim})`] : [];
  const parent = catalog.option(pid);
  if (parent === null) return [`parent_id ${pid} not found`];
  const allowed = parentDim || dim.dimension_id;
  if (parent.dimension_id !== allowed) return [`parent ${pid} must belong to dimension ${allowed}`];
  if (pid === opt.option_id) return ['parent_id points to itself'];
  return [];
}

/** The dimension that age rules (age_min, age_max) and age guards refer to. */
export function ageDimension(catalog) {
  const sampling = catalog.sampling;
  return has(sampling, 'age_dimension') ? sampling.age_dimension : AGE_DIMENSION;
}

function hasAgeDimension(catalog) {
  const ageId = ageDimension(catalog);
  return catalog.hasDimension(ageId) && catalog.dimension(ageId).value_type === 'range';
}

function tagsOf(catalog, dimensionId) {
  const tags = new Set();
  for (const o of catalog.optionsFor(dimensionId, false)) for (const t of o.tags) tags.add(t);
  return tags;
}

function checkRules(rules, catalog) {
  const errors = [];
  if (has(rules, 'age_min') && has(rules, 'age_max') && rules.age_min > rules.age_max) errors.push('applicability_rules: age_min > age_max');
  if ((has(rules, 'age_min') || has(rules, 'age_max')) && !hasAgeDimension(catalog)) {
    errors.push('applicability_rules: age_min/age_max need an age dimension, but there is no range dimension '
      + `'${ageDimension(catalog)}' (name yours in ${MANIFEST_FILE} "${SAMPLING_KEY}": {"age_dimension": ...})`);
  }
  for (const key of RULE_TAG_KEYS) {
    for (const [did, tags] of Object.entries(rules[key] || {})) {
      if (!catalog.hasDimension(did)) {
        errors.push(`applicability_rules: ${key} references unknown dimension ${did}`);
        continue;
      }
      const known = tagsOf(catalog, did);
      for (const tag of tags) {
        if (!known.has(tag)) errors.push(`applicability_rules: ${key} references unknown tag ${did}:${tag}`);
      }
    }
  }
  return errors;
}

/** Do the active bands of each range dimension cover its range without gaps or overlaps? */
function checkRangeCover(catalog) {
  const errors = [];
  for (const dim of catalog.dimensions) {
    if (dim.value_type !== 'range' || !has(dim, 'range')) continue;
    const did = dim.dimension_id;
    const bands = catalog.optionsFor(did).filter((o) => o.range).map((o) => [o.range.min, o.range.max])
      .sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]));
    if (!bands.length) continue;
    let expect = dim.range.min;
    for (const [lo, hi] of bands) {
      if (lo !== expect) errors.push([did, `range bands gap/overlap at ${lo} (expected ${expect})`]);
      expect = hi + 1;
    }
    if (expect !== dim.range.max + 1) errors.push([did, `range bands end at ${expect - 1}, expected ${dim.range.max}`]);
  }
  return errors;
}

// ---- manifest.json "sampling" declarations (shape is checked by schema/sampling.schema.json first) ----
/** Do the declared dimensions and tags exist? If not, the behaviour would silently drop out, so report it here. */
function checkSampling(catalog) {
  const sampling = catalog.sampling;
  const errors = [];
  const known = (item, dimensionId, valueType = null) => {
    if (!catalog.hasDimension(dimensionId)) {
      errors.push([item, `unknown dimension ${dimensionId}`]);
      return false;
    }
    if (valueType && catalog.dimension(dimensionId).value_type !== valueType) {
      errors.push([item, `dimension ${dimensionId} must be a ${valueType} dimension`]);
      return false;
    }
    return true;
  };

  if (has(sampling, 'age_dimension')) known('age_dimension', sampling.age_dimension, 'range');
  const axes = sampling.diversity_axes || [];
  for (const dimensionId of axes) known('diversity_axes', dimensionId);
  for (const [dup, n] of countBy(axes)) {
    if (n > 1) errors.push(['diversity_axes', `dimension ${dup} listed ${n} times`]);
  }

  const seen = new Set();
  (sampling.tag_affinity || []).forEach((rule, i) => {
    const item = `tag_affinity[${i}]`;
    if (seen.has(rule.dimension)) errors.push([item, `dimension ${rule.dimension} already has a tag_affinity entry`]);
    seen.add(rule.dimension);
    const first = known(item, rule.dimension, 'categorical');
    const second = known(item, rule.follows, 'categorical');
    if (!(first && second)) return;
    const dim = catalog.dimension(rule.dimension);
    const followed = catalog.dimension(rule.follows);
    if (followed.sampling_order >= dim.sampling_order) {
      errors.push([item, `${rule.follows} must be sampled before ${rule.dimension} (smaller sampling_order)`]);
    }
    const names = new Set();
    for (const t of tagsOf(catalog, rule.follows)) if (t.startsWith(rule.tag_prefix)) names.add(t.slice(rule.tag_prefix.length));
    const targets = new Set(catalog.optionsFor(rule.dimension, false).map((o) => afterFirstDot(o.option_id)));
    if (!names.size) errors.push([item, `no option of ${rule.follows} has a tag starting with '${rule.tag_prefix}'`]);
    for (const name of [...names].filter((n) => !targets.has(n)).sort(compareStrings)) {
      errors.push([item, `tag ${rule.tag_prefix}${name} of ${rule.follows} points to no option ${rule.dimension}.${name}`]);
    }
  });

  const guards = sampling.age_guards || [];
  if (guards.length && !hasAgeDimension(catalog)) {
    errors.push(['age_guards', `age guards need an age dimension, but there is no range dimension '${ageDimension(catalog)}'`]);
  }
  guards.forEach((guard, i) => {
    const item = `age_guards[${i}]`;
    if (has(guard, 'min_age') === has(guard, 'years_tag_start_age')) errors.push([item, 'needs exactly one of min_age / years_tag_start_age']);
    if (has(guard, 'tags') && !has(guard, 'min_age')) errors.push([item, 'tags can only be used together with min_age']);
    if (known(item, guard.dimension, 'categorical')) {
      const tags = tagsOf(catalog, guard.dimension);
      for (const tag of guard.tags || []) {
        if (!tags.has(tag)) errors.push([item, `unknown tag ${guard.dimension}:${tag}`]);
      }
    }
  });
  return errors;
}

/** "language.ko" -> "ko" (the text after the first dot). */
export function afterFirstDot(optionId) {
  return optionId.slice(optionId.indexOf('.') + 1);
}
