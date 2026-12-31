import { Injectable, signal } from '@angular/core';

import { PERSPECTIVES } from '../perspectives';
import { read, write } from '../storage';
import { Answer, answerParts, Passage } from './answer';

const HISTORY_KEY = 'pasi_history';
const SAVED_KEY = 'pasi_bookmarks';
const VERSES_KEY = 'pasi_verses';

/** A verse the reader saved, with the language of its translation. */
export interface SavedVerse {
  passage: Passage;
  language: string;
}

/** Reads a list of answers, including what older versions of the app have saved. */
function load(key: string): Answer[] {
  const items = read(key);
  return (Array.isArray(items) ? items.filter(Boolean) : []).map((item: any) => {
    if (item.perspective) return item.danger ? { ...item, concern: 'suicide' } : item;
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
const plain = ({ question, perspective, language, text, passages, versus, concern, hostile, challenge, thoughts }: Answer): Answer =>
  ({ question, perspective, language, text, passages, versus, concern, hostile, challenge, thoughts });

/** The answers kept in this browser: the most recent ones, and those the reader saved. */
@Injectable({ providedIn: 'root' })
export class Library {
  readonly history = signal(load(HISTORY_KEY));
  readonly saved = signal(load(SAVED_KEY));
  readonly verses = signal(this.loadVerses());

  remember(answer: Answer) {
    // On a shared phone, others should not come across a question about suicide or violence
    if (answer.hostile || answerParts(answer).care) return;
    const others = load(HISTORY_KEY).filter(a =>
      a.question !== answer.question || a.perspective !== answer.perspective || `${a.versus ?? ''}` !== `${answer.versus ?? ''}`);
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

  /** What the reader wrote about an answer. */
  thoughts(answer: Answer): string {
    return this.saved().find(same(answer))?.thoughts ?? '';
  }

  /** Keeps what the reader wrote, and saves the answer with it. Returns whether that worked. */
  writeThoughts(answer: Answer, thoughts: string): boolean {
    const now = load(SAVED_KEY);
    const changed = now.some(same(answer)) ? now.map(a => same(answer)(a) ? { ...a, thoughts } : a)
      : [{ ...plain(answer), thoughts }, ...now].slice(0, 100);
    if (!write(SAVED_KEY, changed)) return false;
    this.saved.set(changed);
    return true;
  }

  isVerseSaved(passage: Passage): boolean {
    return this.verses().some(v => v.passage.id === passage.id && v.passage.ref === passage.ref);
  }

  /** Saves the verse, or removes it. Returns whether that worked. */
  toggleVerse(passage: Passage, language: string): boolean {
    const now = this.loadVerses();
    const others = now.filter(v => v.passage.id !== passage.id || v.passage.ref !== passage.ref);
    const changed = others.length < now.length ? others : [{ passage, language }, ...now].slice(0, 200);
    if (!write(VERSES_KEY, changed)) return false;
    this.verses.set(changed);
    return true;
  }

  private loadVerses(): SavedVerse[] {
    const items = read(VERSES_KEY);
    return Array.isArray(items) ? items.filter(item => item?.passage?.ref) : [];
  }
}
