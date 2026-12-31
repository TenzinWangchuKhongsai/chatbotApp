# Padho Aur Shikho India.faith

Ask any question of life. Eight faiths and science answer it side by side: Islam, Hinduism, Christianity,
Buddhism, Judaism, Sikhism, Zoroastrianism, Jainism and Science.

An AI chooses verses and research findings that fit the question. Their words come from texts stored with the
app, so a quote is never made up. The AI (Google Gemini) then explains them.

> The quotes are exact. The explanations are written by an AI and can contain mistakes. Science is a small
> collection of 76 findings, and Jainism of 67 verses: they are real quotes, but not a whole library.

## Features

- **All together** compares the nine: what they share, where they differ, why, and a short card for each
- **Compare two** lets two traditions answer the same question side by side
- **Life topics** (grief, anger, money, doubt, marriage, forgiveness) with stored answers that cost nothing and
  work without internet
- **Exact quotes** in the original script, with the way to say it in Latin letters where we have it, a
  translation by a named person where one may be used, and a link to check each one
- **Read around it** shows three verses before and after, and what a known commentary says
- **Live answers** that appear while they are being written
- **25 languages** of India for questions and answers, 13 of them also for the page
- **Speaking and listening**, where the browser offers it
- **A verse for every day**, verses as a picture, and comparisons as a picture for WhatsApp status (9:16)
- **My journal** keeps answers, verses and own thoughts in the browser
- **Report a mistake** under every answer
- **Safety**: helplines come first for suicide (14416) and violence at home (112, 181, 1098). Questions that
  attack a faith get a calm answer without any share button
- **Works without internet** for saved answers, topics and the verse for today, and can be put on the phone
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

The key for Gemini and all instructions to it stay on the backend. Each question uses two Gemini requests,
also when all nine answer. The same first question in the same language comes from the cache the next time.

| Path | What it holds |
|---|---|
| `src/app/home/` | The chat page |
| `src/app/chat/` | Answers and verses, saved answers, sharing, the helpline check |
| `src/app/daily/` | The verse for today |
| `src/app/topics/` | The pages for life topics. Their texts are in `tools/topics/` |
| `src/sw.js`, `src/manifest.webmanifest` | Work without internet, and installing on the phone |
| `src/app/i18n/` | The words of the page in 13 languages |
| `src/app/perspectives.ts`, `languages.ts`, `symbols.ts` | The lists shown in the app |
| `src/app/app-info/`, `about/`, `privacy/` | About the app, about the founder, privacy policy |
| `src/app/login/` | Email sign-in. It works but is not linked from the app, because nothing needs an account yet |
| `src/theme/variables.scss` | All colors, for the light and the dark look |
| `padho-backend-python/prompts.py` | The instructions to Gemini |
| `padho-backend-python/gemini_proxy.py` | `POST /api/chat`: checks the question, calls Gemini, sends the answer live |
| `padho-backend-python/scriptures.py`, `scriptures/` | The stored scriptures and how verses are found in them |
| `padho-backend-python/answer_cache.py` | Keeps answers to repeated questions for 30 days |
| `padho-backend-python/rate_limiter.py` | The limits for each visitor and for each day |
| `padho-backend-python/reports.py` | `POST /api/report`: mistakes that readers report |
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
| Jainism | | 67 verses: Uttaradhyayana, Sutrakritanga and Acharanga by Hermann Jacobi (1884, 1895), Tattvartha Sutra by J. L. Jaini (1920), from scans at [archive.org](https://archive.org) |
| Science | | 76 sentences: abstracts under CC BY from [Europe PMC](https://europepmc.org), and pages of NASA, USGS and the NIH |

Other languages, all translated by people:

| Text | Languages | Source and licence |
|---|---|---|
| Quran | Hindi, Urdu, Bengali, Telugu, Tamil, Gujarati, Kannada, Malayalam, Punjabi, Assamese | [QuranEnc.com](https://quranenc.com), unchanged, with footnotes. Versions: hindi_omari 1.1.5, urdu_junagarhi 1.1.3, bengali_rwwad 1.1.4, telugu_muhammad 1.0.9, tamil_omar 1.0.4, gujarati_omari 1.1.4, kannada_hamza 1.0.3, malayalam_kunhi 1.0.3, punjabi_arif 1.0.1, assamese_rafeeq 1.0.5 |
| Bible | All 12 languages of the page | [eBible.org](https://ebible.org), CC BY-SA 4.0: Indian Revised Version by Bridge Connectivity Solutions, Malayalam by Bridge Communication Systems, Urdu by Biblica. Changed: cross references in brackets were taken out |
| Bhagavad Gita | Gujarati (597 verses), Tamil | M. K. Gandhi and Subramania Bharati, public domain, from Wikisource |

Commentaries, in English: Tazkirul Quran by Wahiduddin Khan (free of copyright), Tyndale Open Study Notes for the
Bible (CC BY-SA 4.0), Rashi for the Torah (Metsudah 2009, CC BY, from [Sefaria](https://www.sefaria.org)), and
Shankara for 51 verses of the Gita (A. Mahadeva Sastri, 1901, public domain).

For everything else, the page shows the English translation, and one by the AI only after a tap, with a warning.
The verses for the day are an exception: where no person has translated them, a larger model has, and the page says so.

Left out on purpose: the Stanford Encyclopedia, APA and WHO texts (their licences do not allow it), a Tamil
Dhammapada whose verse numbers did not match, and Hindi translations of the Gita that are still protected or
exist only as uncorrected scans.

`tools/build_scriptures.py` makes all files from the downloads it lists, and checks them.

### The words of the page

`src/app/i18n/en.json` holds every text, also the names of the Bible books and the Gurus. After adding one,
translate it into the other languages with
`python tools/translate.py`, which uses your Gemini key. The same command translates the life topics
(`tools/topics/en.json`) and puts their verses in. The translations come from an AI: let people who speak the
languages read them. They can correct the files in `src/app/i18n/` and `tools/topics/`; run the command again
after changing a topic.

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

**Set up `MONGO_URI` as well** ([MongoDB Atlas](https://www.mongodb.com/atlas) has a free plan). Without it, every
running copy on Vercel counts and remembers for itself: the daily limits are weaker, the cache helps less, and
reports of mistakes are only written to the log. With `EMAIL_USER` and `EMAIL_PASS`, reports also arrive by e-mail.

`CORS_ORIGINS` is not needed for the website, because page and backend share one address. Sign-in stays off
until `MONGO_URI`, `EMAIL_USER` and `EMAIL_PASS` are set.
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

- One internet address can ask 12 questions a minute and 200 a day. All visitors together can ask
  `DAILY_QUESTIONS` a day (2000 unless you change it), so that nobody can run up a large bill.
- The cache finds only the same question, not a similar one. "Is it right to forgive?" and "Is it wrong to
  forgive?" look alike to a computer, but need different answers.
- Google's free tier also limits requests per minute and per day, for all your visitors together. Each question
  needs two of them. When the first model is busy or silent for 3 seconds, a second one answers
  (`GEMINI_MODEL_FALLBACK`). Both are asked twice before the page asks to try again in a minute.
- Questions about suicide or violence, and questions that attack a faith, are never kept in the list of recent questions, because others may use the same phone.

## License

MIT
