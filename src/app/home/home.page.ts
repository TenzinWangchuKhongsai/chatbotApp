import { Router } from '@angular/router';
import { Component, ViewChild, ElementRef, OnInit, OnDestroy, AfterViewInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { IonContent, IonHeader, IonToolbar, IonFooter } from '@ionic/angular/standalone';

interface ReligionAnswer { answer: string; source: string; }

interface CounterState { open: boolean; text: string; loading: boolean; }

interface ChatMessage {
  role: 'user' | 'ai' | 'loading' | 'founder' | 'counter-answer' | 'counter-user' | 'counter-loading';
  content?: string;
  question?: string;
  answers?: { [key: string]: ReligionAnswer };
  expanded?: { [key: string]: boolean };
  counterStates?: { [key: string]: CounterState };
  bookmarked?: { [key: string]: boolean };
  religionName?: string;
  icon?: string;
  iconClass?: string;
  source?: string;
  replyText?: string;       // ← ADD THIS LINE
  replyLoading?: boolean;   // ← ADD THIS LINE
}

interface Religion { key: string; name: string; subtitle: string; icon: string; iconClass: string; }

@Component({
  selector: 'app-home',
  templateUrl: './home.page.html',
  styleUrls: ['./home.page.scss'],
  standalone: true,
  imports: [CommonModule, FormsModule, IonContent, IonHeader, IonToolbar, IonFooter],
})
export class HomePage implements OnInit, OnDestroy, AfterViewInit {

  @ViewChild(IonContent) content!: IonContent;
  @ViewChild('inputRef') inputRef!: ElementRef<HTMLTextAreaElement>;
  @ViewChild('shaderCanvas') shaderCanvasRef!: ElementRef<HTMLCanvasElement>;

  private animationFrameId?: number;
  private glContext?: WebGL2RenderingContext | null;
  private glProgram?: WebGLProgram | null;

  userText = '';
  isLoading = false;
  showSplash = true;
  showBookmarks = false;
  dailyVerse = '';
  messages: ChatMessage[] = [];
selectedLanguage = 'English';
langDropdownOpen = false;
showHistory = false;
showMenu = false;
showAboutSubmenu = false;

toggleMenu() {
  this.showMenu = !this.showMenu;
  if (!this.showMenu) this.showAboutSubmenu = false;
}

toggleAboutSubmenu() {
  this.showAboutSubmenu = !this.showAboutSubmenu;
}

closeMenu() {
  this.showMenu = false;
  this.showAboutSubmenu = false;
}

goToFounder() {
  this.closeMenu();
  this.router.navigate(['/about']);
}

goToLogin() {
  this.closeMenu();
  this.router.navigate(['/login']);
}
chatHistory: { id: string; question: string; date: string; messages: ChatMessage[] }[] = [];

readonly INDIAN_LANGUAGES = [
  'English', 'Hindi', 'Bengali', 'Telugu', 'Marathi', 'Tamil',
  'Gujarati', 'Urdu', 'Kannada', 'Odia', 'Malayalam', 'Punjabi',
  'Assamese', 'Maithili', 'Sanskrit', 'Nepali', 'Sindhi', 'Dogri',
  'Manipuri', 'Bodo', 'Konkani', 'Kashmiri', 'Santali', 'Mizo', 'Tulu'
];
  // SECURITY: API key removed from frontend — all calls go through backend proxy
  private readonly BACKEND_API_URL = '';
  private readonly FOUNDER_NAME = 'Tenzin Wangchu Khongsai';
  private readonly FOUNDER_BIO = `Tenzin Wangchu Khongsai is a Computer Science and Engineering student at SIMATS and is also pursuing a BS in Data Science and Applications from IIT Madras. He has a strong interest in Artificial Intelligence, Edge Computing, and building real-world technology solutions. His work focuses on areas like energy optimization, smart systems, and Edge AI-based control techniques. Tenzin has been actively involved in research-oriented projects, including renewable energy load management and energy-efficient data center systems. Beyond academics, he participates in Model United Nations (MUN), showcasing his communication, analytical thinking, and leadership skills. He is driven by curiosity and aims to create impactful and practical innovations through technology.`;

  private readonly FOUNDER_TRIGGERS = [
    'who made', 'who created', 'who built', 'who is the founder', 'who developed',
    'about the app', 'about this app', 'tenzin', 'founder', 'developer', 'creator',
    'made this', 'built this', 'who are you', 'who owns', 'padho aur shikho', 'india.faith'
  ];

  private readonly DAILY_VERSES = [
    '"The soul is never born nor dies." — Bhagavad Gita 2.20',
    '"Indeed, with hardship comes ease." — Quran 94:6',
    '"Be still and know that I am God." — Psalm 46:10',
    '"Peace comes from within. Do not seek it without." — Buddha',
    '"The beginning of wisdom is the fear of the Lord." — Proverbs 9:10',
    '"Waheguru is the Doer, the Cause of causes." — Guru Granth Sahib, Ang 1',
    '"Truth is the highest virtue." — Tattvartha Sutra 1.1',
    '"Good thoughts, good words, good deeds." — Avesta, Yasna 33',
  ];

religions: Religion[] = [
  { key: 'islam',          name: 'Islam',          subtitle: 'Quran & Hadith',        icon: '☪',  iconClass: 'ri-islam'          },
  { key: 'hinduism',       name: 'Hinduism',       subtitle: 'Vedas, Gita & Puranas', icon: 'ॐ',  iconClass: 'ri-hinduism'       },
  { key: 'christianity',   name: 'Christianity',   subtitle: 'Holy Bible',            icon: '✝',  iconClass: 'ri-christianity'   },
  { key: 'buddhism',       name: 'Buddhism',       subtitle: 'Dhammapada & Suttas',   icon: '☸',  iconClass: 'ri-buddhism'       },
  { key: 'judaism',        name: 'Judaism',        subtitle: 'Torah & Talmud',        icon: '✡',  iconClass: 'ri-judaism'        },
  { key: 'sikhism',        name: 'Sikhism',        subtitle: 'Guru Granth Sahib',     icon: '☬',  iconClass: 'ri-sikhism'        },
  { key: 'zoroastrianism', name: 'Zoroastrianism', subtitle: 'Avesta & Gathas',       icon: '🔥', iconClass: 'ri-zoroastrianism' },
  { key: 'jainism',        name: 'Jainism',        subtitle: 'Agamas & Sutras',       icon: '⚙',  iconClass: 'ri-jainism'        },
  { key: 'science',        name: 'Science',        subtitle: 'Psychology & Research', icon: '🧠', iconClass: 'ri-science'        },
];
showAppInfo() {
  this.closeMenu();
  this.router.navigate(['/app-info']);
}

shareApp() {
  const text = `📖 Padho Aur Shikho India.faith\n\nGet wisdom from 8 world religions on any question of life!\n\nDownload now: https://padhoaurshikho.india.faith`;
  if (navigator.share) {
    navigator.share({ title: 'Padho Aur Shikho India.faith', text });
  } else {
    navigator.clipboard.writeText(text);
    alert('App link copied!');
  }
 }
 goToPrivacy() { this.router.navigate(['/privacy']); } 
  constructor(private router: Router) {}

ngOnInit() {
  this.dailyVerse = this.DAILY_VERSES[Math.floor(Math.random() * this.DAILY_VERSES.length)];
  setTimeout(() => {
    this.cleanupShader();
    this.showSplash = false;
  }, 3000);
  this.loadHistory();
}

ngAfterViewInit() {
  if (this.shaderCanvasRef?.nativeElement) {
    this.initShader(this.shaderCanvasRef.nativeElement);
  }
}

ngOnDestroy() {
  this.cleanupShader();
}

private initShader(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext('webgl2');
  if (!gl) {
    console.warn('WebGL2 not supported');
    return;
  }
  this.glContext = gl;

  const vsSource = `#version 300 es
    in vec4 position;
    void main() {
      gl_Position = position;
    }`;

  const fsSource = `#version 300 es
    precision highp float;
    out vec4 O;
    uniform vec2 resolution;
    uniform float time;
    #define FC gl_FragCoord.xy
    #define T time
    #define R resolution
    #define MN min(R.x,R.y)
    float rnd(vec2 p) {
      p=fract(p*vec2(12.9898,78.233));
      p+=dot(p,p+34.56);
      return fract(p.x*p.y);
    }
    float noise(in vec2 p) {
      vec2 i=floor(p), f=fract(p), u=f*f*(3.-2.*f);
      float a=rnd(i), b=rnd(i+vec2(1,0)), c=rnd(i+vec2(0,1)), d=rnd(i+1.);
      return mix(mix(a,b,u.x),mix(c,d,u.x),u.y);
    }
    float fbm(vec2 p) {
      float t=.0, a=1.; mat2 m=mat2(1.,-.5,.2,1.2);
      for (int i=0; i<5; i++) {
        t+=a*noise(p); p*=2.*m; a*=.5;
      }
      return t;
    }
    float clouds(vec2 p) {
      float d=1., t=.0;
      for (float i=.0; i<3.; i++) {
        float a=d*fbm(i*10.+p.x*.2+.2*(1.+i)*p.y+d+i*i+p);
        t=mix(t,d,a); d=a; p*=2./(i+1.);
      }
      return t;
    }
    void main(void) {
      vec2 uv=(FC-.5*R)/MN,st=uv*vec2(2,1);
      vec3 col=vec3(0);
      float bg=clouds(vec2(st.x+T*.5,-st.y));
      uv*=1.-.3*(sin(T*.2)*.5+.5);
      for (float i=1.; i<12.; i++) {
        uv+=.1*cos(i*vec2(.1+.01*i, .8)+i*i+T*.5+.1*uv.x);
        vec2 p=uv;
        float d=length(p);
        col+=.00125/d*(cos(sin(i)*vec3(1,2,3))+1.);
        float b=noise(i+p+bg*1.731);
        col+=.002*b/length(max(p,vec2(b*p.x*.02,p.y)));
        col=mix(col,vec3(bg*.25,bg*.137,bg*.05),d);
      }
      O=vec4(col,1);
    }`;

  const vs = gl.createShader(gl.VERTEX_SHADER);
  const fs = gl.createShader(gl.FRAGMENT_SHADER);
  if (!vs || !fs) return;

  gl.shaderSource(vs, vsSource);
  gl.compileShader(vs);
  if (!gl.getShaderParameter(vs, gl.COMPILE_STATUS)) {
    console.error('VS Error', gl.getShaderInfoLog(vs));
    return;
  }

  gl.shaderSource(fs, fsSource);
  gl.compileShader(fs);
  if (!gl.getShaderParameter(fs, gl.COMPILE_STATUS)) {
    console.error('FS Error', gl.getShaderInfoLog(fs));
    return;
  }

  const program = gl.createProgram();
  if (!program) return;
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    console.error('Program link error', gl.getProgramInfoLog(program));
    return;
  }
  this.glProgram = program;

  const vertices = new Float32Array([-1, 1, -1, -1, 1, 1, 1, -1]);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);

  const positionLoc = gl.getAttribLocation(program, 'position');
  gl.enableVertexAttribArray(positionLoc);
  gl.vertexAttribPointer(positionLoc, 2, gl.FLOAT, false, 0, 0);

  const resolutionLoc = gl.getUniformLocation(program, 'resolution');
  const timeLoc = gl.getUniformLocation(program, 'time');

  const render = (now: number) => {
    if (!this.glContext || !this.glProgram) return;

    const dpr = Math.max(1, 0.5 * window.devicePixelRatio);
    const width = canvas.clientWidth * dpr;
    const height = canvas.clientHeight * dpr;
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
      gl.viewport(0, 0, width, height);
    }

    gl.useProgram(program);
    gl.uniform2f(resolutionLoc, canvas.width, canvas.height);
    gl.uniform1f(timeLoc, now * 0.001);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

    this.animationFrameId = requestAnimationFrame(render);
  };

  this.animationFrameId = requestAnimationFrame(render);
}

private cleanupShader() {
  if (this.animationFrameId) {
    cancelAnimationFrame(this.animationFrameId);
    this.animationFrameId = undefined;
  }
  if (this.glContext && this.glProgram) {
    this.glContext.deleteProgram(this.glProgram);
    this.glProgram = null;
  }
  this.glContext = null;
}
  // ── Helpers ─────────────────────────────────────────────────────────────────
  isExpanded(msg: ChatMessage, key: string): boolean {
    return msg.expanded ? !!msg.expanded[key] : false;
  }

  getAnswer(msg: ChatMessage, key: string): string {
    return msg.answers && msg.answers[key] ? msg.answers[key].answer : '';
  }

  getSource(msg: ChatMessage, key: string): string {
    return msg.answers && msg.answers[key] ? msg.answers[key].source : '';
  }

  isCounterOpen(msg: ChatMessage, key: string): boolean {
    return msg.counterStates ? !!msg.counterStates[key]?.open : false;
  }

  getCounterState(msg: ChatMessage, key: string): CounterState {
    if (!msg.counterStates) msg.counterStates = {};
    if (!msg.counterStates[key]) msg.counterStates[key] = { open: false, text: '', loading: false };
    return msg.counterStates[key];
  }

  isBookmarked(msg: ChatMessage, key: string): boolean {
    return msg.bookmarked ? !!msg.bookmarked[key] : false;
  }

  toggleCard(msg: ChatMessage, key: string) {
    if (msg.expanded) msg.expanded[key] = !msg.expanded[key];
  }

  toggleCounterInput(msg: ChatMessage, key: string) {
    const state = this.getCounterState(msg, key);
    state.open = !state.open;
  }

  toggleBookmark(msg: ChatMessage, key: string) {
    if (!msg.bookmarked) msg.bookmarked = {};
    msg.bookmarked[key] = !msg.bookmarked[key];
  }

  toggleBookmarksView() { this.showBookmarks = !this.showBookmarks; }
  hasAiMessages(): boolean {
  return this.messages.some(m => m.role === 'ai');
}
  trackByKey(index: number, rel: Religion): string {
  return rel?.key ?? String(index);
  }
  shareAnswer(msg: ChatMessage, key: string, relName: string) {
    const text = `📖 ${relName} on "${msg.question}":\n\n${this.getAnswer(msg, key)}\n\nSource: ${this.getSource(msg, key)}\n\n— Padho Aur Shikho India.faith`;
    if (navigator.share) {
      navigator.share({ title: 'Padho Aur Shikho India.faith', text });
    } else {
      navigator.clipboard.writeText(text);
      alert('Copied to clipboard!');
    }
  }

  sendChip(text: string) { this.userText = text; this.handleSend(); }

  onEnter(event: Event) {
    const ke = event as KeyboardEvent;
    if (!ke.shiftKey) { event.preventDefault(); this.handleSend(); }
  }

  autoGrow(event: Event) {
    const el = event.target as HTMLTextAreaElement;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 120) + 'px';
  }

  // ── Main Send ────────────────────────────────────────────────────────────────
  async handleSend() {
    const q = this.userText.trim();
    if (!q || this.isLoading) return;

    this.userText = '';
    this.isLoading = true;
    if (this.inputRef?.nativeElement) this.inputRef.nativeElement.style.height = 'auto';

    this.messages.push({ role: 'user', content: q });

    const lower = q.toLowerCase();
    if (this.FOUNDER_TRIGGERS.some(t => lower.includes(t))) {
      this.isLoading = false;
      this.messages.push({
        role: 'founder',
        content: `${this.FOUNDER_NAME} is the founder of Padho Aur Shikho India.faith.\n\n${this.FOUNDER_BIO}`,
      });
      this.scrollToBottom();
      return;
    }

    const loadingMsg: ChatMessage = { role: 'loading' };
    this.messages.push(loadingMsg);
    this.scrollToBottom();

    try {
      const answers = await this.fetchReligiousAnswers(q);
      const idx = this.messages.indexOf(loadingMsg);
      if (idx > -1) this.messages.splice(idx, 1);

      const expanded: { [key: string]: boolean } = {};
      const counterStates: { [key: string]: CounterState } = {};
      const bookmarked: { [key: string]: boolean } = {};
      this.religions.forEach((r, i) => {
        expanded[r.key] = i === 0;
        counterStates[r.key] = { open: false, text: '', loading: false };
        bookmarked[r.key] = false;
      });
      this.messages.push({ role: 'ai', question: q, answers, expanded, counterStates, bookmarked });
this.saveToHistory(q);
 } catch (err: any) {
  console.error('Gemini Error:', err);
  const idx = this.messages.indexOf(loadingMsg);
  if (idx > -1) this.messages.splice(idx, 1);

  // Friendly error messages
  let errorMsg = 'Unable to fetch wisdom. Please try again.';
  if (err.message === 'NO_INTERNET') {
    errorMsg = '📡 No internet connection. Please check your network and try again.';
  } else if (err.message === 'TIMEOUT') {
    errorMsg = '⏱ The sacred texts are taking too long to respond. Please try again.';
  }

  const expanded: { [key: string]: boolean } = {};
  const errorAnswers: { [key: string]: ReligionAnswer } = {};
  const counterStates: { [key: string]: CounterState } = {};
  const bookmarked: { [key: string]: boolean } = {};
  this.religions.forEach((r, i) => {
    expanded[r.key] = i === 0;
    errorAnswers[r.key] = { answer: errorMsg, source: '' };
    counterStates[r.key] = { open: false, text: '', loading: false };
    bookmarked[r.key] = false;
  });
  this.messages.push({ role: 'ai', question: q, answers: errorAnswers, expanded, counterStates, bookmarked });
}

    this.isLoading = false;
    this.scrollToBottom();
  }

  // ── Counter Send ─────────────────────────────────────────────────────────────
  async sendCounter(aiMsg: ChatMessage, rel: Religion) {
    const state = this.getCounterState(aiMsg, rel.key);
    const counterQ = state.text.trim();
    if (!counterQ || state.loading) return;

    const originalAnswer = this.getAnswer(aiMsg, rel.key);
    const originalQuestion = aiMsg.question || '';

    this.messages.push({ role: 'counter-user', content: counterQ, religionName: rel.name });

    const counterLoader: ChatMessage = { role: 'counter-loading', religionName: rel.name, icon: rel.icon, iconClass: rel.iconClass };
    this.messages.push(counterLoader);
    state.text = ''; state.open = false; state.loading = true;
    this.scrollToBottom();

    try {
      const result = await this.fetchCounterAnswer(rel.name, originalQuestion, originalAnswer, counterQ);
      const idx = this.messages.indexOf(counterLoader);
      if (idx > -1) this.messages.splice(idx, 1);
      this.messages.push({ role: 'counter-answer', religionName: rel.name, icon: rel.icon, iconClass: rel.iconClass, content: result.answer, source: result.source });
    } catch (err) {
      const idx = this.messages.indexOf(counterLoader);
      if (idx > -1) this.messages.splice(idx, 1);
      this.messages.push({ role: 'counter-answer', religionName: rel.name, icon: rel.icon, iconClass: rel.iconClass, content: 'Unable to fetch response. Please try again.', source: '' });
    }

   state.loading = false;
    this.scrollToBottom();
  }  // ← end of sendCounter()

  // ── Follow Up Debate ──────────────────────────────────────────────────────
  async sendFollowUp(counterMsg: ChatMessage) {
    const followUpQ = counterMsg.replyText?.trim();
    if (!followUpQ || counterMsg.replyLoading) return;

    counterMsg.replyLoading = true;
    const prevAnswer = counterMsg.content || '';
    const relName = counterMsg.religionName || '';

    this.messages.push({
      role: 'counter-user',
      content: followUpQ,
      religionName: relName,
    });

    const loader: ChatMessage = {
      role: 'counter-loading',
      religionName: relName,
      icon: counterMsg.icon,
      iconClass: counterMsg.iconClass,
    };
    this.messages.push(loader);
    counterMsg.replyText = '';
    this.scrollToBottom();

    try {
      const result = await this.fetchCounterAnswer(relName, prevAnswer, prevAnswer, followUpQ);
      const idx = this.messages.indexOf(loader);
      if (idx > -1) this.messages.splice(idx, 1);
      this.messages.push({
        role: 'counter-answer',
        religionName: relName,
        icon: counterMsg.icon,
        iconClass: counterMsg.iconClass,
        content: result.answer,
        source: result.source,
        replyText: '',
        replyLoading: false,
      });
    } catch (err) {
      const idx = this.messages.indexOf(loader);
      if (idx > -1) this.messages.splice(idx, 1);
      this.messages.push({
        role: 'counter-answer',
        religionName: relName,
        icon: counterMsg.icon,
        iconClass: counterMsg.iconClass,
        content: 'Unable to fetch response. Please try again.',
        source: '',
        replyText: '',
        replyLoading: false,
      });
    }

    counterMsg.replyLoading = false;
    this.scrollToBottom();
  }  

  // ── Backend Proxy: Main ──────────────────────────────────────────────────────
  private async fetchReligiousAnswers(question: string): Promise<{ [key: string]: ReligionAnswer }> {
    if (!navigator.onLine) throw new Error('NO_INTERNET');

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 30000);

    let response: Response;
    try {
      response = await fetch(`${this.BACKEND_API_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        signal: controller.signal,
        body: JSON.stringify({ question, language: this.selectedLanguage })
      });
    } catch (fetchErr: any) {
      clearTimeout(timeoutId);
      if (fetchErr.name === 'AbortError') throw new Error('TIMEOUT');
      throw fetchErr;
    }

    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    const data = await response.json();
    return data.answers;
  }

  // ── Backend Proxy: Counter ───────────────────────────────────────────────────
  private async fetchCounterAnswer(religionName: string, originalQuestion: string, originalAnswer: string, counterQuestion: string): Promise<ReligionAnswer> {
    const response = await fetch(`${this.BACKEND_API_URL}/api/chat/counter`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({
        religion_name: religionName,
        original_question: originalQuestion,
        original_answer: originalAnswer,
        counter_question: counterQuestion
      })
    });

    if (!response.ok) throw new Error(`Counter API error: ${response.status}`);

    const data = await response.json();
    return {
      answer: typeof data.answer === 'string' ? data.answer : 'Unable to fetch response.',
      source: typeof data.source === 'string' ? data.source : ''
    };
  }

  // ── Navigation ───────────────────────────────────────────────
goToAbout() { this.router.navigate(['/about']); }

// ── Language ─────────────────────────────────────────────
toggleLangDropdown(event: Event) {
  event.stopPropagation();
  this.langDropdownOpen = !this.langDropdownOpen;
}

selectLanguage(lang: string) {
  this.selectedLanguage = lang;
  this.langDropdownOpen = false;
}

onLanguageChange(event: Event) {
  this.selectedLanguage = (event.target as HTMLSelectElement).value;
}

// ── Chat History ─────────────────────────────────────────────
saveToHistory(question: string) {
  const entry = {
    id: Date.now().toString(),
    question: question.substring(0, 60) + (question.length > 60 ? '...' : ''),
    date: new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }),
    messages: [...this.messages]
  };
  this.chatHistory.unshift(entry);
  if (this.chatHistory.length > 10) this.chatHistory.pop();
  localStorage.setItem('padho_history', JSON.stringify(this.chatHistory));
}

loadHistory() {
  const saved = localStorage.getItem('padho_history');
  if (saved) {
    try { this.chatHistory = JSON.parse(saved); } catch { this.chatHistory = []; }
  }
}

loadHistoryEntry(entry: any) {
  this.messages = entry.messages;
  this.showHistory = false;
  this.scrollToBottom();
}

clearHistory() {
  this.chatHistory = [];
  localStorage.removeItem('padho_history');
}

toggleHistory() { this.showHistory = !this.showHistory; }
// fetchWithRetry removed — retry logic is now handled by the backend proxy

  private scrollToBottom() {   // ← already exists
    setTimeout(() => { if (this.content) this.content.scrollToBottom(300); }, 100);
  }
}