import { Component, computed, inject, input } from '@angular/core';
import { IonIcon } from '@ionic/angular/standalone';

import { I18nService } from '../i18n/i18n.service';
import { direction } from '../languages';
import { SymbolComponent } from '../symbol.component';
import { cite, Passage } from './answer';
import { ShareService, SITE } from './share.service';
import { drawVerse } from './verse-picture';

/** A verse in a ruled frame, like a page of an old manuscript. Without a passage the frame is empty. */
@Component({
  selector: 'app-verse',
  imports: [IonIcon, SymbolComponent],
  templateUrl: './verse.component.html',
  styleUrl: './verse.component.scss',
})
export class VerseComponent {
  readonly perspective = input.required<string>();
  readonly passage = input<Passage>();
  readonly translation = input('');   // By the AI, in the language of the reader
  readonly language = input('');      // Code of that language
  readonly writing = input(false);    // The translation may still be on its way

  protected readonly t = inject(I18nService).t;
  private readonly share = inject(ShareService);

  protected readonly view = computed(() => {
    const passage = this.passage();
    if (!passage) return null;

    const scripture = passage.original || passage.english;
    const language = passage.original ? passage.lang : 'en';
    const waiting = this.writing() && this.language() !== 'en' && !this.translation();
    // Without a translation by the AI, the English of the stored scripture helps
    const meaning = this.translation() || (waiting || !passage.original ? '' : passage.english);
    const meaningLanguage = this.translation() ? this.language() : 'en';

    return {
      scripture, language, waiting, meaning, meaningLanguage,
      direction: direction(language),
      meaningDirection: direction(meaningLanguage),
      size: scripture.length > 300 ? 'small' : scripture.length > 130 ? 'medium' : 'large',
      place: cite(passage, this.t()).replace(/ (?=\d)/g, '\u00a0'),  // a number stays with the word before it
      proof: this.translation() || !passage.by ? this.t().exactAi
        : (passage.original ? this.t().exactBy : this.t().exact).replace('{name}', passage.by),
    };
  });

  protected sharePicture() {
    this.share.sharePicture(drawVerse({ perspective: this.perspective(), site: SITE, ...this.view()! }));
  }
}
