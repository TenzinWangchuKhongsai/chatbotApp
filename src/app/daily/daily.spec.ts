import { Passage } from '../chat/answer';
import { pickVerse, today, withTranslations } from './daily';
import hindi from './hi.json';
import verses from './verses.json';

describe('daily verse', () => {
  const pick = (perspective: string, day: number) => pickVerse(verses, perspective, day) as Passage;

  it('shows another tradition every day, and every verse before one returns', () => {
    const start = today();
    const days = Array.from({ length: 72 }, (_, i) => pick('all', start + i));
    expect(new Set(days.slice(0, 9).map(v => v.id)).size).toBe(9);
    expect(new Set(days).size).toBe(72);
    expect(pick('all', start + 72)).toBe(days[0]);
  });

  it('stays with the tradition the reader has chosen', () => {
    const days = Array.from({ length: 8 }, (_, i) => pick('sikhism', 20000 + i));
    expect(new Set(days).size).toBe(8);
    expect(days.every(v => v.id === 'sikhism')).toBeTrue();
  });

  it('changes at midnight of the reader', () => {
    const evening = new Date(2026, 11, 24, 23, 59), morning = new Date(2026, 11, 25, 0, 1);
    expect(today(morning) - today(evening)).toBe(1);
  });

  it('has a translation for every scripture, by people where there is one', () => {
    const stored: Record<string, unknown> = hindi;
    for (const { id, ref } of verses) {
      const found = stored[`${id} ${ref}`];
      if (id === 'islam' || id === 'christianity') expect(found).toEqual(jasmine.objectContaining({ translator: jasmine.any(String) }));
      else expect(typeof found).withContext(`${id} ${ref}`).toBe(id === 'jainism' || id === 'science' ? 'undefined' : 'string');
    }
  });

  it('never replaces the translation of a person', async () => {
    const [passage] = await withTranslations([{ ...verses[0], translation: 'By a person', translator: 'Someone' }], 'hi');
    expect([passage.translation, passage.translator]).toEqual(['By a person', 'Someone']);
  });

  it('lends its translations to the answers', async () => {
    const [known, unknown] = [verses[0], { ...verses[0], ref: '1:1' }];
    const inHindi = await withTranslations([known, unknown], 'hi');
    expect(inHindi.map(v => v.translation)).toEqual([hindi['hinduism 2:47'], undefined]);
    expect((await withTranslations([known], 'en'))[0].translation).toBeUndefined();
    expect((await withTranslations([known], 'mai'))[0].translation).toBeUndefined();
  });
});
