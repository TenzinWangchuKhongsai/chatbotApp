import { Component, computed, inject, input, OnDestroy } from '@angular/core';
import { IonIcon } from '@ionic/angular/standalone';

import { I18nService, Texts } from '../i18n/i18n.service';
import { direction } from '../languages';
import { SymbolComponent } from '../symbol.component';
import { VoiceService } from '../voice.service';
import { Answer, answerAsText, answerParts, answerToRead, cite, Tradition } from './answer';
import { FormatAnswerPipe } from './format-answer';
import { Library } from './library';
import { ShareService } from './share.service';
import { VerseComponent } from './verse.component';

/** An answer with its verses: a comparison of all traditions, or the answer of one. */
@Component({
  selector: 'app-answer',
  imports: [FormatAnswerPipe, IonIcon, SymbolComponent, VerseComponent],
  templateUrl: './answer.component.html',
  styleUrl: './answer.component.scss',
})
export class AnswerComponent implements OnDestroy {
  readonly answer = input.required<Answer>();
  readonly choosing = input(false);  // Gemini is still looking for verses
  readonly writing = input(false);   // The text is not complete yet

  protected readonly t = inject(I18nService).t;
  protected readonly library = inject(Library);
  protected readonly share = inject(ShareService);
  protected readonly voice = inject(VoiceService);

  protected readonly parts = computed(() => answerParts(this.answer(), this.writing()));
  protected readonly direction = computed(() => direction(this.answer().language));

  ngOnDestroy() {
    if (this.isRead()) this.voice.stopReading();
  }

  protected isRead(): boolean {
    return this.voice.reading() === this.answer();
  }

  protected listen() {
    if (this.isRead()) this.voice.stopReading();
    else this.voice.read(this.answer(), answerToRead(this.answer(), this.t()), this.answer().language);
  }

  protected name(id: string): string {
    return this.t().names[id as keyof Texts['names']];
  }

  /** What a tradition says in one sentence. If the answer broke off before it, the place of its verse. */
  protected headline({ headline, passage }: Tradition): string {
    return headline || (passage && !this.writing() ? cite(passage, this.t()) : '');
  }

  protected copy() {
    this.share.copy(this.asText());
  }

  protected send() {
    this.share.share(this.asText());
  }

  protected save() {
    const worked = this.library.toggleSaved(this.answer());
    this.share.toast(!worked ? this.t().saveFailed : this.isSaved() ? this.t().saved : this.t().unsaved);
  }

  protected isSaved(): boolean {
    return this.library.isSaved(this.answer());
  }

  private asText(): string {
    return `${this.answer().question}\n\n${answerAsText(this.answer(), this.t())}`;
  }
}
