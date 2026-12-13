// How often a persona appears: "sometimes", not every time (same forms as the Python package).
//   always | on | true | yes            every time
//   never | manual | off | false | no   only when asked for
//   0.25 · 25% · 1/4                    a probability (plain ASCII digits: no exponent, no sign, no underscores)
import { createHash, randomInt } from 'node:crypto';

import { ValueError } from './errors.mjs';
import { pyRepr } from './pyjson.mjs';

export const DEFAULT_FREQUENCY = '1/3';
const ALWAYS = new Set(['always', 'on', 'true', 'yes']);
const NEVER = new Set(['never', 'manual', 'off', 'false', 'no']);
const NUMBER = /^(?:[0-9]{1,9}(?:\.[0-9]{1,9})?|\.[0-9]{1,9})$/;
const RATIO = /^([0-9]{1,9}) ?\/ ?([0-9]{1,9})$/;

/** Frequency text -> probability in [0, 1]. Throws ValueError when it is not one of the forms above. */
export function parseFrequency(text) {
  const value = String(text).replace(/^ +| +$/g, '').toLowerCase();
  if (ALWAYS.has(value)) return 1;
  if (NEVER.has(value)) return 0;
  const ratio = RATIO.exec(value);
  const percent = value.endsWith('%');
  const body = percent ? value.slice(0, -1) : value;
  let number;
  if (ratio && Number(ratio[2])) {
    number = Number(ratio[1]) / Number(ratio[2]);
  } else if (!ratio && NUMBER.test(body)) {
    number = Number(body) / (percent ? 100 : 1);
  } else {
    throw new ValueError(`frequency ${pyRepr(String(text))} is not understood (use always, never, 0.25, 25% or 1/4)`);
  }
  if (!(number >= 0 && number <= 1)) throw new ValueError(`frequency ${pyRepr(String(text))} must be between 0 and 1`);
  return number;
}

/** Whether a persona appears this time. The same session id always gives the same answer (and the same as Python). */
export function appears(probability, sessionId = null) {
  if (probability >= 1) return true;
  if (probability <= 0) return false;
  let roll;
  if (sessionId) {
    const digest = createHash('sha256').update(`random-persona:appears:${sessionId}`, 'utf8').digest();
    roll = Number(BigInt(`0x${digest.subarray(0, 7).toString('hex')}`)) / 2 ** 56;
  } else {
    roll = randomInt(2 ** 48 - 1) / 2 ** 48;
  }
  return roll < probability;
}
