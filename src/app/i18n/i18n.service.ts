import { Injectable, signal } from '@angular/core';

import { direction, Language, LANGUAGES } from '../languages';
import { read, write } from '../storage';
import en from './en.json';

export type Texts = typeof en;

const KEY = 'pasi_lang';

/** The languages the page is translated into. tools/translate.py makes these files. */
const FILES: Record<string, () => Promise<{ default: Texts }>> = {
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

/** The page in a language that most people who read these languages also read. */
const CLOSEST: Record<string, string> = { mai: 'hi', bho: 'hi', raj: 'hi', chhattisgarhi: 'hi', doi: 'hi', ks: 'ur' };

const byCode = (code?: string) => LANGUAGES.find(l => l.code === code);

/** The language of the reader, and the words of the page in it. */
@Injectable({ providedIn: 'root' })
export class I18nService {
  /** The language of the answers: the one the reader chose, or the first one of their device. */
  readonly language = signal(byCode(read(KEY)?.code) ?? byCode(navigator.language.split('-')[0]) ?? LANGUAGES[0]);

  /** Code of the language the page is shown in. */
  readonly page = signal('en');
  readonly t = signal<Texts>(en);

  async choose(language: Language) {
    this.language.set(language);
    write(KEY, language);
    await this.load();
  }

  /** Loads the words of the page in the chosen language. */
  async load() {
    const { code } = this.language();
    const page = code in FILES ? code : CLOSEST[code] ?? 'en';
    let texts = en;
    try {
      if (page !== 'en') texts = (await FILES[page]()).default;
    } catch {
      return;  // No connection: the page stays in the language it has
    }
    if (this.language().code !== code) return;  // Another one was chosen meanwhile

    this.t.set(texts);
    this.page.set(page);
    document.documentElement.lang = page;
    document.documentElement.dir = direction(page);
  }
}
