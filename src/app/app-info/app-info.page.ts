import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import {
  IonContent, IonHeader, IonToolbar, IonButtons, IonBackButton, IonTitle
} from '@ionic/angular/standalone';

import { PERSPECTIVES } from '../perspectives';

@Component({
  selector: 'app-info',
  templateUrl: './app-info.page.html',
  styleUrls: ['./app-info.page.scss'],
  standalone: true,
  imports: [CommonModule, IonContent, IonHeader, IonToolbar, IonButtons, IonBackButton, IonTitle],
})
export class AppInfoPage implements OnInit, OnDestroy {
  private observer: IntersectionObserver | null = null;

  religions = PERSPECTIVES;

  features = [
    { icon: 'chat',    text: 'Ask anything about life, religion & history' },
    { icon: 'sword',   text: 'Challenge & debate any answer' },
    { icon: 'book',    text: 'A scripture quote and its source in every answer' },
    { icon: 'globe',   text: '25 Indian languages supported' },
    { icon: 'save',    text: 'Bookmark your favourite wisdom' },
    { icon: 'share',   text: 'Share answers with anyone' },
  ];

  constructor(private router: Router) {}

  goToFounder() { this.router.navigate(['/about']); }

  ngOnInit() {
    setTimeout(() => this.initScrollReveal(), 350);
  }

  private initScrollReveal() {
    this.observer = new IntersectionObserver(
      (entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            this.observer?.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: '0px 0px -40px 0px' }
    );
    document.querySelectorAll('.reveal').forEach(el => this.observer!.observe(el));
  }

  ngOnDestroy() {
    this.observer?.disconnect();
  }
}
