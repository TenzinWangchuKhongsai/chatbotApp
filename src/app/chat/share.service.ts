import { inject, Injectable } from '@angular/core';
import { ToastController } from '@ionic/angular/standalone';

import { environment } from '../../environments/environment';
import { I18nService } from '../i18n/i18n.service';

// The website's address. The phone app has it in environment.apiUrl.
export const SITE_URL = environment.apiUrl || window.location.origin;
export const SITE = new URL(SITE_URL).host;

/** Copies and shares answers and pictures, and tells the reader whether it worked. */
@Injectable({ providedIn: 'root' })
export class ShareService {
  private readonly toasts = inject(ToastController);
  private readonly t = inject(I18nService).t;

  async toast(message: string) {
    // Above the question box, where it covers no button
    const positionAnchor = document.querySelector<HTMLElement>('ion-footer') ?? undefined;
    const toast = await this.toasts.create({ message, duration: 2000, position: 'bottom', positionAnchor });
    await toast.present();
  }

  async copy(text: string) {
    let copied = true;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Older Android phones, and pages without https
      const area = document.createElement('textarea');
      area.value = text;
      document.body.appendChild(area);
      area.select();
      copied = document.execCommand('copy');
      area.remove();
    }
    this.toast(copied ? this.t().copied : this.t().copyFailed);
  }

  async share(text: string) {
    if (!navigator.share) return this.copy(`${text}\n\n${SITE_URL}`);
    // Closing the share menu without choosing anything counts as an error
    await navigator.share({ title: 'Padho Aur Shikho', text, url: SITE_URL }).catch(() => {});
  }

  /** Shares a picture, with a text beside it if there is one. Where browsers can't do that, it is saved instead. */
  async sharePicture(picture: Promise<Blob>, text?: string) {
    try {
      const file = new File([await picture], 'padho-aur-shikho.png', { type: 'image/png' });
      if (navigator.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file], text }).catch(() => {});
        return;
      }
      const link = document.createElement('a');
      link.href = URL.createObjectURL(file);
      link.download = file.name;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
      this.toast(this.t().pictureSaved);
    } catch {
      this.toast(this.t().pictureFailed);
    }
  }
}
