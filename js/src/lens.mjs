// Persona "lens": a drawn persona handed to an AI agent as a second point of view in the conversation.
//
// The point is to offset the lean of one's own data and habits of thought. The agent keeps working as itself; the
// randomly drawn fictional person looks at plans, designs and wording with it and says what it sees.
// No model is called here; this only builds text.
import { ValueError } from './errors.mjs';
import { DISCLAIMER, DISCLAIMER_EN } from './prompt_rules.mjs';
import { pyRepr } from './pyjson.mjs';
import { dimensionName } from './render.mjs';
import { LENS_TEXT } from './texts.mjs';

export const DETAILS = ['brief', 'full'];

export function checkLocale(locale) {
  if (!Object.hasOwn(LENS_TEXT, locale)) {
    throw new ValueError(`unsupported locale ${pyRepr(locale)} (supported: ${Object.keys(LENS_TEXT).join(', ')})`);
  }
  return LENS_TEXT[locale];
}

/**
 * Lines "- <dimension>: <value>" for one persona (an element of draw().personas, drawn in the same locale).
 *
 * detail "brief": only the attributes the engine picked for prompts (persona.prompt_attributes, about 12-20 on the
 * full dictionary). detail "full": every applicable attribute. Not-applicable attributes are left out.
 */
export function personaCard(persona, catalog, locale = 'en', detail = 'brief') {
  checkLocale(locale);
  if (!DETAILS.includes(detail)) throw new ValueError(`unsupported detail ${pyRepr(detail)} (supported: ${DETAILS.join(', ')})`);
  const chosen = detail === 'brief' ? new Set(persona.prompt_attributes || []) : null;
  const lines = [];
  for (const dim of catalog.activeDimensions()) {
    const did = dim.dimension_id;
    const value = persona.attributes[did];
    if (value === null || value === undefined || (chosen !== null && !chosen.has(did))) continue;
    lines.push(`- ${dimensionName(dim, locale)}: ${persona.labels[did]}`);
  }
  return lines;
}

/** draw() result -> the lens text (Markdown). Same cohort, dictionary, locale and detail give the same text. */
export function renderLens(cohort, catalog, locale = 'en', detail = 'brief', footer = null) {
  const text = checkLocale(locale);
  const personas = cohort.personas;
  const who = personas.length === 1 ? text.one : text.many.split('{n}').join(String(personas.length));
  const lines = [`# ${text.title}  (seed ${cohort.seed} · ${text.dictionary} ${cohort.dictionary_version})`, '',
    text.why.split('{who}').join(who).split('{joins}').join(personas.length === 1 ? text.joins_one : text.joins_many), ''];
  personas.forEach((persona, i) => {
    const head = personas.length === 1 ? text.persona : `${text.persona} ${i + 1}`;
    lines.push(`## ${head}  [${persona.persona_id}]`);
    lines.push(...personaCard(persona, catalog, locale, detail));
    lines.push('');
  });
  lines.push(`## ${text.how}`);
  text.rules.forEach((rule, i) => lines.push(`${i + 1}. ${rule}`));
  if (footer) lines.push('', footer);
  lines.push('', locale === 'ko' ? DISCLAIMER : DISCLAIMER_EN);
  return lines.join('\n');
}
