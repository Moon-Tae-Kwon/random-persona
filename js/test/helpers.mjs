import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { main } from '../src/cli.mjs';
import { loadCatalog } from '../src/index.mjs';

export const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const VECTORS = path.join(REPO, 'tests', 'vectors');

export const sha256 = (text) => createHash('sha256').update(text, 'utf8').digest('hex');

export function vectors(name) {
  const data = JSON.parse(fs.readFileSync(path.join(VECTORS, name), 'utf8'));
  if (data.format !== 1) throw new Error(`${name}: unknown vector format ${data.format}`);
  return data;
}

const catalogs = new Map();
export function catalog(name) {
  if (!catalogs.has(name)) catalogs.set(name, loadCatalog(name));
  return catalogs.get(name);
}

/** Run the JavaScript CLI in-process. Returns { code, stdout, stderr }. */
export function runCli(argv) {
  const out = [];
  const err = [];
  const code = main(argv, { out: (text) => out.push(`${text}\n`), err: (text) => err.push(`${text}\n`) });
  return { code, stdout: out.join(''), stderr: err.join('') };
}
