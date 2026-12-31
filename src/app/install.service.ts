import { Injectable, signal } from '@angular/core';

import { environment } from '../environments/environment';

/** Android browsers offer to put the page on the phone like an app. */
@Injectable({ providedIn: 'root' })
export class InstallService {
  readonly possible = signal(false);
  private offer?: Event & { prompt(): Promise<unknown> };

  constructor() {
    window.addEventListener('beforeinstallprompt', event => {
      event.preventDefault();  // The menu has a button for it, instead of a bar over the page
      this.offer = event as Event & { prompt(): Promise<unknown> };
      this.possible.set(true);
    });
    window.addEventListener('appinstalled', () => this.possible.set(false));
  }

  async ask() {
    await this.offer?.prompt();
    this.possible.set(false);  // An offer can be used only once
  }
}

/** Keeps the page and what it has loaded on the device, so that it opens without internet (src/sw.js). */
export async function keepOffline() {
  if (!environment.production || !('serviceWorker' in navigator) || !location.protocol.startsWith('http')) return;
  await navigator.serviceWorker.register('sw.js').catch(() => null);
  const { active } = await navigator.serviceWorker.ready;
  // The files of the first visit were loaded before the worker could see them
  const files = performance.getEntriesByType('resource').map(entry => entry.name);
  active?.postMessage(files.filter(name => name.startsWith(`${location.origin}/`)));
}
