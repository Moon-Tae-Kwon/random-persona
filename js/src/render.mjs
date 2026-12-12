// Turn drawn personas into text a person reads.
import { DISCLAIMER, DISCLAIMER_EN } from './prompt_rules.mjs';

const isNull = (v) => v === null || v === undefined;
export const dimensionName = (dim, locale) => dim.labels_by_locale[locale] || dim.labels_by_locale.en;

/** draw() result -> readable text. Not-applicable (null) attributes are not listed, only counted. */
export function renderText(cohort, catalog, locale = 'ko') {
  const ko = locale === 'ko';
  const total = cohort.personas.length;
  const lines = [];
  cohort.personas.forEach((persona, i) => {
    const number = i + 1;
    lines.push(`${ko ? `가상 페르소나 ${number}/${total}` : `Fictional persona ${number}/${total}`}  [${persona.persona_id}]`);
    let skipped = 0;
    for (const dim of catalog.activeDimensions()) {
      const did = dim.dimension_id;
      if (isNull(persona.attributes[did])) {
        skipped += 1;
        continue;
      }
      lines.push(`  - ${dimensionName(dim, locale)}: ${persona.labels[did]}`);
    }
    if (skipped) lines.push(ko ? `  (해당 없음 ${skipped}개 분류 생략)` : `  (${skipped} not-applicable dimension(s) omitted)`);
    lines.push('');
  });
  lines.push(`seed ${cohort.seed} · ${ko ? `사전 버전 ${cohort.dictionary_version}` : `dictionary ${cohort.dictionary_version}`}`);
  lines.push(ko ? DISCLAIMER : DISCLAIMER_EN);
  return lines.join('\n');
}
