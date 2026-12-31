import { Component, computed, inject, input, linkedSignal, output } from '@angular/core';

import { I18nService, Texts } from '../i18n/i18n.service';
import { direction } from '../languages';
import { Answer, answerParts } from './answer';
import { drawComparison } from './comparison-picture';
import { ShareService, SITE, SITE_URL } from './share.service';
import { linkTo } from './suggestion';

const MOST = 4;  // More can't be read on a phone in the seconds a status stays

/** Lets the reader choose whose answers go on a picture for WhatsApp status and stories. */
@Component({
  selector: 'app-status-picture',
  template: `
    <form (submit)="$event.preventDefault(); make()">
      <fieldset>
        <legend>{{ t().statusChoose }}</legend>
        <div class="pick">
          @for (tradition of sayings(); track tradition.id) {
            <label>
              <input type="checkbox" [checked]="chosen().includes(tradition.id)" (change)="toggle(tradition.id)"
                [disabled]="!chosen().includes(tradition.id) && chosen().length === most" />{{ tradition.name }}
            </label>
          }
        </div>
      </fieldset>
      <div class="buttons">
        <button type="submit" class="main" [disabled]="!chosen().length">{{ t().statusMake }}</button>
        <button type="button" (click)="done.emit()">{{ t().cancel }}</button>
      </div>
    </form>`,
  styleUrl: './form.scss',
})
export class StatusPictureComponent {
  readonly answer = input.required<Answer>();
  readonly topic = input('');  // Set for the answers that have a page of their own
  readonly done = output<void>();

  protected readonly t = inject(I18nService).t;
  private readonly share = inject(ShareService);
  protected readonly most = MOST;

  protected readonly sayings = computed(() => answerParts(this.answer()).traditions.filter(x => x.headline)
    .map(({ id, headline }) => ({ id, headline, name: this.t().names[id as keyof Texts['names']] })));
  protected readonly chosen = linkedSignal(() => this.sayings().slice(0, 3).map(s => s.id));

  protected toggle(id: string) {
    this.chosen.update(ids => ids.includes(id) ? ids.filter(other => other !== id) : [...ids, id]);
  }

  protected make() {
    const picture = drawComparison({
      question: this.answer().question,
      sayings: this.sayings().filter(s => this.chosen().includes(s.id)),
      more: this.t().statusMore,
      site: SITE,
      direction: direction(this.answer().language),
    });
    const link = SITE_URL + (this.topic() ? `/topic/${this.topic()}` : linkTo(this.answer()));
    this.share.sharePicture(picture, `${this.answer().question}\n${this.t().statusMore} ${link}`);
    this.done.emit();
  }
}
