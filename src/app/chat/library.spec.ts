import { Answer } from './answer';
import { Library } from './library';

const answer = (question: string, more: Partial<Answer> = {}): Answer =>
  ({ question, perspective: 'islam', language: 'en', text: `Answer to ${question}`, passages: [], ...more });

describe('Library', () => {
  beforeEach(() => localStorage.clear());
  afterAll(() => localStorage.clear());

  it('opens what older versions have saved', () => {
    localStorage.setItem('pasi_history', '["What is karma?"]');
    localStorage.setItem('pasi_bookmarks', JSON.stringify([
      { role: 'model', text: '> **Quote:** Peace', question: 'What is peace?', religionName: 'Islam', religionSymbol: '☪' },
      { role: 'model', text: 'جواب', rtl: true, religionName: 'All Perspectives', religionSymbol: '🕊️' },
    ]));
    const library = new Library();
    expect(library.history()).toEqual([{ question: 'What is karma?', perspective: 'all', language: '', text: '', passages: [] }]);
    expect(library.saved()).toEqual([
      { question: 'What is peace?', perspective: 'islam', language: '', text: '> **Quote:** Peace', passages: [] },
      { question: 'All Perspectives', perspective: 'all', language: 'ur', text: 'جواب', passages: [] },
    ]);
  });

  it('survives damaged data', () => {
    localStorage.setItem('pasi_history', '{"not": "a list"}');
    localStorage.setItem('pasi_bookmarks', 'nonsense');
    const library = new Library();
    expect(library.history()).toEqual([]);
    expect(library.saved()).toEqual([]);
  });

  it('keeps the newest answer to a question, and at most 50', () => {
    const library = new Library();
    library.remember(answer('Again', { text: 'old' }));
    for (let i = 0; i < 60; i++) library.remember(answer(`Question ${i}`));
    library.remember(answer('Question 59', { text: 'new' }));
    expect(new Library().history().length).toBe(50);
    expect(new Library().history()[0].text).toBe('new');
    expect(new Library().history()[1].question).toBe('Question 58');
  });

  it('does not keep questions of people in danger', () => {
    const library = new Library();
    library.remember(answer('I cannot go on', { concern: 'violence' }));
    library.remember(answer('मैं अब जीना नहीं चाहता'));
    library.remember(answer('Prove that they are all bad', { hostile: true }));
    expect(localStorage.getItem('pasi_history')).toBeNull();
  });

  it('saves and removes an answer, also when another tab changed the list', () => {
    const library = new Library();
    expect(library.toggleSaved(answer('One'))).toBeTrue();
    new Library().toggleSaved(answer('Two'));
    library.toggleSaved(answer('Three'));
    expect(library.saved().map(a => a.question)).toEqual(['Three', 'Two', 'One']);
    library.toggleSaved(answer('Two'));
    expect(library.isSaved(answer('Two'))).toBeFalse();
    expect(library.isSaved(answer('One'))).toBeTrue();
  });

  it('keeps the thoughts of the reader, and saves the answer with them', () => {
    const library = new Library();
    expect(library.writeThoughts(answer('One'), 'This helped me')).toBeTrue();
    expect(new Library().thoughts(answer('One'))).toBe('This helped me');
    library.writeThoughts(answer('One'), 'Even more now');
    expect(library.saved().length).toBe(1);
    expect(library.thoughts(answer('One'))).toBe('Even more now');
    expect(library.thoughts(answer('Two'))).toBe('');
  });

  it('saves and removes single verses', () => {
    const verse = { id: 'islam', ref: '94:5', original: 'x', lang: 'ar', english: 'y', by: 'z', url: '' };
    const library = new Library();
    library.toggleVerse(verse, 'hi');
    expect(new Library().verses()).toEqual([{ passage: verse, language: 'hi' }]);
    expect(library.isVerseSaved(verse)).toBeTrue();
    library.toggleVerse(verse, 'hi');
    expect(new Library().verses()).toEqual([]);
  });

  it('knows answers to people in danger from older versions', () => {
    localStorage.setItem('pasi_bookmarks', JSON.stringify([{ ...answer('Help'), danger: true }]));
    expect(new Library().saved()[0].concern).toBe('suicide');
  });

  it('says when the storage is full', () => {
    const library = new Library();
    spyOn(Storage.prototype, 'setItem').and.throwError('QuotaExceededError');
    expect(library.toggleSaved(answer('One'))).toBeFalse();
    expect(library.saved()).toEqual([]);
  });
});
