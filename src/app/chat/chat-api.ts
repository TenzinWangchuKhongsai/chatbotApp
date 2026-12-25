import { environment } from '../../environments/environment';
import { Passage } from './answer';

/** Why there is no (complete) answer. The words for each are in the i18n files, under "problems". */
export type Problem = 'offline' | 'busy' | 'blocked' | 'lost' | 'wait' | 'other';

/** The events of an answer, described in padho-backend-python/gemini_proxy.py */
export type ChatEvent =
  | { type: 'verses'; passages: Passage[]; danger: boolean }
  | { type: 'text'; text: string }
  | { type: 'restart' }
  | { type: 'done' }
  | { type: 'error'; reason: Problem };

/** The fields of ChatRequest in padho-backend-python/models.py */
export interface ChatRequest {
  question: string;
  perspective: string;
  language: string;
  challenge: boolean;
  history: { role: 'user' | 'model'; text: string }[];
}

/** Asks our backend, which holds the Gemini key. The last event is always "done" or "error". */
export async function* askBackend(request: ChatRequest, signal: AbortSignal): AsyncGenerator<ChatEvent> {
  const response = await fetch(`${environment.apiUrl}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
    signal,
  }).catch(() => null);

  if (!response?.ok || !response.body) {
    const status = response?.status ?? 0;
    yield { type: 'error', reason: !status ? 'offline' : status === 429 ? 'wait' : status >= 500 ? 'busy' : 'other' };
    return;
  }

  // A piece from the network can end anywhere, even inside a letter
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let unfinished = '';
  try {
    for (let piece = await reader.read(); !piece.done; piece = await reader.read()) {
      const lines = (unfinished + decoder.decode(piece.value, { stream: true })).split('\n');
      unfinished = lines.pop() ?? '';
      for (const line of lines.filter(l => l.startsWith('data:'))) {
        const event: ChatEvent = JSON.parse(line.slice(5));
        yield event;
        if (event.type === 'done' || event.type === 'error') return;
      }
    }
  } catch {
    // The connection broke off
  }
  yield { type: 'error', reason: 'lost' };
}
