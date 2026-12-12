// A port of the parts of CPython's `random.Random` the engine uses, bit for bit:
// MT19937 seeded with init_by_array, "version 2" string seeding, random(), getrandbits(),
// _randbelow_with_getrandbits(), randrange(), randint(), shuffle(), choices().
// Same seed -> same sequence as Python 3.9 - 3.13 (checked against tests/vectors/rng.json).
import { createHash } from 'node:crypto';

const N = 624;
const M = 397;
const UPPER = 0x80000000;
const LOWER = 0x7fffffff;

/** 32-bit little-endian words of a non-negative integer given as big-endian bytes (what CPython feeds init_by_array). */
function keyFromBigEndianBytes(bytes) {
  let start = 0;
  while (start < bytes.length && bytes[start] === 0) start += 1;
  const key = [];
  for (let end = bytes.length; end > start; end -= 4) {
    let word = 0;
    for (let i = Math.max(start, end - 4); i < end; i += 1) word = word * 256 + bytes[i];
    key.push(word >>> 0);
  }
  return key.length ? key : [0];
}

function keyFromBigInt(value) {
  let n = value < 0n ? -value : value;
  const key = [];
  while (n > 0n) {
    key.push(Number(n & 0xffffffffn));
    n >>= 32n;
  }
  return key.length ? key : [0];
}

export class PyRandom {
  /** seed: string (hashed like Python's version-2 str seeding), or an integer as bigint / safe-integer number. */
  constructor(seed) {
    this.mt = new Uint32Array(N);
    this.index = N + 1;
    this.seed(seed);
  }

  seed(seed) {
    let key;
    if (typeof seed === 'string') {
      const text = Buffer.from(seed, 'utf8');
      key = keyFromBigEndianBytes(Buffer.concat([text, createHash('sha512').update(text).digest()]));
    } else if (typeof seed === 'bigint') {
      key = keyFromBigInt(seed);
    } else if (Number.isSafeInteger(seed)) {
      key = keyFromBigInt(BigInt(seed));
    } else {
      throw new TypeError('PyRandom seed must be a string, a bigint or a safe integer');
    }
    this._initByArray(key);
  }

  _initGenrand(s) {
    const mt = this.mt;
    mt[0] = s >>> 0;
    for (let i = 1; i < N; i += 1) {
      const prev = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = (Math.imul(1812433253, prev) + i) >>> 0;
    }
    this.index = N;
  }

  _initByArray(key) {
    const mt = this.mt;
    this._initGenrand(19650218);
    let i = 1;
    let j = 0;
    for (let k = Math.max(N, key.length); k > 0; k -= 1) {
      const prev = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = ((mt[i] ^ Math.imul(prev, 1664525)) + key[j] + j) >>> 0;
      i += 1;
      j += 1;
      if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
      if (j >= key.length) j = 0;
    }
    for (let k = N - 1; k > 0; k -= 1) {
      const prev = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = ((mt[i] ^ Math.imul(prev, 1566083941)) - i) >>> 0;
      i += 1;
      if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
    }
    mt[0] = UPPER;
  }

  /** genrand_uint32 */
  _next() {
    const mt = this.mt;
    if (this.index >= N) {
      let kk = 0;
      let y;
      for (; kk < N - M; kk += 1) {
        y = (mt[kk] & UPPER) | (mt[kk + 1] & LOWER);
        mt[kk] = mt[kk + M] ^ (y >>> 1) ^ ((y & 1) ? 0x9908b0df : 0);
      }
      for (; kk < N - 1; kk += 1) {
        y = (mt[kk] & UPPER) | (mt[kk + 1] & LOWER);
        mt[kk] = mt[kk + (M - N)] ^ (y >>> 1) ^ ((y & 1) ? 0x9908b0df : 0);
      }
      y = (mt[N - 1] & UPPER) | (mt[0] & LOWER);
      mt[N - 1] = mt[M - 1] ^ (y >>> 1) ^ ((y & 1) ? 0x9908b0df : 0);
      this.index = 0;
    }
    let y = mt[this.index];
    this.index += 1;
    y ^= y >>> 11;
    y ^= (y << 7) & 0x9d2c5680;
    y ^= (y << 15) & 0xefc60000;
    y ^= y >>> 18;
    return y >>> 0;
  }

  /** Float in [0, 1) with 53 random bits. */
  random() {
    const a = this._next() >>> 5;
    const b = this._next() >>> 6;
    return (a * 67108864 + b) * (1 / 9007199254740992);
  }

  /** k random bits: a number for k <= 32, a bigint above that. */
  getrandbits(k) {
    if (!Number.isInteger(k) || k < 0) throw new RangeError('number of bits must be a non-negative integer');
    if (k === 0) return 0;
    if (k <= 32) return this._next() >>> (32 - k);
    let result = 0n;
    let shift = 0n;
    for (let left = k; left > 0; left -= 32) {
      let word = this._next();
      if (left < 32) word >>>= (32 - left);
      result |= BigInt(word) << shift;
      shift += 32n;
    }
    return result;
  }

  /** Random integer in [0, n) for 0 < n < 2**32 (rejection sampling on bit_length(n) bits, like CPython). */
  _randbelow(n) {
    if (!Number.isInteger(n) || n <= 0 || n > 0xffffffff) throw new RangeError(`_randbelow: n out of range: ${n}`);
    const k = 32 - Math.clz32(n);
    let r = this._next() >>> (32 - k);
    while (r >= n) r = this._next() >>> (32 - k);
    return r;
  }

  /** randrange(stop) or randrange(start, stop). */
  randrange(start, stop) {
    if (stop === undefined) {
      if (start <= 0) throw new RangeError('empty range for randrange()');
      return this._randbelow(start);
    }
    const width = stop - start;
    if (width <= 0) throw new RangeError(`empty range for randrange() (${start}, ${stop}, ${width})`);
    return start + this._randbelow(width);
  }

  /** Random integer in [a, b], both ends included. */
  randint(a, b) {
    return this.randrange(a, b + 1);
  }

  /** In-place Fisher-Yates shuffle, from the end. */
  shuffle(list) {
    for (let i = list.length - 1; i >= 1; i -= 1) {
      const j = this._randbelow(i + 1);
      const tmp = list[i];
      list[i] = list[j];
      list[j] = tmp;
    }
    return list;
  }

  /** One weighted (or, without weights, uniform) pick with replacement — Python's choices(population, weights)[0]. */
  choice1(population, weights) {
    const n = population.length;
    if (weights === undefined || weights === null) return population[Math.floor(this.random() * n)];
    if (weights.length !== n) throw new RangeError('The number of weights does not match the population');
    const cum = new Array(n);
    let acc = 0;
    for (let i = 0; i < n; i += 1) {
      acc = i === 0 ? weights[0] : acc + weights[i];
      cum[i] = acc;
    }
    const total = cum[n - 1] + 0.0;
    if (!(total > 0)) throw new RangeError('Total of weights must be greater than zero');
    if (!Number.isFinite(total)) throw new RangeError('Total of weights must be finite');
    const x = this.random() * total;
    let lo = 0;
    let hi = n - 1;
    while (lo < hi) {            // bisect_right(cum, x, 0, n - 1)
      const mid = (lo + hi) >> 1;
      if (x < cum[mid]) hi = mid;
      else lo = mid + 1;
    }
    return population[lo];
  }

  /** choices(population, weights, k): k picks with replacement. */
  choices(population, weights, k = 1) {
    const out = [];
    for (let i = 0; i < k; i += 1) out.push(this.choice1(population, weights));
    return out;
  }
}
