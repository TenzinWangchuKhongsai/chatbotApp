import { AfterViewInit, Component, computed, ElementRef, inject, input, output, signal, viewChild } from '@angular/core';
import { IonIcon } from '@ionic/angular/standalone';

import { I18nService } from '../i18n/i18n.service';
import { direction, LANGUAGES } from '../languages';
import { cite, Passage } from './answer';
import { Neighbour, readAround, Surroundings } from './chat-api';

/** A panel that shows a verse among its neighbours, with what a commentator says about it. */
@Component({
  selector: 'app-around',
  imports: [IonIcon],
  templateUrl: './around.component.html',
  styleUrl: './around.component.scss',
})
export class AroundComponent implements AfterViewInit {
  readonly passage = input.required<Passage>();
  readonly language = input('');  // Code
  readonly closed = output<void>();

  protected readonly t = inject(I18nService).t;
  protected readonly sheet = viewChild.required<ElementRef<HTMLDialogElement>>('sheet');
  protected readonly found = signal<Surroundings | null | undefined>(undefined);  // Null: it could not be loaded

  protected readonly title = computed(() => cite(this.passage(), this.t()));
  protected readonly verses = computed(() => this.found()?.verses.map(verse => ({ ...verse, ...this.meaning(verse) })) ?? []);

  ngAfterViewInit() {
    this.sheet().nativeElement.showModal();
    this.load();
  }

  protected async load() {
    this.found.set(undefined);
    const language = LANGUAGES.find(l => l.code === this.language())?.name ?? 'English';
    this.found.set(await readAround(this.passage(), language));
    setTimeout(() => this.sheet().nativeElement.querySelector('.here')?.scrollIntoView({ block: 'nearest' }));
  }

  protected direction = direction;

  /** The translation by a person, or the English that is stored. */
  private meaning(verse: Neighbour) {
    return verse.translation ? { meaning: verse.translation, meaningLanguage: this.language() }
      : { meaning: verse.english, meaningLanguage: 'en' };
  }
}
