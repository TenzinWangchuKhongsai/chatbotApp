import { Component, computed, input } from '@angular/core';

import { SYMBOLS } from './symbols';

/** The sign of a perspective, as large as the letters around it. */
@Component({
  selector: 'app-symbol',
  template: `
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path [attr.d]="drawing().shape" />
      <path class="lines" [attr.d]="drawing().lines" />
    </svg>`,
  styles: `
    :host { display: inline-block; flex: none; width: 1em; height: 1em; color: var(--gold-light); }
    svg { display: block; fill: currentColor; }
    .lines { fill: none; stroke: currentColor; stroke-width: 1.5; }
  `,
})
export class SymbolComponent {
  readonly of = input.required<string>();
  protected readonly drawing = computed(() => SYMBOLS[this.of()]);
}
