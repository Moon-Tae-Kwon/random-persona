// A minimal JSON Schema validator: only the keywords the dictionary schemas use —
// type, required, properties, additionalProperties, items, enum, pattern, minLength, minimum, maximum,
// $ref (same document, "#/..." only).
import { pyRepr, pyTypeName } from './pyjson.mjs';
import { pySearch } from './pyregex.mjs';

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

function isType(value, name) {
  switch (name) {
    case 'integer': return typeof value === 'number' && Number.isInteger(value);
    case 'number': return typeof value === 'number';
    case 'object': return isObject(value);
    case 'array': return Array.isArray(value);
    case 'string': return typeof value === 'string';
    case 'boolean': return typeof value === 'boolean';
    case 'null': return value === null;
    default: throw new Error(`unsupported schema type: ${name}`);
  }
}

function resolve(ref, root) {
  if (!ref.startsWith('#/')) throw new Error(`unsupported $ref: ${ref}`);
  let node = root;
  for (const part of ref.slice(2).split('/')) node = node[part];
  return node;
}

function inEnum(value, list) {
  return list.some((item) => item === value);
}

/** List of violation messages (empty = valid). */
export function validate(instance, schema, root = null, path = '$') {
  const top = root === null ? schema : root;
  if ('$ref' in schema) return validate(instance, resolve(schema.$ref, top), top, path);
  const errors = [];
  if ('type' in schema) {
    const names = Array.isArray(schema.type) ? schema.type : [schema.type];
    if (!names.some((n) => isType(instance, n))) {
      return [`${path}: expected type ${names.join('|')}, got ${pyTypeName(instance)}`];
    }
  }
  if ('enum' in schema && !inEnum(instance, schema.enum)) {
    errors.push(`${path}: ${pyRepr(instance)} not in enum ${pyRepr(schema.enum)}`);
  }
  if (typeof instance === 'string') {
    if ('minLength' in schema && [...instance].length < schema.minLength) {
      errors.push(`${path}: shorter than minLength ${schema.minLength}`);
    }
    if ('pattern' in schema && !pySearch(schema.pattern, instance)) {
      errors.push(`${path}: ${pyRepr(instance)} does not match pattern ${schema.pattern}`);
    }
  }
  if (typeof instance === 'number') {
    if ('minimum' in schema && instance < schema.minimum) errors.push(`${path}: ${pyRepr(instance)} < minimum ${schema.minimum}`);
    if ('maximum' in schema && instance > schema.maximum) errors.push(`${path}: ${pyRepr(instance)} > maximum ${schema.maximum}`);
  }
  if (isObject(instance)) {
    const props = schema.properties || {};
    for (const key of schema.required || []) {
      if (!Object.hasOwn(instance, key)) errors.push(`${path}: missing required field '${key}'`);
    }
    const extra = 'additionalProperties' in schema ? schema.additionalProperties : true;
    for (const [key, value] of Object.entries(instance)) {
      if (Object.hasOwn(props, key)) errors.push(...validate(value, props[key], top, `${path}.${key}`));
      else if (extra === false) errors.push(`${path}: unexpected field '${key}'`);
      else if (isObject(extra)) errors.push(...validate(value, extra, top, `${path}.${key}`));
    }
  }
  if (Array.isArray(instance) && isObject(schema.items)) {
    instance.forEach((item, i) => errors.push(...validate(item, schema.items, top, `${path}[${i}]`)));
  }
  return errors;
}
