import { environment } from '../../environments/environment';
import { Answer, Passage } from './answer';
import { Concern } from './care';

/** Why there is no (complete) answer. The words for each are in the i18n files, under "problems". */
export type Problem = 'offline' | 'busy' | 'blocked' | 'lost' | 'wait' | 'today' | 'other';

/** The events of an answer, described in padho-backend-python/gemini_proxy.py */
export type ChatEvent =
  | { type: 'verses'; passages: Passage[]; concern: Concern; hostile: boolean }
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
  versus: string[];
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

/** A verse among its neighbours. The passage itself has "here". */
export interface Neighbour extends Partial<Passage> {
  ref: string;
  original: string;
  english: string;
  here: boolean;
}

export interface Surroundings {
  verses: Neighbour[];
  note: { text: string; by: string; url: string } | null;
}

/** The verses around a passage, with a commentary. Null if the server can't be reached. */
export async function readAround(passage: Passage, language: string): Promise<Surroundings | null> {
  // Verses that older versions saved have no key
  const key = passage.key ?? passage.ref.split(',')[0].replace('–', '-');
  const query = new URLSearchParams({ book: passage.id, key, language });
  const response = await fetch(`${environment.apiUrl}/api/passage?${query}`).catch(() => null);
  return response?.ok ? response.json().catch(() => null) : null;
}

export type ReportKind = 'explanation' | 'translation' | 'context' | 'offensive' | 'other';

/** Tells the makers of the app about a mistake. Returns whether it arrived. */
export async function sendReport(kind: ReportKind, comment: string, answer: Answer): Promise<boolean> {
  const response = await fetch(`${environment.apiUrl}/api/report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      kind,
      comment: comment.slice(0, 1000),
      question: answer.question.slice(0, 2000),
      perspective: answer.versus?.join(' / ') || answer.perspective,
      language: answer.language,
      verses: answer.passages.map(p => `${p.id} ${p.ref}`).join(', ').slice(0, 500),
      answer: answer.text.slice(0, 6000),
    }),
  }).catch(() => null);
  return !!response?.ok;
}
