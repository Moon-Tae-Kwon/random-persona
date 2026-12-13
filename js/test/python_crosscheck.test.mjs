// Live cross-check: the Python CLI and the JavaScript CLI must print the same stdout for the same arguments.
// Seeds are new on every run. Skipped when no usable `python3` is on the PATH.
//   RANDOM_PERSONA_PYTHON            Python executable to use (default: python3)
//   RANDOM_PERSONA_CROSSCHECK_SEEDS  seeds per dictionary (default: 20)
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import test from 'node:test';

import { REPO, runCli } from './helpers.mjs';

const PYTHON = process.env.RANDOM_PERSONA_PYTHON || 'python3';
const SEEDS = Number(process.env.RANDOM_PERSONA_CROSSCHECK_SEEDS || 20);
const ENV = { ...process.env, PYTHONPATH: REPO, PYTHONIOENCODING: 'utf-8', PYTHONDONTWRITEBYTECODE: '1' };

// Runs random_persona.cli.main(argv) once per argument list inside one Python process (one start-up instead of hundreds).
const DRIVER = `
import contextlib, io, json, sys
from random_persona.cli import main
runs = []
for argv in json.load(sys.stdin):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code
    runs.append({"code": code, "stdout": out.getvalue()})
json.dump(runs, sys.stdout)
`;

function pythonAvailable() {
  const probe = spawnSync(PYTHON, ['-c', 'import random_persona, sys; print(sys.version_info[0])'], { env: ENV, encoding: 'utf8' });
  return probe.status === 0 && probe.stdout.trim() === '3';
}

function randomSeed(i) {
  const bytes = randomBytes(8);
  if (i % 5 === 4) return (BigInt(`0x${bytes.toString('hex')}`) >> 1n).toString();     // 63 bits: beyond 2**53
  if (i % 7 === 6) return String(-bytes.readUInt32BE(0));
  return String(bytes.readUInt32BE(0) * 2 ** 16 + bytes.readUInt16BE(4));                // 48 bits
}

function argumentLists(catalogName) {
  const lists = [];
  for (let i = 0; i < SEEDS; i += 1) {
    const seed = randomSeed(i);
    const locale = i % 2 ? 'ko' : 'en';
    const count = String([1, 2, 3, 5, 8, 12][i % 6]);
    const common = ['--catalog', catalogName, '--seed', seed, '--locale', locale];
    lists.push(['sample', '--json', '-n', count, ...common]);
    lists.push(['sample', '-n', count, ...common]);
    lists.push(['lens', '-n', count, '--detail', i % 3 ? 'brief' : 'full', ...common]);
    if (catalogName === 'full' && i < 6) {     // conditions: both engines walk the same seeds and stop at the same one
      const where = [['--where', 'age>=60'], ['--where', 'generation=gen_z,alpha', '--not', 'digital_access=offline'], ['--not', 'country=kr,us,jp', '--where', 'age<=30']][i % 3];
      lists.push(['lens', ...where, ...common]);
      lists.push(['sample', '--json', ...where, ...common]);
    }
    lists.push(['prompt', ...common]);
  }
  return lists;
}

const available = pythonAvailable();

for (const catalogName of ['full', 'starter']) {
  test(`Python CLI and JavaScript CLI agree on ${SEEDS} random seeds (${catalogName} dictionary)`,
    { skip: available ? false : `${PYTHON} with random_persona is not available` }, () => {
      const lists = argumentLists(catalogName);
      const python = spawnSync(PYTHON, ['-c', DRIVER], { env: ENV, input: JSON.stringify(lists), encoding: 'utf8', maxBuffer: 1 << 30 });
      assert.equal(python.status, 0, python.stderr);
      const expected = JSON.parse(python.stdout);
      assert.equal(expected.length, lists.length);
      lists.forEach((argv, i) => {
        const run = runCli(argv);
        const what = `random-persona ${argv.join(' ')}`;
        assert.equal(run.code, expected[i].code, `exit code: ${what}`);
        if (argv[1] === '--json') {
          const mine = JSON.parse(run.stdout);
          const theirs = JSON.parse(expected[i].stdout);
          assert.deepEqual(mine.personas, theirs.personas, `personas: ${what}`);
          assert.deepEqual(mine.relaxations, theirs.relaxations, `relaxations: ${what}`);
        }
        assert.equal(run.stdout, expected[i].stdout, `stdout: ${what}`);
      });
    });
}

test('Python CLI and JavaScript CLI agree on validate', { skip: available ? false : `${PYTHON} with random_persona is not available` }, () => {
  const lists = [['validate'], ['validate', '--catalog', 'starter'], ['validate', '--catalog', '/no/such/dictionary']];
  const python = spawnSync(PYTHON, ['-c', DRIVER], { env: ENV, input: JSON.stringify(lists), encoding: 'utf8' });
  assert.equal(python.status, 0, python.stderr);
  JSON.parse(python.stdout).forEach((expected, i) => {
    const run = runCli(lists[i]);
    assert.equal(run.code, expected.code);
    assert.equal(run.stdout, expected.stdout);
  });
});
