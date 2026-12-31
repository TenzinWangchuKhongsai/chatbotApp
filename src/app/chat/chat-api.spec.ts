import { askBackend, ChatEvent, readAround, sendReport } from './chat-api';

const REQUEST = { question: 'Why?', perspective: 'islam', language: 'Hindi', challenge: false, versus: [], history: [] };
const line = (event: object) => `data: ${JSON.stringify(event)}\n\n`;

/** Answers fetch with these bytes, cut into pieces of the given size. */
function answerWith(text: string, size = 1000, breaksOff = false) {
  const bytes = new TextEncoder().encode(text);
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (let i = 0; i < bytes.length; i += size) controller.enqueue(bytes.slice(i, i + size));
      if (!breaksOff) controller.close();
    },
    pull(controller) { if (breaksOff) controller.error(new TypeError('network error')); },
  });
  return spyOn(window, 'fetch').and.resolveTo(new Response(body));
}

async function events(): Promise<ChatEvent[]> {
  const all: ChatEvent[] = [];
  for await (const event of askBackend(REQUEST, new AbortController().signal)) all.push(event);
  return all;
}

describe('askBackend', () => {
  it('puts the events together, even when a piece ends inside a letter', async () => {
    const sent = [{ type: 'verses', passages: [], concern: '', hostile: false }, { type: 'text', text: 'क्षमा 🕊️' }, { type: 'done' }];
    const fetch = answerWith(sent.map(line).join(''), 1);
    expect(await events()).toEqual(sent as ChatEvent[]);
    expect(JSON.parse(fetch.calls.mostRecent().args[1]?.body as string)).toEqual(REQUEST);
  });

  it('keeps what has arrived when the connection breaks off', async () => {
    answerWith(line({ type: 'text', text: 'Half' }), 1000, true);
    expect(await events()).toEqual([{ type: 'text', text: 'Half' }, { type: 'error', reason: 'lost' }]);
  });

  it('notices an answer that just stops', async () => {
    answerWith(line({ type: 'text', text: 'Half' }));
    expect((await events()).pop()).toEqual({ type: 'error', reason: 'lost' });
  });

  it('says why there is no answer', async () => {
    const fetch = spyOn(window, 'fetch').and.rejectWith(new TypeError('Failed to fetch'));
    expect(await events()).toEqual([{ type: 'error', reason: 'offline' }]);
    for (const [status, reason] of [[429, 'wait'], [503, 'busy'], [422, 'other']] as const) {
      fetch.and.resolveTo(new Response('{"detail": "secret"}', { status }));
      expect(await events()).toEqual([{ type: 'error', reason }]);
    }
  });
});

describe('readAround', () => {
  const verse = { id: 'christianity', ref: '1 Corinthians 13:4–7', original: '', lang: 'en', english: '', by: '', url: '' };
  const asked = () => (window.fetch as jasmine.Spy).calls.mostRecent().args[0] as string;

  it('asks for the neighbours of a verse, also of one saved without its key', async () => {
    spyOn(window, 'fetch').and.resolveTo(new Response('{"verses": [], "note": null}'));
    expect(await readAround({ ...verse, key: '1 Corinthians 13:4-7' }, 'Hindi')).toEqual({ verses: [], note: null });
    const first = asked();
    await readAround(verse, 'Hindi');
    expect(asked()).toBe(first);
    expect(first).toContain('book=christianity&key=1+Corinthians+13%3A4-7&language=Hindi');
  });

  it('gives nothing without a connection', async () => {
    spyOn(window, 'fetch').and.rejectWith(new TypeError('Failed to fetch'));
    expect(await readAround(verse, 'Hindi')).toBeNull();
  });
});

describe('sendReport', () => {
  it('sends what is wrong, and says whether it arrived', async () => {
    const fetch = spyOn(window, 'fetch').and.resolveTo(new Response('{}'));
    const answer = { question: 'Why?', perspective: 'all', versus: ['islam', 'science'], language: 'hi', text: 'x'.repeat(9000), passages: [] };
    expect(await sendReport('context', 'No', answer)).toBeTrue();
    const sent = JSON.parse(fetch.calls.mostRecent().args[1]?.body as string);
    expect([sent.kind, sent.comment, sent.perspective, sent.answer.length]).toEqual(['context', 'No', 'islam / science', 6000]);
    fetch.and.resolveTo(new Response('{}', { status: 429 }));
    expect(await sendReport('other', '', answer)).toBeFalse();
  });
});
