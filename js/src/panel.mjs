// Persona panel ("agent mode"): several drawn personas discuss one topic, then the differences are kept, not averaged.
//
// This module builds the brief for whatever runs the discussion — one model playing a moderated panel, or one
// sub-agent per panelist. No model is called here.
import { checkLocale, personaCard } from './lens.mjs';
import { DISCLAIMER, DISCLAIMER_EN, PROMPT_RULES, PROMPT_RULES_EN } from './prompt_rules.mjs';
import { PANEL_TEXT } from './texts.mjs';

/**
 * One entry per persona: { label: "P1", persona_id, card: [lines], attributes, labels } — for callers that run one
 * sub-agent per panelist.
 */
export function panelists(cohort, catalog, locale = 'en', detail = 'brief') {
  return cohort.personas.map((persona, i) => ({
    label: `P${i + 1}`, persona_id: persona.persona_id,
    card: personaCard(persona, catalog, locale, detail),
    attributes: persona.attributes, labels: persona.labels,
  }));
}

/** draw() result (count >= 2 recommended) + topic -> the panel brief (Markdown). */
export function renderPanel(cohort, catalog, topic = null, locale = 'en', detail = 'brief') {
  checkLocale(locale);
  const text = PANEL_TEXT[locale];
  const members = panelists(cohort, catalog, locale, detail);
  const rules = [...(locale === 'ko' ? PROMPT_RULES : PROMPT_RULES_EN), ...text.extra];
  const lines = [`# ${text.title}  (seed ${cohort.seed} · ${text.dictionary} ${cohort.dictionary_version})`, '',
    `**${text.topic}:** ${pyStrip(topic || '') || text.no_topic}`, '',
    text.intro.split('{n}').join(String(members.length)), '', `## ${text.panelists}`];
  for (const member of members) lines.push(`### ${member.label}  [${member.persona_id}]`, ...member.card, '');
  lines.push(`## ${text.procedure}`);
  text.steps.forEach((step, i) => lines.push(`${i + 1}. ${step}`));
  lines.push('', `## ${text.rules}`);
  rules.forEach((rule, i) => lines.push(`${i + 1}. ${rule}`));
  lines.push('', locale === 'ko' ? DISCLAIMER : DISCLAIMER_EN);
  return lines.join('\n');
}

/** Python's str.strip(): its whitespace set is not quite JavaScript's trim() (U+FEFF is not whitespace, U+001C-1F and U+0085 are). */
const PY_SPACE = '\\t\\n\\v\\f\\r\\x1c-\\x1f \\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000';
const PY_STRIP = new RegExp(`^[${PY_SPACE}]+|[${PY_SPACE}]+$`, 'g');

function pyStrip(text) {
  return text.replace(PY_STRIP, '');
}
