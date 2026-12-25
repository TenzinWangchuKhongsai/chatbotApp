import { Component, computed, effect, ElementRef, inject, OnDestroy, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { IonContent, IonFooter, IonHeader, IonIcon, IonToolbar } from '@ionic/angular/standalone';

import { Answer, answerAsText } from '../chat/answer';
import { AnswerComponent } from '../chat/answer.component';
import { askBackend, Problem } from '../chat/chat-api';
import { Library } from '../chat/library';
import { ShareService } from '../chat/share.service';
import { withTranslations } from '../daily/daily';
import { DailyVerseComponent } from '../daily/daily-verse.component';
import { I18nService, Texts } from '../i18n/i18n.service';
import { Language, LANGUAGES } from '../languages';
import { PERSPECTIVES } from '../perspectives';
import { SymbolComponent } from '../symbol.component';
import { ThemeService } from '../theme.service';
import { VoiceService } from '../voice.service';

const MAX_TURN_CHARS = 30000;  // Same limit as ChatTurn in the backend's models.py

/** A question in the chat, with as much of its answer as has arrived. */
interface Turn extends Answer {
  state: 'choosing' | 'writing' | 'done' | Problem;
}

type Panel = 'menu' | 'language' | 'history' | 'saved';

@Component({
  selector: 'app-home',
  templateUrl: './home.page.html',
  styleUrl: './home.page.scss',
  imports: [AnswerComponent, DailyVerseComponent, FormsModule, IonContent, IonFooter, IonHeader, IonIcon, IonToolbar, RouterLink, SymbolComponent],
})
export class HomePage implements OnDestroy {
  protected readonly i18n = inject(I18nService);
  protected readonly t = this.i18n.t;
  protected readonly library = inject(Library);
  protected readonly theme = inject(ThemeService);
  protected readonly voice = inject(VoiceService);
  private readonly share = inject(ShareService);

  private readonly input = viewChild.required<ElementRef<HTMLTextAreaElement>>('input');
  private readonly sheet = viewChild.required<ElementRef<HTMLDialogElement>>('sheet');
  private readonly content = viewChild.required(IonContent);

  protected readonly perspectives = PERSPECTIVES;
  protected readonly perspective = signal('all');
  protected readonly turns = signal<Turn[]>([]);
  protected readonly draft = signal('');
  protected readonly offline = signal(!navigator.onLine);
  private request?: AbortController;  // The answer being written

  // ── Connection ────────────────────────────────────────────────────────────

  private readonly checkConnection = () => this.offline.set(!navigator.onLine);

  constructor() {
    window.addEventListener('online', this.checkConnection);
    window.addEventListener('offline', this.checkConnection);

    // On phones not all perspectives fit side by side
    effect(() => {
      const id = this.perspective();
      setTimeout(() => document.getElementById(`tab-${id}`)?.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }));
    });
  }

  /** Ionic keeps this page alive behind the other pages. */
  ionViewWillLeave() {
    this.voice.stopReading();
    this.voice.stopListening();
  }

  ngOnDestroy() {
    this.request?.abort();
    window.removeEventListener('online', this.checkConnection);
    window.removeEventListener('offline', this.checkConnection);
  }

  // ── Start ─────────────────────────────────────────────────────────────────

  private readonly lastQuestion = signal('');

  /** Example questions. After a change of perspective, the question asked before comes first. */
  protected readonly examples = computed(() => {
    const examples = this.t().questions[this.perspective() as keyof Texts['questions']];
    return [...new Set([this.lastQuestion(), ...examples])].filter(Boolean);
  });

  protected readonly purpose = computed(() => {
    const id = this.perspective();
    if (id === 'all') return this.t().purpose;
    return (id in this.t().books ? this.t().purposeOne : this.t().purposeNoVerse).replace('{name}', this.name(id));
  });

  protected name(id: string): string {
    return this.t().names[id as keyof Texts['names']];
  }

  protected choose(perspective: string) {
    this.startOver();
    this.perspective.set(perspective);
  }

  protected askAbout(verse: { perspective: string; question: string }) {
    this.choose(verse.perspective);
    this.ask(verse.question);
  }

  protected startOver() {
    this.request?.abort();
    this.voice.stopReading();
    this.lastQuestion.set(this.turns()[this.turns().length - 1]?.question ?? this.lastQuestion());
    this.turns.set([]);
  }

  // ── Questions and answers ─────────────────────────────────────────────────

  protected send() {
    const question = this.draft().trim();
    if (!question) return;
    this.write('');
    this.ask(question);
  }

  protected retry() {
    const { question, challenge } = this.turns()[this.turns().length - 1];
    this.turns.update(turns => turns.slice(0, -1));
    this.ask(question, challenge);
  }

  protected async ask(question: string, challenge = false) {
    this.request?.abort();
    const request = this.request = new AbortController();
    const { code, name } = this.i18n.language();

    // An answer that was still on its way stays as it is, or goes if nothing has arrived
    const before = this.turns().filter(turn => turn.text).map(turn => this.isBusy(turn) ? { ...turn, state: 'done' as const } : turn);
    let turn: Turn = { question, challenge, perspective: this.perspective(), language: code, text: '', passages: [], state: 'choosing' };
    const show = (change: Partial<Turn>) => {
      turn = { ...turn, ...change };
      this.turns.set([...before, turn]);
    };
    show({});
    this.scrollToLastTurn();

    const history = before.slice(-3).flatMap(({ question, ...answer }) => [
      { role: 'user' as const, text: question },
      { role: 'model' as const, text: answerAsText({ question, ...answer }, this.t()).slice(0, MAX_TURN_CHARS) },
    ]);
    const events = askBackend({ question, challenge, history, perspective: turn.perspective, language: name }, request.signal);
    for await (const event of events) {
      if (event.type === 'verses') event.passages = await withTranslations(event.passages, code);
      if (request.signal.aborted) return;
      switch (event.type) {
        case 'verses': show({ passages: event.passages, danger: event.danger, state: 'writing' }); break;
        case 'text': show({ text: turn.text + event.text }); break;
        case 'restart': show({ text: '' }); break;
        case 'error': show({ state: event.reason }); break;
        case 'done':
          show({ state: 'done' });
          if (!challenge) this.library.remember(turn);
      }
    }
  }

  protected isBusy(turn: Turn): boolean {
    return turn.state === 'choosing' || turn.state === 'writing';
  }

  protected problem(turn: Turn): string {
    return this.t().problems[turn.state as Problem] ?? '';
  }

  /** The words that tell what is happening until there is something to read. */
  protected status(turn: Turn): string {
    if (turn.state === 'choosing') return turn.challenge ? this.t().writing : this.t().choosing;
    if (turn.state === 'writing') return this.t().writing;
    return turn.state === 'done' ? this.t().ready : '';
  }

  // ── Menu, languages, history and saved answers ────────────────────────────

  protected readonly panel = signal<Panel>('menu');
  protected readonly search = signal('');
  protected readonly languages = computed(() => {
    const search = this.search().trim().toLowerCase();
    return LANGUAGES.filter(l => `${l.name} ${l.native}`.toLowerCase().includes(search));
  });

  protected readonly panelTitle = computed(() => ({
    menu: this.t().menu, language: this.t().language, history: this.t().history, saved: this.t().savedAnswers,
  })[this.panel()]);

  protected readonly answers = computed(() => this.panel() === 'saved' ? this.library.saved() : this.library.history());

  protected open(panel: Panel) {
    this.panel.set(panel);
    this.search.set('');
    const sheet = this.sheet().nativeElement;
    if (!sheet.open) sheet.showModal();
    sheet.scrollTop = 0;
  }

  protected close() {
    this.sheet().nativeElement.close();
  }

  protected chooseLanguage(language: Language) {
    this.i18n.choose(language);
    this.close();
  }

  /** Shows an answer from the history or the saved ones, without asking again. */
  protected reopen(answer: Answer) {
    this.close();
    this.startOver();
    this.perspective.set(answer.perspective);
    if (answer.text) {
      this.turns.set([{ ...answer, state: 'done' }]);
      this.content().scrollToTop();
    } else {
      this.write(answer.question);  // older versions kept only the question
    }
  }

  protected shareApp() {
    this.close();
    this.share.share(`${this.t().title}. ${this.t().purpose}`);
  }

  // ── Input ─────────────────────────────────────────────────────────────────

  protected onEnter(event: Event) {
    const { shiftKey, isComposing } = event as KeyboardEvent;
    // While composing, Enter confirms a word typed with an Indian-language keyboard
    if (shiftKey || isComposing) return;
    event.preventDefault();
    this.send();
  }

  /** Writes what the person says into the box. They can correct it before they send it. */
  protected async listen() {
    if (this.voice.listening()) return this.voice.stopListening();
    const problem = await this.voice.listen(this.i18n.language().code, text => this.write(text));
    if (problem) this.share.toast(this.t()[problem]);
  }

  private write(text: string) {
    this.draft.set(text);
    setTimeout(() => this.fitInput());
  }

  /** Makes the box as tall as its text. */
  protected fitInput() {
    const input = this.input().nativeElement;
    const borders = input.offsetHeight - input.clientHeight;
    input.style.height = 'auto';
    input.style.height = `${input.scrollHeight + borders}px`;
  }

  private scrollToLastTurn() {
    setTimeout(() => document.querySelector('.turn:last-child')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50);
  }
}
