import { Injectable, signal } from '@angular/core';

import { PERSPECTIVES } from '../perspectives';
import { read, write } from '../storage';
import { Answer, answerParts } from './answer';

const HISTORY_KEY = 'pasi_history';
const SAVED_KEY = 'pasi_bookmarks';

/** Reads a list of answers, including what older versions of the app have saved. */
function load(key: string): Answer[] {
  const items = read(key);
  return (Array.isArray(items) ? items.filter(Boolean) : []).map((item: any) => {
    if (item.perspective) return item;
    // The history used to hold only questions
    if (typeof item === 'string') return { question: item, perspective: 'all', language: '', text: '', passages: [] };
    return {
      question: item.question || item.religionName || '',
      perspective: PERSPECTIVES.find(p => p.name === item.religionName)?.id ?? 'all',
      language: item.rtl ? 'ur' : '',
      text: item.text ?? '',
      passages: [],
    };
  });
}

const same = (a: Answer) => (b: Answer) =>
  a.question === b.question && a.perspective === b.perspective && a.text === b.text;

/** Only the fields of an answer, without the state it has in the chat. */
const plain = ({ question, perspective, language, text, passages, danger, challenge }: Answer): Answer =>
  ({ question, perspective, language, text, passages, danger, challenge });

/** The answers kept in this browser: the most recent ones, and those the reader saved. */
@Injectable({ providedIn: 'root' })
export class Library {
  readonly history = signal(load(HISTORY_KEY));
  readonly saved = signal(load(SAVED_KEY));

  remember(answer: Answer) {
    // On a shared phone, others should not come across a question about suicide
    if (answerParts(answer).care) return;
    const others = load(HISTORY_KEY).filter(a => a.question !== answer.question || a.perspective !== answer.perspective);
    this.history.set([plain(answer), ...others].slice(0, 50));
    write(HISTORY_KEY, this.history());
  }

  clearHistory() {
    this.history.set([]);
    write(HISTORY_KEY, []);
  }

  isSaved(answer: Answer): boolean {
    return this.saved().some(same(answer));
  }

  /** Saves the answer, or removes it. Returns whether that worked. */
  toggleSaved(answer: Answer): boolean {
    const now = load(SAVED_KEY);  // another tab may have changed them
    const changed = now.some(same(answer)) ? now.filter(a => !same(answer)(a)) : [plain(answer), ...now].slice(0, 100);
    if (!write(SAVED_KEY, changed)) return false;
    this.saved.set(changed);
    return true;
  }
}
