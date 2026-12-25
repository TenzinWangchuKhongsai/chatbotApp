import { askBackend, ChatEvent } from './chat-api';

const REQUEST = { question: 'Why?', perspective: 'islam', language: 'Hindi', challenge: false, history: [] };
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
    const sent = [{ type: 'verses', passages: [], danger: false }, { type: 'text', text: 'क्षमा 🕊️' }, { type: 'done' }];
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
