import { Texts } from '../i18n/i18n.service';
import { PERSPECTIVES } from '../perspectives';
import { Concern, concernIn } from './care';
import { toPlainText } from './format-answer';

/** A verse from the scriptures stored with the backend (scriptures.py). */
export interface Passage {
  id: string;        // The perspective it belongs to
  key?: string;      // Finds it again on the server, with the verses around it
  ref: string;       // "2:47", "Matthew 5:9", "611, Guru Arjan Dev"
  original: string;  // Empty where only English is stored
  lang: string;      // Language of the original
  english: string;
  by: string;        // Who translated it into English, or where a finding was published. Empty: an AI translated it.
  url: string;       // A website where the reader can check it
  latin?: string;        // The original in Latin letters
  translation?: string;  // Into the language of the reader, stored with the app
  translator?: string;   // The person who wrote it. Missing: an AI did, and it was checked before it was stored
  footnotes?: string;    // Of that translator
}

/** A question and its answer, as they are shown and saved. */
export interface Answer {
  question: string;
  perspective: string;
  language: string;     // Code, or empty for answers saved by older versions
  text: string;         // As Gemini wrote it: lines that start with @@ begin a section
  passages: Passage[];
  versus?: string[];    // The two traditions that were asked against each other
  concern?: Concern;    // Someone may be in danger
  hostile?: boolean;    // The question attacks a faith: nothing to share or to keep
  thoughts?: string;    // What the reader wrote about it
  challenge?: boolean;  // Asked with the button that examines the answer before
}

/** What one tradition says, in an answer that compares all of them. */
export interface Tradition {
  id: string;
  headline: string;
  text: string;
  passage?: Passage;
  translation: string;
}

/** An answer, sorted into the parts of the page. */
export interface AnswerParts {
  care: Concern;     // Show helplines first
  shared: string;
  differ: string;
  root: string;      // Why they differ
  traditions: Tradition[];
  verses: { passage: Passage; translation: string }[];
  text: string;  // Everything that has no place of its own
}

const TRADITIONS = PERSPECTIVES.map(p => p.id).filter(id => id !== 'all');
const PLACED = [...TRADITIONS, 'shared', 'differ', 'root', 'care', '1', '2'];

/** Splits the text at its @@ lines. What comes before the first one has an empty id. */
function split(text: string, writing: boolean) {
  const lines = text.split('\n');
  if (writing && lines[lines.length - 1].trimStart().startsWith('@')) lines.pop();  // half of an @@ line

  const sections = [{ id: '', lines: [] as string[] }];
  for (const line of lines) {
    const mark = /^[\s*#]*@@\s*([\p{L}\p{M}\d]+)[\s:*]*(.*)$/u.exec(line);
    if (mark) sections.push({ id: mark[1].toLowerCase(), lines: [mark[2]] });
    else sections[sections.length - 1].lines.push(line);
  }
  return sections;
}

const letters = (text: string) => text.replace(/[^\p{L}\p{M}]/gu, '');

/** A verse in the language of the reader. Empty while Gemini has not written it, or if it only repeats the original. */
function translate(lines: string[], passage?: Passage): string {
  if (passage?.translation) return passage.translation;
  const written = lines.map(l => toPlainText(l)).join('\n').trim();
  return passage && letters(passage.original).startsWith(letters(written)) ? '' : written;
}

export function answerParts(answer: Answer, writing = false): AnswerParts {
  const sections = split(answer.text, writing);
  const lines = (id: string) => sections.find(s => s.id === id)?.lines.map(l => l.trim()).filter(Boolean) ?? [];
  const text = (id: string) => lines(id).filter(l => !l.startsWith('>'));
  const verse = (id: string) => answer.passages.find(p => p.id === id);

  // Answers of older versions have neither verses nor sections: they are only text
  const compares = answer.perspective === 'all' && !answer.challenge && !answer.concern
    && (writing || answer.passages.length > 0 || sections.some(s => TRADITIONS.includes(s.id)));

  return {
    care: answer.concern || concernIn(answer.question) || (sections.some(s => s.id === 'care') ? 'suicide' : ''),
    shared: text('shared').join('\n'),
    differ: text('differ').join('\n'),
    root: text('root').join('\n'),
    traditions: !compares ? [] : (answer.versus?.length ? answer.versus : TRADITIONS).map(id => ({
      id,
      headline: toPlainText(text(id)[0] ?? ''),
      text: text(id).slice(1).join('\n'),
      passage: verse(id),
      translation: translate(lines(id).filter(l => l.startsWith('>')), verse(id)),
    })).filter(t => writing || t.headline || t.passage),
    // These sections hold nothing but the translation, and Gemini sometimes forgets the > marks
    verses: compares ? [] : answer.passages.map((passage, i) => ({ passage, translation: translate(lines(`${i + 1}`), passage) })),
    text: sections.filter(s => !PLACED.includes(s.id)).map(s => s.lines.join('\n').trim()).filter(Boolean).join('\n\n'),
  };
}

/** Whether Gemini has just written this translation. Nobody has checked it, so it is shown only on request. */
export function isHurried(passage: Passage, translation: string): boolean {
  return !!translation && !passage.translation;
}

/** Where a verse stands, for example "Bhagavad Gita 2:47". Bible books and authors get the names of the reader's language. */
export function cite(passage: Passage, t: Texts): string {
  const ref = passage.ref.replace(/\p{L}[\p{L} ]*\p{L}/u, name => t.sources[name as keyof Texts['sources']] ?? name);
  return t.books[passage.id as keyof Texts['books']].replace('{ref}', ref);
}

/** The answer without its question, for copying, sharing and the history that Gemini gets to read. */
export function answerAsText(answer: Answer, t: Texts): string {
  const parts = answerParts(answer);
  const quote = (passage: Passage, translation: string) =>
    [passage.original, isHurried(passage, translation) ? passage.english : translation || passage.english, cite(passage, t)].filter(Boolean).join('\n');

  return [
    parts.shared && `${t.shared}\n${parts.shared}`,
    parts.differ && `${t.differ}\n${parts.differ}`,
    parts.root && `${t.root}\n${parts.root}`,
    ...parts.traditions.map(x => [
      [t.names[x.id as keyof Texts['names']], x.headline].filter(Boolean).join(': '),
      x.passage && quote(x.passage, x.translation),
      x.text,
    ].filter(Boolean).join('\n')),
    ...parts.verses.map(v => quote(v.passage, v.translation)),
    parts.text,
  ].filter(Boolean).map(part => toPlainText(part as string)).join('\n\n');
}

/** What is read aloud. From a comparison only the main points: all nine answers would take too long. */
export function answerToRead(answer: Answer, t: Texts): string {
  const parts = answerParts(answer);
  const verse = (passage: Passage, translation: string) => (isHurried(passage, translation) ? '' : translation) || (answer.language === 'en' ? passage.english : '');

  return [
    parts.shared && `${t.shared}\n${parts.shared}`,
    parts.differ && `${t.differ}\n${parts.differ}`,
    parts.root && `${t.root}\n${parts.root}`,
    ...parts.traditions.filter(x => x.headline).map(x => `${t.names[x.id as keyof Texts['names']]}: ${x.headline}`),
    ...parts.verses.map(v => verse(v.passage, v.translation)),
    parts.text,
  ].filter(Boolean).map(part => toPlainText(part as string)).join('\n');
}
