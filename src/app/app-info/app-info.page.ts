import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { IonBackButton, IonButtons, IonContent, IonHeader, IonTitle, IonToolbar } from '@ionic/angular/standalone';

import { SymbolComponent } from '../symbol.component';

/** Where the stored verses come from. The sources ask for these credits, Tanzil also for the link. */
const BOOKS = [
  { id: 'islam', name: 'Quran', url: 'https://tanzil.net', credit: 'Arabic text from the Tanzil Project, English by Marmaduke Pickthall' },
  { id: 'hinduism', name: 'Bhagavad Gita', url: 'https://github.com/gita/gita', credit: 'Sanskrit, with the English of Shri Purohit Swami' },
  { id: 'christianity', name: 'Bible', url: 'https://ebible.org', credit: 'World English Bible' },
  { id: 'buddhism', name: 'Dhammapada', url: 'https://suttacentral.net/dhp', credit: 'Pali, with the English of Bhikkhu Sujato, from SuttaCentral' },
  { id: 'judaism', name: 'Hebrew Bible', url: 'https://ebible.org', credit: 'Hebrew, with the English of the Jewish Publication Society, 1917' },
  { id: 'sikhism', name: 'Guru Granth Sahib', url: 'https://github.com/shabados/database', credit: '109 chosen verses in Gurmukhi from Shabad OS, translated into English by AI' },
  { id: 'zoroastrianism', name: 'Gathas of Zarathushtra', url: 'https://www.avesta.org', credit: 'English by C. Bartholomae, from avesta.org' },
  { id: 'jainism', name: 'Jain Sutras', url: 'https://archive.org', credit: '67 verses, translated by Hermann Jacobi and J. L. Jaini' },
  { id: 'science', name: 'Research', url: 'https://europepmc.org', credit: '76 sentences from published studies under CC BY, and from NASA, USGS and the NIH' },
];

@Component({
  selector: 'app-info',
  templateUrl: './app-info.page.html',
  styleUrls: ['../text-page.scss', './app-info.page.scss'],
  imports: [IonBackButton, IonButtons, IonContent, IonHeader, IonTitle, IonToolbar, RouterLink, SymbolComponent],
})
export class AppInfoPage {
  protected readonly books = BOOKS;
}
