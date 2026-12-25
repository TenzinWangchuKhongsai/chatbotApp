# Padho Aur Shikho India.faith

Ask any question of life. Eight faiths and science answer it side by side: Islam, Hinduism, Christianity,
Buddhism, Judaism, Sikhism, Zoroastrianism, Jainism and Science.

An AI chooses verses that fit the question. Their words come from the scriptures stored with the app, so a
quote is never made up. The AI (Google Gemini) then explains them.

> The verses are exact. The explanations are written by an AI and can contain mistakes. Jainism and Science
> have no stored text, so their answers are marked as a summary.

## Features

- **All together** compares the nine: what they share, where they differ, and a short card for each
- **Exact verses** in the original script with a translation, and a link to check each one
- **Live answers** that appear while they are being written
- **25 languages** of India for questions and answers, 13 of them also for the buttons and examples
- **Speaking and listening**, where the browser offers it
- **A verse for every day**, and verses to share as a picture
- **Challenge** asks for the other side of an answer
- **Tele-MANAS (14416)** is shown first when someone writes about suicide
- **No login.** Recent questions, saved answers and settings stay in the browser

## How it works

```
Browser / phone app              FastAPI backend                                Google Gemini
src/app/home       ─ question →  gemini_proxy.py  ─ question ─────────────────→  names verses
                                 scriptures.py looks up their words
                   ← verses ───
                                 gemini_proxy.py  ─ question and verses ──────→  writes the answer
                   ← text ─────  (piece by piece)                               ←
```

The key for Gemini and all instructions to it stay on the backend. Each question uses two Gemini requests.

| Path | What it holds |
|---|---|
| `src/app/home/` | The chat page |
| `src/app/chat/` | Answers and verses, saved answers, sharing, the helpline check |
| `src/app/daily/` | The verse for today |
| `src/app/i18n/` | The words of the page in 13 languages |
| `src/app/perspectives.ts`, `languages.ts`, `symbols.ts` | The lists shown in the app |
| `src/app/app-info/`, `about/`, `privacy/` | About the app, about the founder, privacy policy |
| `src/app/login/` | Email sign-in. It works but is not linked from the app, because nothing needs an account yet |
| `src/theme/variables.scss` | All colors, for the light and the dark look |
| `padho-backend-python/prompts.py` | The instructions to Gemini |
| `padho-backend-python/gemini_proxy.py` | `POST /api/chat`: checks the question, calls Gemini, sends the answer live |
| `padho-backend-python/scriptures.py`, `scriptures/` | The stored scriptures and how verses are found in them |
| `padho-backend-python/auth.py`, `database.py`, `mailer.py` | Sign-in: emailed codes, accounts, MongoDB |
| `tools/` | Scripts that made the scripture files and the translations |
| `vercel.json` | Runs the website and the backend as one Vercel project |

A new perspective or language goes in both `prompts.py` and the matching list in `src/app/`. A test fails if
they differ.

### The scriptures

| Tradition | Original | English |
|---|---|---|
| Islam | Quran, Uthmani text of [Tanzil](https://tanzil.net) | Marmaduke Pickthall |
| Hinduism | Bhagavad Gita, [gita/gita](https://github.com/gita/gita) | Shri Purohit Swami |
| Christianity | | [World English Bible](https://ebible.org/engwebp/) |
| Buddhism | Dhammapada in Pali, [SuttaCentral](https://suttacentral.net) | Bhikkhu Sujato |
| Judaism | Hebrew Bible, [eBible.org](https://ebible.org) | Jewish Publication Society, 1917 |
| Sikhism | 109 well-known verses of the Guru Granth Sahib, [Shabad OS](https://github.com/shabados/database) | By AI, marked as such |
| Zoroastrianism | | The Gathas, C. Bartholomae, [avesta.org](https://www.avesta.org) |

`tools/build_scriptures.py` makes the files from the downloads it lists. In other languages, the original stays
exact and the AI writes the translation; the app says so under each verse. The 56 verses for the day have stored
translations in 12 languages (`src/app/daily/`), made by a larger model. Answers use them too.

### The words of the page

`src/app/i18n/en.json` holds every text, also the names of the Bible books and the Gurus. After adding one,
translate it into the other languages with
`python tools/translate.py`, which uses your Gemini key. The translations come from an AI: let people who speak
the languages read them.

## Run it on your computer

You need Node.js 20.19+, 22.12+ or 24+, and Python 3.12 or newer.

**1. Backend**, in one terminal:

```powershell
cd padho-backend-python
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and set `GEMINI_API_KEY` ([create a key](https://aistudio.google.com/apikey)) and `JWT_SECRET`.
Then start it:

```powershell
uvicorn main:app --reload --port 5000
```

**2. Website**, in a second terminal in the project folder:

```powershell
npm install
npm start
```

Open http://localhost:4200. Requests to `/api` and `/auth` are passed on to the backend.

### Tests

```powershell
pip install pytest
python -m pytest padho-backend-python
npm test -- --watch=false --browsers=ChromeHeadless
```

## Put it online with Vercel

1. Import the GitHub repository at https://vercel.com/new. `vercel.json` already contains the settings.
2. Add these environment variables before the first deploy:

   | Name | Value |
   |---|---|
   | `GEMINI_API_KEY` | Your Gemini key |
   | `JWT_SECRET` | Output of `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `ENVIRONMENT` | `production` |

3. Deploy, open the site and ask a question.

`CORS_ORIGINS` is not needed for the website, because page and backend share one address. Sign-in stays off
until `MONGO_URI` ([MongoDB Atlas](https://www.mongodb.com/atlas)), `EMAIL_USER` and `EMAIL_PASS` are set.
`.env.example` explains every setting.

## Android app

1. Put the website online first, and set its address as `apiUrl` in `src/environments/environment.prod.ts`.
2. In Vercel, set `CORS_ORIGINS` to `https://localhost` (for iOS, add `,capacitor://localhost`).
3. Build the app with Android Studio installed:

   ```powershell
   npm install @capacitor/android@8.3.1
   npm run build
   npx cap add android
   npx cap open android
   ```

The app id in `capacitor.config.ts` can't be changed after the app is published.

## Good to know

- The backend allows 20 questions per minute from one IP address. It counts in memory, so on Vercel each
  running copy counts separately.
- Google's free tier also limits requests per minute and per day, for all your visitors together. Each question
  needs two of them. When the first model is busy or silent for 3 seconds, a second one answers
  (`GEMINI_MODEL_FALLBACK`). Both are asked twice before the page asks to try again in a minute.
- Questions about suicide are never kept in the list of recent questions, because others may use the same phone.

## License

MIT
