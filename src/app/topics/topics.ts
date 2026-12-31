import { Answer } from '../chat/answer';

/** The questions of life that most people bring. Their answers are stored with the app: they cost nothing and need no internet.
    The texts are in tools/topics, and tools/translate.py makes the files here from them. */
export const TOPICS = ['grief', 'anger', 'money', 'doubt', 'marriage', 'forgiveness'] as const;
export type TopicId = typeof TOPICS[number];

export interface Topic {
  answers: Answer[];
  more: string[];  // Questions to ask next. The AI answers these.
}

type Topics = Record<TopicId, Topic>;

const FILES: Record<string, () => Promise<{ default: unknown }>> = {
  en: () => import('./en.json'),
  hi: () => import('./hi.json'),
  bn: () => import('./bn.json'),
  te: () => import('./te.json'),
  mr: () => import('./mr.json'),
  ta: () => import('./ta.json'),
  gu: () => import('./gu.json'),
  kn: () => import('./kn.json'),
  ml: () => import('./ml.json'),
  pa: () => import('./pa.json'),
  or: () => import('./or.json'),
  as: () => import('./as.json'),
  ur: () => import('./ur.json'),
};

/** The topics in a language of the page. Null without a connection, if they were never loaded before. */
export async function loadTopics(language: string): Promise<Topics | null> {
  return (FILES[language] ?? FILES['en'])().then(file => file.default as Topics, () => null);
}
