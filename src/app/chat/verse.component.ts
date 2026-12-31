import { Component, computed, inject, input, signal } from '@angular/core';
import { IonIcon } from '@ionic/angular/standalone';

import { I18nService } from '../i18n/i18n.service';
import { direction } from '../languages';
import { SymbolComponent } from '../symbol.component';
import { cite, isHurried, Passage } from './answer';
import { AroundComponent } from './around.component';
import { Library } from './library';
import { ShareService, SITE } from './share.service';
import { drawVerse } from './verse-picture';

/** A verse in a ruled frame, like a page of an old manuscript. Without a passage the frame is empty. */
@Component({
  selector: 'app-verse',
  imports: [AroundComponent, IonIcon, SymbolComponent],
  templateUrl: './verse.component.html',
  styleUrl: './verse.component.scss',
})
export class VerseComponent {
  readonly perspective = input.required<string>();
  readonly passage = input<Passage>();
  readonly translation = input('');   // In the language of the reader: by a person, or by the AI
  readonly language = input('');      // Code of that language
  readonly writing = input(false);    // The translation may still be on its way
  readonly canShare = input(true);

  protected readonly t = inject(I18nService).t;
  protected readonly library = inject(Library);
  private readonly share = inject(ShareService);

  protected readonly showsLatin = signal(false);
  protected readonly showsDraft = signal(false);  // The translation that the AI has just written
  protected readonly around = signal(false);

  protected readonly view = computed(() => {
    const passage = this.passage();
    if (!passage) return null;
    const t = this.t();

    const draft = isHurried(passage, this.translation());
    const translation = draft ? '' : this.translation();
    // Where no original is stored, the translation by a person takes its place
    const stands = passage.original || (passage.translator && translation) || passage.english;
    const language = passage.original ? passage.lang : passage.translator && translation ? this.language() : 'en';
    const meaning = !passage.original && language !== 'en' ? '' : translation || (passage.original ? passage.english : '');
    const meaningLanguage = translation ? this.language() : 'en';
    const shown = meaning ? meaningLanguage : language;

    return {
      scripture: stands, language, meaning, meaningLanguage, draft,
      direction: direction(language),
      meaningDirection: direction(meaningLanguage),
      size: stands.length > 300 ? 'small' : stands.length > 130 ? 'medium' : 'large',
      place: cite(passage, t).replace(/ (?=\d)/g, '\u00a0'),  // a number stays with the word before it
      proof: passage.id === 'science' ? t.exactStudy.replace('{name}', passage.by)
        : shown !== 'en' ? (passage.translator ? t.exactBy.replace('{name}', passage.translator) : t.exactAi)
        : !passage.by ? t.exactAi
        : (passage.original || passage.id === 'jainism' ? t.exactBy : t.exact).replace('{name}', passage.by),
    };
  });

  protected sharePicture() {
    this.share.sharePicture(drawVerse({ perspective: this.perspective(), site: SITE, ...this.view()! }));
  }

  protected isSaved(): boolean {
    return this.library.isVerseSaved(this.passage()!);
  }

  protected save() {
    const worked = this.library.toggleVerse(this.passage()!, this.language());
    this.share.toast(!worked ? this.t().saveFailed : this.isSaved() ? this.t().saved : this.t().unsaved);
  }
}
