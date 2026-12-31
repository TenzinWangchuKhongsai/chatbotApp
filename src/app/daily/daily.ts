import { Passage } from '../chat/answer';

/** A translation by the AI is only a text. One by a person comes with the name of that person. */
type Stored = string | Pick<Passage, 'translation' | 'translator' | 'footnotes'>;

/** The daily verses in the languages of the page, by "hinduism 2:47". tools/translate.py makes these files. */
const TRANSLATIONS: Record<string, () => Promise<{ default: Record<string, Stored> }>> = {
  hi: () => import('./hi.json'),
  bn: () => import('./bn.json'),
  te: () => import('./te.json'),
  mr: () => import('./mr.json'),
  ta: () => import('./ta.json'),
  gu: () => import('./gu.json'),
  kn: () => import('./kn.json'),
  ml: () => import('./ml.json'),
  pa: () => import('./pa.json'),
  or: () => import('./or.json'),
  as: () => import('./as.json'),
  ur: () => import('./ur.json'),
};

/** The number of the day in the reader's own time zone. */
export function today(now = new Date()): number {
  return Math.floor((now.getTime() - now.getTimezoneOffset() * 60000) / 86400000);
}

/** The verse of a day: every day another tradition, or always the one the reader has chosen. */
export function pickVerse(verses: Passage[], perspective: string, day: number): Passage | undefined {
  const traditions = [...new Set(verses.map(v => v.id))];
  const all = perspective === 'all';
  const own = verses.filter(v => v.id === (all ? traditions[day % traditions.length] : perspective));
  // In "all", a tradition returns after a week, then with its next verse
  return own[(all ? Math.floor(day / traditions.length) : day) % own.length];
}

/** Adds the stored translation to the verses that have one, unless the server has sent one by a person. */
export async function withTranslations(passages: Passage[], language: string): Promise<Passage[]> {
  const stored = await TRANSLATIONS[language]?.().catch(() => null);  // without them, the answer still works
  return passages.map(p => {
    const found = p.translation ? undefined : stored?.default[`${p.id} ${p.ref}`];
    return typeof found === 'string' ? { ...p, translation: found } : { ...p, ...found };
  });
}

export async function loadDailyVerse(perspective: string, language: string): Promise<Passage | null> {
  const [verses] = await Promise.all([import('./verses.json'), TRANSLATIONS[language]?.()]);
  const passage = pickVerse(verses.default, perspective, today());
  return passage ? (await withTranslations([passage], language))[0] : null;
}
