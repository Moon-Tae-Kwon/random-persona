// Turn one drawn persona into a role instruction for an AI agent (text to paste as a system prompt). No model is called.
import { ValueError } from './errors.mjs';
import { PROMPT_RULES, PROMPT_RULES_EN } from './prompt_rules.mjs';
import { pyRepr } from './pyjson.mjs';
import { dimensionName } from './render.mjs';
import { AGENT_PROMPT_TEXT } from './texts.mjs';

/**
 * One persona (an element of draw().personas, drawn in the same locale) -> role instruction.
 * Lists every active dimension, "not applicable" included. Same persona, dictionary and locale give the same text.
 */
export function renderAgentPrompt(persona, catalog, locale = 'ko') {
  if (!Object.hasOwn(AGENT_PROMPT_TEXT, locale)) {
    throw new ValueError(`unsupported locale ${pyRepr(locale)} (supported: ${Object.keys(AGENT_PROMPT_TEXT).join(', ')})`);
  }
  const text = AGENT_PROMPT_TEXT[locale];
  const rules = [...(locale === 'ko' ? PROMPT_RULES : PROMPT_RULES_EN), ...text.extra];
  const lines = [text.intro, '', text.rules];
  rules.forEach((rule, i) => lines.push(`${i + 1}. ${rule}`));
  lines.push('', text.profile);
  for (const dim of catalog.activeDimensions()) lines.push(`- ${dimensionName(dim, locale)}: ${persona.labels[dim.dimension_id]}`);
  return lines.join('\n');
}
