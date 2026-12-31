import { Injectable, signal } from '@angular/core';

import { PERSPECTIVES } from '../perspectives';

export interface Suggested {
  question: string;
  perspective: string;
  versus: string[];
  send: boolean;  // Ask it at once. Otherwise it only waits in the question box.
}

/** A question that another page, or a link someone has shared, brings to the chat. */
@Injectable({ providedIn: 'root' })
export class Suggestion {
  readonly next = signal<Suggested | null>(null);
}

const isTradition = (id: string) => id !== 'all' && PERSPECTIVES.some(p => p.id === id);

/** The end of a link that opens the app with a question. What follows # stays in the browser: no server sees it. */
export function linkTo({ question, perspective, versus = [] }: { question: string; perspective: string; versus?: string[] }): string {
  return `/home#${new URLSearchParams({ q: question.slice(0, 300), of: versus.join(' ') || perspective })}`;
}

/** Reads such a link. The question is never sent by itself: someone else may have written it. */
export function readLink(fragment: string): Suggested | null {
  const query = new URLSearchParams(fragment);
  const question = query.get('q')?.trim().slice(0, 300);
  if (!question) return null;
  const of = (query.get('of') ?? '').split(' ').filter(isTradition);
  const versus = of.length === 2 && of[0] !== of[1] ? of : [];
  return { question, versus, perspective: of.length === 1 ? of[0] : 'all', send: false };
}
