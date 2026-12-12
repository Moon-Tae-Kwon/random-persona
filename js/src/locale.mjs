// Which language to write in when the caller does not say (labels exist in "en" and "ko").
export const LOCALES = ['en', 'ko'];
export const LOCALE_ENV = 'RANDOM_PERSONA_LOCALE';

/** RANDOM_PERSONA_LOCALE if set to a supported value; else "ko" when the system language is Korean; else "en". */
export function defaultLocale(environ = process.env) {
  const chosen = String(environ[LOCALE_ENV] || '').trim().toLowerCase();
  if (LOCALES.includes(chosen)) return chosen;
  for (const name of ['LC_ALL', 'LC_MESSAGES', 'LANG']) {
    const value = String(environ[name] || '').toLowerCase();
    if (value) return value.startsWith('ko') ? 'ko' : 'en';
  }
  return 'en';
}
