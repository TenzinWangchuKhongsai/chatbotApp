import { answerParts } from '../chat/answer';
import { LANGUAGES } from '../languages';
import { loadTopics, TOPICS } from './topics';

describe('topics', () => {
  it('are complete in every language of the page', async () => {
    const english = (await loadTopics('en'))!;
    for (const { code } of LANGUAGES.slice(0, 13)) {
      const topics = (await loadTopics(code))!;
      expect(Object.keys(topics)).toEqual([...TOPICS]);
      if (code !== 'en') {
        // An English text stands where tools/translate.py found no translation
        const lines = (x: typeof topics) => Object.values(x).flatMap(t => [...t.more, ...t.answers.flatMap(a => [a.question, ...a.text.split('\n')])]).filter(l => !l.startsWith('@@'));
        const left = new Set(lines(english));
        expect(lines(topics).filter(line => left.has(line))).withContext(code).toEqual([]);
      }
      for (const answer of Object.values(topics).flatMap(topic => topic.answers)) {
        const parts = answerParts(answer);
        expect(parts.shared && parts.differ && parts.root).withContext(answer.question).toBeTruthy();
        expect(parts.traditions.length).toBe(9);
        for (const x of parts.traditions) expect(x.passage && x.headline && x.text).withContext(`${code} ${answer.question} ${x.id}`).toBeTruthy();
        expect(answer.language).toBe(code);
        expect(parts.text).toBe('');
        expect(parts.care).toBe('');
      }
    }
  });

  it('show English where the page has no translation', async () => {
    expect((await loadTopics('sa'))?.grief.answers[0].language).toBe('en');
  });
});
