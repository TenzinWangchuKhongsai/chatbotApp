import { Injectable, signal } from '@angular/core';

/** Languages in which browsers write down speech, with the codes they expect. */
const HEARD: Record<string, string> = {
  en: 'en-IN', hi: 'hi-IN', bn: 'bn-IN', te: 'te-IN', mr: 'mr-IN', ta: 'ta-IN',
  gu: 'gu-IN', kn: 'kn-IN', ml: 'ml-IN', ur: 'ur-IN', ne: 'ne-NP',
};

/** What went wrong while listening, as the name of the text to show. */
export type ListenProblem = 'noMicrophone' | 'noSpeech' | 'noInternet';

const PROBLEMS: Record<string, ListenProblem> = {
  'not-allowed': 'noMicrophone',
  'service-not-allowed': 'noMicrophone',
  'audio-capture': 'noMicrophone',
  'language-not-supported': 'noSpeech',
  'network': 'noInternet',
};

/** The parts a text is read in. Browsers stop in the middle of long ones. */
export function sentences(text: string): string[] {
  return (text.match(/[^.!?।॥۔؟\n]+[.!?।॥۔؟]*/g) ?? []).map(s => s.trim()).filter(s => /[\p{L}\p{N}]/u.test(s));
}

/** Speech, as far as the browser offers it: spoken questions, and answers read aloud. */
@Injectable({ providedIn: 'root' })
export class VoiceService {
  readonly listening = signal(false);

  /** What is being read aloud, so that its button can offer to stop. */
  readonly reading = signal<object | null>(null);

  private readonly voices = signal<SpeechSynthesisVoice[]>([]);
  private readonly Recognition = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition;
  private recognition?: any;
  private queue: SpeechSynthesisUtterance[] = [];  // Chrome forgets those that nobody holds on to

  constructor() {
    if (!('speechSynthesis' in window)) return;
    const load = () => this.voices.set(speechSynthesis.getVoices());
    load();
    speechSynthesis.addEventListener?.('voiceschanged', load);
    window.addEventListener('pagehide', () => this.stopReading());
  }

  // ── Listening ─────────────────────────────────────────────────────────────

  canListen(language: string): boolean {
    return !!this.Recognition && language in HEARD;
  }

  /** Listens to one question. `heard` gets the words so far, again and again. */
  listen(language: string, heard: (text: string) => void): Promise<ListenProblem | null> {
    this.stopReading();
    const recognition = this.recognition = new this.Recognition();
    recognition.lang = HEARD[language];
    recognition.interimResults = true;
    recognition.onresult = (event: any) =>
      heard(Array.from<any>(event.results).map(result => result[0].transcript).join(''));

    this.listening.set(true);
    return new Promise(done => {
      let problem: ListenProblem | null = null;
      recognition.onerror = (event: any) => problem = PROBLEMS[event.error] ?? null;
      recognition.onend = () => {
        this.listening.set(false);
        done(problem);
      };
      recognition.start();
    });
  }

  stopListening() {
    this.recognition?.stop();
  }

  // ── Reading aloud ─────────────────────────────────────────────────────────

  canRead(language: string): boolean {
    return !!this.voice(language);
  }

  read(item: object, text: string, language: string) {
    this.stopReading();
    const voice = this.voice(language);
    const queue = this.queue = sentences(text).map(sentence => new SpeechSynthesisUtterance(sentence));
    if (!voice || !queue.length) return;

    this.reading.set(item);
    queue[queue.length - 1].onend = () => {
      if (this.queue === queue) this.reading.set(null);
    };
    for (const utterance of queue) {
      utterance.voice = voice;
      utterance.lang = voice.lang.replace('_', '-');
      utterance.onerror = () => {
        if (this.queue === queue) this.stopReading();
      };
      speechSynthesis.speak(utterance);
    }
  }

  stopReading() {
    this.queue = [];
    this.reading.set(null);
    if ('speechSynthesis' in window) speechSynthesis.cancel();
  }

  /** An Indian voice if there is one: "hi-IN", on Android "hi_IN". */
  private voice(language: string): SpeechSynthesisVoice | undefined {
    const voices = this.voices().filter(v => language && v.lang.split(/[-_]/)[0].toLowerCase() === language);
    return voices.find(v => v.lang.endsWith('IN')) ?? voices[0];
  }
}
