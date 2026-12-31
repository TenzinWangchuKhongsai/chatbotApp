import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { IonBackButton, IonButtons, IonContent, IonHeader, IonTitle, IonToolbar } from '@ionic/angular/standalone';

import { AnswerComponent } from '../chat/answer.component';
import { Suggestion } from '../chat/suggestion';
import { I18nService } from '../i18n/i18n.service';
import { VoiceService } from '../voice.service';
import { loadTopics, Topic, TopicId, TOPICS } from './topics';

/** A question of life, with answers that are stored with the app. */
@Component({
  selector: 'app-topic',
  templateUrl: './topic.page.html',
  styleUrl: './topic.page.scss',
  imports: [AnswerComponent, IonBackButton, IonButtons, IonContent, IonHeader, IonTitle, IonToolbar, RouterLink],
})
export class TopicPage {
  readonly id = input.required<string>();  // From the address

  protected readonly i18n = inject(I18nService);
  protected readonly t = this.i18n.t;
  private readonly router = inject(Router);
  private readonly suggestion = inject(Suggestion);
  private readonly voice = inject(VoiceService);

  protected readonly topic = signal<Topic | null | undefined>(undefined);  // Null if it can't be loaded
  protected readonly name = computed(() => this.t().topicNames[this.id() as TopicId]);
  protected readonly others = computed(() => TOPICS.filter(id => id !== this.id()));

  constructor() {
    effect(async () => {
      const id = this.id() as TopicId, language = this.i18n.page();
      if (!TOPICS.includes(id)) return void this.router.navigateByUrl('/home', { replaceUrl: true });
      const topics = await loadTopics(language);
      if (id === this.id() && language === this.i18n.page()) this.topic.set(topics && topics[id]);
    });
  }

  ionViewWillLeave() {
    this.voice.stopReading();
  }

  protected ask(question: string) {
    this.suggestion.next.set({ question, perspective: 'all', versus: [], send: true });
    this.router.navigateByUrl('/home');
  }
}
