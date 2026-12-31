import { Component, inject, input } from '@angular/core';
import { IonIcon } from '@ionic/angular/standalone';

import { I18nService } from '../i18n/i18n.service';
import { Concern } from './care';

/** Numbers of people who can help. They stand before every answer to someone who may be in danger. */
@Component({
  selector: 'app-care-box',
  imports: [IonIcon],
  template: `
    @if (concern() === 'violence') {
      <h3>{{ t().careViolenceTitle }}</h3>
      <p>{{ t().careViolenceText }}</p>
      <a class="call" href="tel:112"><ion-icon name="call-outline" aria-hidden="true" />{{ t().careDanger }}</a>
      <a class="call" href="tel:181"><ion-icon name="call-outline" aria-hidden="true" />{{ t().careWomen }}</a>
      <a class="call" href="tel:1098"><ion-icon name="call-outline" aria-hidden="true" />{{ t().careChildren }}</a>
      <a href="tel:14416">{{ t().careCall }}</a>
    } @else {
      <h3>{{ t().careTitle }}</h3>
      <p>{{ t().careText }}</p>
      <a class="call" href="tel:14416"><ion-icon name="call-outline" aria-hidden="true" />{{ t().careCall }}</a>
      <a href="tel:112">{{ t().careDanger }}</a>
    }`,
  styleUrl: './care-box.component.scss',
})
export class CareBoxComponent {
  readonly concern = input.required<Concern>();
  protected readonly t = inject(I18nService).t;
}
