import { Injectable, signal } from '@angular/core';

import { read, write } from './storage';

const KEY = 'pasi_theme';

/** The light or dark look. It follows the device until the reader chooses one. */
@Injectable({ providedIn: 'root' })
export class ThemeService {
  readonly dark = signal(false);

  constructor() {
    const device = matchMedia('(prefers-color-scheme: dark)');
    const chosen = read(KEY);
    if (chosen === 'dark' || chosen === 'light') {
      this.show(chosen);
    } else {
      this.dark.set(device.matches);
      device.addEventListener('change', () => {
        if (!document.documentElement.dataset['theme']) this.dark.set(device.matches);
      });
    }
  }

  toggle() {
    const theme = this.dark() ? 'light' : 'dark';
    this.show(theme);
    write(KEY, theme);
  }

  private show(theme: 'light' | 'dark') {
    this.dark.set(theme === 'dark');
    document.documentElement.dataset['theme'] = theme;
    // The bar of the browser around the page
    const bg = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim();
    document.querySelectorAll('meta[name=theme-color]').forEach(meta => meta.setAttribute('content', bg));
  }
}
