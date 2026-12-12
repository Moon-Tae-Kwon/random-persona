// Command line: random-persona <sample|lens|prompt|panel|validate>
// Prints the same stdout as the Python CLI for the same arguments. hook / mcp / coverage exist in the Python package only.
import { renderAgentPrompt } from './agent_prompt.mjs';
import { CatalogError, loadCatalog, validateDir } from './catalog.mjs';
import { checkConstraints } from './constraints.mjs';
import { SamplingError, ValueError } from './errors.mjs';
import { VERSION, draw } from './index.mjs';
import { DETAILS, renderLens } from './lens.mjs';
import { LOCALES, defaultLocale } from './locale.mjs';
import { renderPanel } from './panel.mjs';
import { dumps } from './pyjson.mjs';
import { renderText } from './render.mjs';
import { meaningfulRelaxations } from './sampler.mjs';

const PYTHON_ONLY = ['coverage', 'hook', 'mcp'];
const COMMANDS = ['sample', 'lens', 'prompt', 'panel', 'validate', ...PYTHON_ONLY];
const USAGE = `usage: random-persona [-h] [--version] {${COMMANDS.join(',')}} ...`;
const HELP = `${USAGE}

Draw random fictional personas from an attribute dictionary. Random combinations only - not a model of any real
population, never a real person.

commands:
  sample     draw personas and print them                     [--count/-n N] [--json] [--seed S] [--locale en|ko] [--catalog X]
  lens       draw personas as a 'lens' for an AI agent        [--count/-n N] [--detail brief|full] [--seed S] [--locale en|ko] [--catalog X]
  prompt     draw one persona as a role-play system prompt    [--seed S] [--locale en|ko] [--catalog X]
  panel      draw personas and print a panel-discussion brief [topic ...] [--count/-n N] [--detail brief|full] [--seed S] [--locale en|ko] [--catalog X]
  validate   check a dictionary directory                     [--catalog X]
  coverage, hook, mcp   Python package only (pip install random-persona)

  --catalog X   dictionary: a directory, or a bundled name - "full" (default) or "starter"; env RANDOM_PERSONA_CATALOG
  --seed S      same seed, same result (default: a new seed each run)
  --locale L    language (default: RANDOM_PERSONA_LOCALE, else ko on a Korean system, else en)`;

class UsageError extends Error {}

// option name -> [key, takes a value]
const OPTIONS = {
  '--count': ['count', true], '-n': ['count', true], '--json': ['json', false], '--seed': ['seed', true],
  '--locale': ['locale', true], '--catalog': ['catalog', true], '--catalog-dir': ['catalog', true],
  '--detail': ['detail', true],
};
const ALLOWED = {
  sample: ['count', 'json', 'seed', 'locale', 'catalog'],
  lens: ['count', 'detail', 'seed', 'locale', 'catalog'],
  prompt: ['seed', 'locale', 'catalog'],
  panel: ['count', 'detail', 'seed', 'locale', 'catalog'],
  validate: ['catalog'],
};

function parseInteger(name, text) {
  if (!/^\s*[+-]?\d+(_\d+)*\s*$/.test(text)) throw new UsageError(`argument ${name}: invalid int value: '${text}'`);
  return BigInt(text.trim().replace(/_/g, '').replace(/^\+/, ''));
}

function parseArgs(cmd, argv) {
  const args = { count: cmd === 'panel' ? 5 : 1, json: false, seed: null, locale: null, catalog: null, detail: 'brief', topic: [] };
  const positional = [];
  for (let i = 0; i < argv.length; i += 1) {
    let token = argv[i];
    if (token === '--') {
      positional.push(...argv.slice(i + 1));
      break;
    }
    if (!token.startsWith('-') || token === '-' || /^-\d/.test(token)) {
      positional.push(token);
      continue;
    }
    let inline = null;
    if (token.startsWith('--') && token.includes('=')) {
      inline = token.slice(token.indexOf('=') + 1);
      token = token.slice(0, token.indexOf('='));
    } else if (token.startsWith('-n') && token.length > 2) {
      inline = token.slice(token[2] === '=' ? 3 : 2);
      token = '-n';
    }
    if (token === '-h' || token === '--help') return { help: true };
    const spec = OPTIONS[token];
    if (!spec || !ALLOWED[cmd].includes(spec[0])) throw new UsageError(`unrecognized arguments: ${argv[i]}`);
    const [key, takesValue] = spec;
    if (!takesValue) {
      if (inline !== null) throw new UsageError(`argument ${token}: ignored explicit argument '${inline}'`);
      args[key] = true;
      continue;
    }
    let value = inline;
    if (value === null) {
      i += 1;
      if (i >= argv.length || (argv[i].startsWith('-') && !/^-\d/.test(argv[i]))) throw new UsageError(`argument ${token}: expected one argument`);
      value = argv[i];
    }
    if (key === 'count') {
      const n = parseInteger('--count/-n', value);
      args.count = n >= BigInt(Number.MIN_SAFE_INTEGER) && n <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(n) : n;
    } else if (key === 'seed') {
      args.seed = parseInteger('--seed', value);
    } else if (key === 'locale') {
      if (!LOCALES.includes(value)) throw new UsageError(`argument --locale: invalid choice: '${value}' (choose from ${LOCALES.map((l) => `'${l}'`).join(', ')})`);
      args.locale = value;
    } else if (key === 'detail') {
      if (!DETAILS.includes(value)) throw new UsageError(`argument --detail: invalid choice: '${value}' (choose from ${DETAILS.map((d) => `'${d}'`).join(', ')})`);
      args.detail = value;
    } else {
      args[key] = value;
    }
  }
  if (cmd === 'panel') args.topic = positional;
  else if (positional.length) throw new UsageError(`unrecognized arguments: ${positional.join(' ')}`);
  return args;
}

/** Run the CLI. Returns the exit code. `io` can replace the output functions (used by tests). */
export function main(argv = process.argv.slice(2), io = {}) {
  const out = io.out || ((text) => process.stdout.write(`${text}\n`));
  const err = io.err || ((text) => process.stderr.write(`${text}\n`));
  const usage = (message) => {
    err(USAGE);
    err(`random-persona: error: ${message}`);
    return 2;
  };

  const first = argv[0];
  if (first === '--version') {
    out(`random-persona ${VERSION}`);
    return 0;
  }
  if (first === '-h' || first === '--help') {
    out(HELP);
    return 0;
  }
  if (first === undefined) return usage('the following arguments are required: cmd');
  if (!COMMANDS.includes(first)) {
    return usage(`argument cmd: invalid choice: '${first}' (choose from ${COMMANDS.map((c) => `'${c}'`).join(', ')})`);
  }
  if (PYTHON_ONLY.includes(first)) {
    err(`random-persona: '${first}' is available in the Python package only - pip install random-persona, then: random-persona ${first}`);
    return 2;
  }
  let args;
  try {
    args = parseArgs(first, argv.slice(1));
  } catch (error) {
    if (error instanceof UsageError) return usage(error.message);
    throw error;
  }
  if (args.help) {
    out(HELP);
    return 0;
  }

  if (first === 'validate') {
    const issues = validateDir(args.catalog);
    for (const issue of issues) out(String(issue));
    out(issues.length ? `FAIL: ${issues.length} problem(s)` : 'OK: dictionary is valid');
    return issues.length ? 1 : 0;
  }

  let catalog;
  let cohort;
  let locale;
  try {
    catalog = loadCatalog(args.catalog);
    locale = args.locale || defaultLocale();
    cohort = draw(catalog, { seed: args.seed, count: first === 'prompt' ? 1 : args.count, locale });
  } catch (error) {
    if (error instanceof CatalogError) {
      for (const issue of error.issues) err(String(issue));
      err(`random-persona: dictionary is not valid (${error.issues.length} problem(s)) - run 'validate'`);
      return 2;
    }
    if (error instanceof ValueError || error instanceof SamplingError) {
      err(`random-persona: ${error.name}: ${error.message}`);
      return 2;
    }
    throw error;
  }
  const violations = [];
  for (const p of cohort.personas) for (const e of checkConstraints(p, catalog)) violations.push(`${p.persona_id}: ${e}`);
  if (violations.length) {
    for (const violation of violations) err(violation);
    return 1;
  }
  if (first === 'prompt') {
    out(renderAgentPrompt(cohort.personas[0], catalog, locale));     // stdout carries only the prompt - paste it as is
    err(`seed ${cohort.seed} · dictionary ${cohort.dictionary_version}`);
  } else if (first === 'lens') {
    out(renderLens(cohort, catalog, locale, args.detail));
  } else if (first === 'panel') {
    out(renderPanel(cohort, catalog, args.topic.join(' '), locale, args.detail));
  } else if (args.json) {
    cohort.relaxations = meaningfulRelaxations(cohort);     // records for criteria that could never be met are left out
    out(dumps(cohort, { indent: 1, cohort: true }));
  } else {
    out(renderText(cohort, catalog, locale));
  }
  return 0;
}
