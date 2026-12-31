import { Component, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { I18nService } from '../i18n/i18n.service';
import { Answer } from './answer';
import { ReportKind, sendReport } from './chat-api';
import { ShareService } from './share.service';

/** Asks what is wrong with an answer, and tells the makers of the app. */
@Component({
  selector: 'app-report',
  imports: [FormsModule],
  template: `
    <form (submit)="$event.preventDefault(); send()">
      <fieldset>
        <legend>{{ t().reportTitle }}</legend>
        @for (k of kinds; track k) {
          <label><input type="radio" name="kind" [value]="k" [(ngModel)]="kind" />{{ t().reportKinds[k] }}</label>
        }
      </fieldset>
      <label for="report-comment">{{ t().reportMore }}</label>
      <textarea id="report-comment" name="comment" rows="3" maxlength="1000" dir="auto" [(ngModel)]="comment"></textarea>
      <p class="note">{{ t().reportPrivacy }}</p>
      <div class="buttons">
        <button type="submit" class="main" [disabled]="!kind || sending()">{{ t().reportSend }}</button>
        <button type="button" (click)="done.emit()">{{ t().cancel }}</button>
      </div>
    </form>`,
  styleUrl: './form.scss',
})
export class ReportComponent {
  readonly answer = input.required<Answer>();
  readonly done = output<void>();

  protected readonly t = inject(I18nService).t;
  private readonly share = inject(ShareService);

  protected readonly kinds: ReportKind[] = ['explanation', 'translation', 'context', 'offensive', 'other'];
  protected kind?: ReportKind;
  protected comment = '';
  protected readonly sending = signal(false);

  protected async send() {
    if (!this.kind) return;
    this.sending.set(true);
    const arrived = await sendReport(this.kind, this.comment, this.answer());
    this.sending.set(false);
    this.share.toast(arrived ? this.t().reportThanks : this.t().problems.offline);
    if (arrived) this.done.emit();
  }
}
