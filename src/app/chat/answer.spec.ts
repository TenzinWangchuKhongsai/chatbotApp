import en from '../i18n/en.json';
import hindi from '../i18n/hi.json';
import { Answer, answerAsText, answerParts, answerToRead, cite, Passage } from './answer';

const verse = (id: string, ref: string): Passage =>
  ({ id, ref, original: `original ${ref}`, lang: 'sa', english: `english ${ref}`, by: 'Someone', url: 'https://example.org' });
const answer = (text: string, more: Partial<Answer> = {}): Answer =>
  ({ question: 'Why?', perspective: 'all', language: 'hi', text, passages: [], ...more });

const COMPARISON = `@@shared
सब दया सिखाते हैं।
@@differ
पुनर्जन्म पर मतभेद है।
@@root
आत्मा को वे अलग समझते हैं।
@@islam
**क्षमा** बेहतर है।
> पंक्ति एक
> पंक्ति दो
पहला वाक्य।
दूसरा वाक्य।
@@jainism
किसी को चोट न दें।
अहिंसा सबसे बड़ा धर्म है।`;

describe('answerParts', () => {
  it('sorts a comparison into its parts, with the verse of each tradition', () => {
    const parts = answerParts(answer(COMPARISON, { passages: [verse('islam', '42:40')] }));
    expect(parts.shared).toBe('सब दया सिखाते हैं।');
    expect(parts.differ).toBe('पुनर्जन्म पर मतभेद है।');
    expect(parts.root).toBe('आत्मा को वे अलग समझते हैं।');
    expect(parts.traditions).toEqual([
      { id: 'islam', headline: 'क्षमा बेहतर है।', translation: 'पंक्ति एक\nपंक्ति दो', text: 'पहला वाक्य।\nदूसरा वाक्य।', passage: verse('islam', '42:40') },
      { id: 'jainism', headline: 'किसी को चोट न दें।', translation: '', text: 'अहिंसा सबसे बड़ा धर्म है।', passage: undefined },
    ]);
    expect(parts.verses).toEqual([]);
    expect(parts.text).toBe('');
  });

  it('shows all nine rows with their verses before Gemini has written a word', () => {
    const parts = answerParts(answer('', { passages: [verse('hinduism', '2:47')] }), true);
    expect(parts.traditions.length).toBe(9);
    expect(parts.traditions[1].passage?.ref).toBe('2:47');
  });

  it('compares only the two traditions that were chosen', () => {
    const versus = ['science', 'islam'];
    expect(answerParts(answer('', { versus }), true).traditions.map(t => t.id)).toEqual(versus);
    expect(answerParts(answer(COMPARISON, { versus, passages: [verse('islam', '42:40')] })).traditions.map(t => t.id)).toEqual(['islam']);
  });

  it('pairs the verses of one perspective with their translations', () => {
    const parts = answerParts(answer('@@1\n> पहला\n@@2\n> दूसरा\n@@answer\nउत्तर\n\nऔर **एक** बात', {
      perspective: 'hinduism', passages: [verse('hinduism', '2:47'), verse('hinduism', '2:48')],
    }));
    expect(parts.verses.map(v => [v.passage.ref, v.translation])).toEqual([['2:47', 'पहला'], ['2:48', 'दूसरा']]);
    expect(parts.text).toBe('उत्तर\n\nऔर **एक** बात');
  });

  it('finds the translation of a verse even without its > marks', () => {
    const parts = answerParts(answer('@@1\nपहली पंक्ति\nदूसरी पंक्ति\n@@answer\nउत्तर', {
      perspective: 'hinduism', passages: [verse('hinduism', '2:47')],
    }));
    expect(parts.verses[0].translation).toBe('पहली पंक्ति\nदूसरी पंक्ति');
    expect(parts.text).toBe('उत्तर');
  });

  it('prefers the stored translation of a well-known verse', () => {
    const passages = [{ ...verse('islam', '42:40'), translation: 'जाँचा हुआ' }];
    expect(answerParts(answer(COMPARISON, { passages })).traditions[0].translation).toBe('जाँचा हुआ');
    expect(answerParts(answer('', { passages }), true).traditions[0].translation).toBe('जाँचा हुआ');
  });

  it('leaves out a translation that only repeats the original', () => {
    const passage = { ...verse('sikhism', '62'), original: 'ਸਚਹੁ ਓਰੈ ਸਭੁ ਕੋ\nਉਪਰਿ ਸਚੁ ਆਚਾਰੁ ॥੫॥' };
    const one = (text: string, writing = false) =>
      answerParts(answer(text, { perspective: 'sikhism', passages: [passage] }), writing).verses[0].translation;
    expect(one('@@1\n> ਸਚਹੁ ਓਰੈ ਸਭੁ ਕੋ ਉਪਰਿ ਸਚੁ ਆਚਾਰੁ॥\n@@answer\nਉੱਤਰ')).toBe('');
    expect(one('@@1\n> ਸਚਹੁ ਓਰੈ', true)).toBe('');
    expect(one('@@1\n> ਸੱਚ ਸਭ ਤੋਂ ਉੱਚਾ ਹੈ।\n@@answer\nਉੱਤਰ')).toBe('ਸੱਚ ਸਭ ਤੋਂ ਉੱਚਾ ਹੈ।');
  });

  it('never shows half of an @@ line while it is being written', () => {
    for (let end = 1; end <= COMPARISON.length; end++) {
      const parts = answerParts(answer(COMPARISON.slice(0, end)), true);
      expect(JSON.stringify(parts)).not.toContain('@');
    }
  });

  it('stays readable when Gemini changes the layout', () => {
    const loose = answerParts(answer('**@@Shared:** All agree.\n\n## @@islam 1\nForgive.\n@@அனைத்தும்\nMore words'));
    expect(loose.shared).toBe('All agree.');
    expect(loose.traditions).toEqual([{ id: 'islam', headline: '1', text: 'Forgive.', passage: undefined, translation: '' }]);
    expect(loose.text).toBe('More words');

    const none = answerParts(answer('### Islam\nForgive.', { passages: [verse('islam', '42:40')] }));
    expect(none.text).toBe('### Islam\nForgive.');
    expect(none.traditions.map(t => t.passage?.ref)).toEqual(['42:40']);
  });

  it('stays a comparison when it breaks off early', () => {
    const passages = [verse('islam', '42:40'), verse('hinduism', '2:47')];
    const parts = answerParts(answer('@@shared\nMost trad', { passages }));
    expect(parts.shared).toBe('Most trad');
    expect(parts.traditions.map(t => t.id)).toEqual(['islam', 'hinduism']);
    expect(parts.verses).toEqual([]);
    expect(answerAsText(answer('@@shared\nMost trad', { passages }), en)).toContain('\n\nIslam\noriginal 42:40');
  });

  it('shows answers of older versions, which are only text', () => {
    const parts = answerParts(answer('### 1. Islam\n**Quran 2:286**'));
    expect(parts.text).toBe('### 1. Islam\n**Quran 2:286**');
    expect(parts.traditions).toEqual([]);
  });

  it('shows the helpline when the backend or Gemini asks for it', () => {
    expect(answerParts(answer('Take care')).care).toBe('');
    expect(answerParts(answer('Take care', { concern: 'violence' })).care).toBe('violence');
    const parts = answerParts(answer('@@care\n@@answer\nI am glad you wrote.', { perspective: 'science' }));
    expect(parts.care).toBe('suicide');
    expect(parts.text).toBe('I am glad you wrote.');
  });

  it('shows the helpline from the first moment when the question itself says it', () => {
    const parts = answerParts(answer('', { question: 'I want to end my life' }), true);
    expect(parts.care).toBe('suicide');
    expect(parts.traditions.length).toBe(9);
  });
});

describe('cite', () => {
  it('names the place of a verse in the language of the page', () => {
    const place = (id: string, ref: string) => cite(verse(id, ref), hindi);
    expect(cite(verse('christianity', '1 Corinthians 13:4–7'), en)).toBe('Bible, 1 Corinthians 13:4–7');
    expect(place('christianity', '1 Corinthians 13:4–7')).toBe('बाइबिल, 1 कुरिन्थियों 13:4–7');
    expect(place('judaism', 'Song of Songs 2:4')).toBe('हिब्रू बाइबिल, श्रेष्ठगीत 2:4');
    expect(place('sikhism', '62, Guru Nanak Dev')).toBe('गुरु ग्रंथ साहिब, अंग 62, गुरु नानक देव');
    expect(place('hinduism', '2:47')).toBe('भगवद्गीता 2:47');
  });
});

describe('answerAsText', () => {
  it('holds the verses, their source and no marks', () => {
    const text = answerAsText(answer(COMPARISON, { passages: [verse('islam', '42:40')] }), en);
    expect(text).toContain('What they share\nसब दया सिखाते हैं।');
    expect(text).toContain('Islam: क्षमा बेहतर है।\noriginal 42:40\nenglish 42:40\nQuran 42:40\nपहला वाक्य।');
    expect(text).not.toMatch(/[@*>]/);
  });

  it('passes on the translation of a person, but none the AI has just written', () => {
    const passages = [{ ...verse('islam', '42:40'), translation: 'अनुवाद', translator: 'Someone' }];
    const text = answerAsText(answer(COMPARISON, { passages }), en);
    expect(text).toContain('original 42:40\nअनुवाद\nQuran 42:40');
    expect(text).not.toContain('पंक्ति एक');
  });
});

describe('answerToRead', () => {
  it('holds only the main points of a comparison', () => {
    const text = answerToRead(answer(COMPARISON, { passages: [verse('islam', '42:40')] }), en);
    expect(text).toBe('What they share\nसब दया सिखाते हैं।\nWhere they differ\nपुनर्जन्म पर मतभेद है।\nWhy they differ\nआत्मा को वे अलग समझते हैं।\nIslam: क्षमा बेहतर है।\nJainism: किसी को चोट न दें।');
  });

  it('leaves the original out, which the voice could not pronounce', () => {
    const one = { perspective: 'hinduism', passages: [verse('hinduism', '2:47')] };
    expect(answerToRead(answer('@@1\n> पहला\n@@answer\n**उत्तर**', one), en)).toBe('उत्तर');
    const known = { ...one, passages: [{ ...verse('hinduism', '2:47'), translation: 'जाँचा हुआ' }] };
    expect(answerToRead(answer('@@answer\n**उत्तर**', known), en)).toBe('जाँचा हुआ\nउत्तर');
    expect(answerToRead(answer('@@answer\nAnswer', { ...one, language: 'en' }), en)).toBe('english 2:47\nAnswer');
  });
});
