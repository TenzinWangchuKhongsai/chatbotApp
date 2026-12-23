import { Component, OnInit, OnDestroy, ViewChild, ElementRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import {
  IonContent, IonHeader, IonToolbar, IonTitle,
  IonFooter, IonButtons, ToastController
} from '@ionic/angular/standalone';

import { environment } from '../../environments/environment';
import { LANGUAGES, Language } from '../languages';
import { PERSPECTIVES, Perspective } from '../perspectives';
import { FormatAnswerPipe, toPlainText } from './format-answer';

// ── Types ──────────────────────────────────────────────────────────────────

interface Message {
  role: 'user' | 'model';
  text: string;
  challenge?: boolean;      // User message sent with the Challenge button
  question?: string;        // What a model message answers; the title in the bookmarks list
  failed?: boolean;         // Error message instead of an answer
  rtl?: boolean;            // Answer in a language written from right to left
  religionName?: string;
  religionSymbol?: string;
}

// ── Constants ──────────────────────────────────────────────────────────────

const HISTORY_KEY    = 'pasi_history';
const LANG_KEY       = 'pasi_lang';
const BOOKMARK_KEY   = 'pasi_bookmarks';
const MAX_TURN_CHARS = 30000;  // Same limit as ChatTurn in the backend's models.py

// The website's address, for shared links. The phone app has it in environment.apiUrl.
const SITE_URL       = environment.apiUrl || window.location.origin;

// ── Component ──────────────────────────────────────────────────────────────

@Component({
  selector: 'app-home',
  templateUrl: './home.page.html',
  styleUrls: ['./home.page.scss'],
  standalone: true,
  imports: [CommonModule, FormsModule, IonContent, IonHeader, IonToolbar, IonTitle, IonFooter, IonButtons, FormatAnswerPipe],
})
export class HomePage implements OnInit, OnDestroy {

  @ViewChild('chatContent') chatContent!: IonContent;
  @ViewChild('chatInput') chatInput!: ElementRef<HTMLTextAreaElement>;

  // ── State ────────────────────────────────────────────────────────────────

  messages: Message[]    = [];
  userInput              = '';
  isLoading              = false;
  isOffline              = false;
  inputFocused           = false;
  challengeEnabled       = false;
  private request?: AbortController;  // The question being answered

  // Religion
  religions              = PERSPECTIVES;
  selectedReligion       = 'all';

  // Language
  languages              = LANGUAGES;
  selectedLang: Language = LANGUAGES[0];
  showLangMenu           = false;
  langSearch             = '';

  // Menus / panels
  showMenu               = false;
  showHistory            = false;
  showBookmarks          = false;

  // History
  historyItems: string[] = [];

  // Bookmarks
  bookmarks: Message[]   = [];
  openBookmark?: Message;             // The one shown in full

  // Network listener
  private onlineHandler  = () => { this.isOffline = false; };
  private offlineHandler = () => { this.isOffline = true; };

  constructor(private router: Router, private toasts: ToastController) {}

  // ── Lifecycle ────────────────────────────────────────────────────────────

  ngOnInit() {
    this.isOffline = !navigator.onLine;
    window.addEventListener('online',  this.onlineHandler);
    window.addEventListener('offline', this.offlineHandler);
    this.loadLangPreference();
    this.loadHistoryItems();
    this.loadBookmarks();
  }

  ngOnDestroy() {
    window.removeEventListener('online',  this.onlineHandler);
    window.removeEventListener('offline', this.offlineHandler);
  }

  // ── Computed ──────────────────────────────────────────────────────────────

  get currentReligion(): Perspective | undefined {
    return this.religions.find(r => r.id === this.selectedReligion);
  }

  get filteredLanguages(): Language[] {
    if (!this.langSearch.trim()) return this.languages;
    const q = this.langSearch.toLowerCase();
    return this.languages.filter(l =>
      l.name.toLowerCase().includes(q) || l.native.toLowerCase().includes(q)
    );
  }

  // ── Religion ──────────────────────────────────────────────────────────────

  selectReligion(id: string) {
    this.selectedReligion = id;
    // Reset conversation when switching perspective, and drop an answer still on its way
    this.request?.abort();
    this.messages = [];
    this.isLoading = false;
    this.challengeEnabled = false;
  }

  // ── Language ──────────────────────────────────────────────────────────────

  toggleLangMenu() {
    const open = !this.showLangMenu;
    this.closeMenus();
    this.showLangMenu = open;
    this.langSearch   = '';
  }

  selectLang(lang: Language) {
    this.selectedLang  = lang;
    this.showLangMenu  = false;
    this.langSearch    = '';
    try { localStorage.setItem(LANG_KEY, JSON.stringify(lang)); } catch {}
  }

  private loadLangPreference() {
    try {
      const saved = JSON.parse(localStorage.getItem(LANG_KEY) || 'null');
      this.selectedLang = LANGUAGES.find(l => l.code === saved?.code) ?? LANGUAGES[0];
    } catch {}
  }

  // ── Menu ──────────────────────────────────────────────────────────────────

  toggleMenu() {
    const open = !this.showMenu;
    this.closeMenus();
    this.showMenu = open;
  }

  private closeMenus() {
    this.showMenu = this.showLangMenu = this.showHistory = this.showBookmarks = false;
  }

  // ── History ───────────────────────────────────────────────────────────────

  toggleHistory() {
    const open = !this.showHistory;
    this.closeMenus();
    this.showHistory = open;
    this.loadHistoryItems();
  }

  private loadHistoryItems() {
    try {
      const saved = localStorage.getItem(HISTORY_KEY);
      this.historyItems = saved ? JSON.parse(saved) : [];
    } catch {
      this.historyItems = [];
    }
  }

  private saveToHistory(question: string) {
    try {
      const items: string[] = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
      const filtered = items.filter(i => i !== question);
      filtered.unshift(question);
      const trimmed = filtered.slice(0, 50);
      localStorage.setItem(HISTORY_KEY, JSON.stringify(trimmed));
      this.historyItems = trimmed;
    } catch {}
  }

  loadHistory(item: string) {
    this.userInput = item;
    this.showHistory = false;
    this.autoGrow();
  }

  clearHistory() {
    try { localStorage.removeItem(HISTORY_KEY); } catch {}
    this.historyItems = [];
  }

  // ── Suggestions ───────────────────────────────────────────────────────────

  useSuggestion(s: string) {
    this.userInput = s;
    this.sendMessage();
  }

  // ── Messaging ─────────────────────────────────────────────────────────────

  sendMessage() {
    const text = this.userInput.trim();
    if (!text || this.isLoading) return;

    this.userInput = '';
    this.autoGrow();
    this.saveToHistory(text);
    this.ask(text);
  }

  challengeAnswer() {
    if (!this.isLoading) this.ask('Challenge this answer', true);
  }

  /** Asks the last question again after an error. */
  retry() {
    const [question] = this.messages.splice(-2);  // the question and its error message
    this.ask(question.text, question.challenge);
  }

  private async ask(question: string, challenge = false) {
    const religion = this.currentReligion;
    if (!religion) return;

    const history  = this.answeredMessages();
    const title    = challenge ? `Challenge: ${this.messages[this.messages.length - 1].question}` : question;
    const request  = this.request = new AbortController();

    this.messages.push({ role: 'user', text: question, challenge });
    this.isLoading        = true;
    this.challengeEnabled = false;
    this.scrollToBottom();

    const reply: Message = { role: 'model', text: '', religionName: religion.name, religionSymbol: religion.symbol };
    try {
      reply.text = await this.fetchAnswer({
        question, challenge, history,
        perspective: religion.id,
        language:    this.selectedLang.name,
      }, request.signal);
      reply.question = title;
      reply.rtl      = this.selectedLang.rtl;
    } catch (err: any) {
      reply.text   = err.message;
      reply.failed = true;
    }
    if (request.signal.aborted) return;  // the perspective was switched while waiting

    this.messages.push(reply);
    this.isLoading        = false;
    this.challengeEnabled = !challenge && !reply.failed;
    this.scrollToLastMessage();
  }

  /** The last 3 answered questions with their answers, so Gemini can follow the conversation. */
  private answeredMessages() {
    return this.messages
      .filter((m, i) => !m.failed && !this.messages[i + 1]?.failed)
      .slice(-6)
      .map(m => ({ role: m.role, text: m.text.slice(0, MAX_TURN_CHARS) }));
  }

  /** Gets an answer from our backend, which holds the Gemini key. Throws messages meant for the user. */
  private async fetchAnswer(body: object, signal: AbortSignal): Promise<string> {
    const res = await fetch(`${environment.apiUrl}/api/chat`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(body),
      signal,
    }).catch(() => null);
    if (!res) throw new Error('Could not reach the server. Please check your internet connection and try again.');

    const data = await res.json().catch(() => null);
    if (res.ok && data?.answer) return data.answer;
    throw new Error(typeof data?.detail === 'string' ? data.detail : 'Something went wrong. Please try again.');
  }

  // ── Bookmarks ─────────────────────────────────────────────────────────────

  toggleBookmarks() {
    const open = !this.showBookmarks;
    this.closeMenus();
    this.showBookmarks = open;
    this.loadBookmarks();
  }

  isBookmarked(msg: Message): boolean {
    return this.bookmarks.some(b => b.text === msg.text);
  }

  toggleBookmark(msg: Message) {
    this.loadBookmarks();  // another tab may have changed them
    const saved = this.isBookmarked(msg);
    const bookmarks = saved
      ? this.bookmarks.filter(b => b.text !== msg.text)
      : [msg, ...this.bookmarks].slice(0, 100);
    try {
      localStorage.setItem(BOOKMARK_KEY, JSON.stringify(bookmarks));
      this.bookmarks = bookmarks;
      this.toast(saved ? 'Bookmark removed' : 'Bookmark saved');
    } catch {
      this.toast('Could not save the bookmark');
    }
  }

  private loadBookmarks() {
    try {
      this.bookmarks = JSON.parse(localStorage.getItem(BOOKMARK_KEY) || '[]');
    } catch {
      this.bookmarks = [];
    }
  }

  // ── Clipboard / Share ─────────────────────────────────────────────────────

  copyAnswer(text: string) {
    this.copy(toPlainText(text), 'Answer copied');
  }

  shareAnswer(text: string) {
    const plain = toPlainText(text);
    if (navigator.share) {
      navigator.share({
        title: 'Padho Aur Shikho India.faith',
        text:  plain.length > 300 ? plain.slice(0, 300).trimEnd() + '…' : plain,
        url:   SITE_URL,
      }).catch(() => {});
    } else {
      this.copyAnswer(text);
    }
  }

  shareApp() {
    if (navigator.share) {
      navigator.share({
        title: 'Padho Aur Shikho India.faith',
        text:  'Get wisdom from 8 religions + Science with scripture citations',
        url:   SITE_URL,
      }).catch(() => {});
    } else {
      this.copy(SITE_URL, 'Link copied');
    }
  }

  private async copy(text: string, message: string) {
    let copied = true;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // fallback for older Android WebViews
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      copied = document.execCommand('copy');
      document.body.removeChild(ta);
    }
    this.toast(copied ? message : 'Could not copy');
  }

  private async toast(message: string) {
    const toast = await this.toasts.create({ message, duration: 1500, positionAnchor: 'chat-footer' });
    await toast.present();
  }

  // ── Navigation ────────────────────────────────────────────────────────────

  goToInfo()    { this.router.navigate(['/app-info']);  }
  goToPrivacy() { this.router.navigate(['/privacy']);   }

  // ── Input helpers ─────────────────────────────────────────────────────────

  onEnter(event: KeyboardEvent) {
    // While composing, Enter confirms a word typed with an Indian-language keyboard
    if (!event.shiftKey && !event.isComposing) {
      event.preventDefault();
      this.sendMessage();
    }
  }

  /** Makes the text box as tall as its text, once Angular has put the text in it. */
  autoGrow() {
    setTimeout(() => {
      const ta = this.chatInput.nativeElement;
      ta.style.height = 'auto';
      ta.style.height = Math.min(ta.scrollHeight, 100) + 'px';
    });
  }

  /** Long answers are read from the top, so show the start of the new one. */
  private scrollToLastMessage() {
    setTimeout(() => document.querySelector('.msg-row:last-child')
      ?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80);
  }

  private scrollToBottom() {
    setTimeout(() => this.chatContent?.scrollToBottom(300), 80);
  }
}
