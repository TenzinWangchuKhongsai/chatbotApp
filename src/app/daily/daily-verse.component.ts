import { Component, computed, effect, inject, input, output, signal } from '@angular/core';
import { IonIcon } from '@ionic/angular/standalone';

import { cite, Passage } from '../chat/answer';
import { VerseComponent } from '../chat/verse.component';
import { I18nService } from '../i18n/i18n.service';
import { loadDailyVerse } from './daily';

/** A verse for today, which the reader can ask about and share. */
@Component({
  selector: 'app-daily-verse',
  imports: [IonIcon, VerseComponent],
  template: `
    @if (hasVerses() && verse() !== null) {
      <h2>{{ t().daily }}</h2>
      <app-verse [perspective]="verse()?.id ?? perspective()" [passage]="verse() ?? undefined"
        [translation]="verse()?.translation ?? ''" [language]="i18n.page()">
        <button class="action" (click)="askAbout()"><ion-icon name="chatbubble-outline" aria-hidden="true" />{{ t().askVerse }}</button>
      </app-verse>
    }`,
  styles: `
    h2 {
      margin: 0 0 -4px;
      font: 400 19px/1.35 var(--font-book);
      color: var(--gold-light);
    }
  `,
})
export class DailyVerseComponent {
  readonly perspective = input.required<string>();
  readonly ask = output<{ perspective: string; question: string }>();

  protected readonly i18n = inject(I18nService);
  protected readonly t = this.i18n.t;
  protected readonly verse = signal<Passage | null | undefined>(undefined);  // Null if it can't be loaded

  /** Jainism and science have no stored scripture. */
  protected readonly hasVerses = computed(() => this.perspective() === 'all' || this.perspective() in this.t().books);

  constructor() {
    effect(async () => {
      const perspective = this.perspective(), language = this.i18n.page();
      const verse = await loadDailyVerse(perspective, language).catch(() => null);
      if (perspective === this.perspective() && language === this.i18n.page()) this.verse.set(verse);
    });
  }

  protected askAbout() {
    const passage = this.verse()!;
    const place = cite({ ...passage, ref: passage.ref.split(', ')[0] }, this.t());  // without the author
    this.ask.emit({ perspective: passage.id, question: this.t().verseQuestion.replace('{verse}', place) });
  }
}
