# Padho Aur Shikho India.faith

Ask any question of life and read answers from 8 religions and Science: Islam, Hinduism, Christianity,
Buddhism, Judaism, Sikhism, Zoroastrianism, Jainism and Science. Each answer starts with a quote, explains
it, and ends with its source. The answers are written by Google Gemini.

> The answers come from an AI and can contain mistakes. Check important quotes in the original scripture.

## Features

- **All Perspectives** shows 9 answers to one question, or choose a single tradition
- **25 languages** of India, including right-to-left layout for Urdu, Kashmiri and Sindhi
- **Challenge** asks for counterarguments to the last answer
- **Bookmarks, copy and share** for every answer; recent questions under History
- **No login.** History, bookmarks and language are saved only in the browser

## How it works

```
Browser / phone app                  FastAPI backend                      Google Gemini
src/app/home            ─ question →  padho-backend-python/gemini_proxy ─→  writes the answer
(no API key in here)    ← answer ───  (API key and prompts stay here)   ←─
```

| Path | What it holds |
|---|---|
| `src/app/home/` | The chat. `format-answer.ts` turns an answer into safe HTML |
| `src/app/perspectives.ts`, `languages.ts` | The lists shown in the app |
| `src/app/app-info/`, `about/`, `privacy/` | About the app, about the founder, privacy policy |
| `src/app/login/` | Email sign-in. It works but is not linked from the app, because nothing needs an account yet |
| `padho-backend-python/prompts.py` | The instructions to Gemini for each perspective |
| `padho-backend-python/gemini_proxy.py` | `POST /api/chat`: checks the question, calls Gemini, retries when it is busy |
| `padho-backend-python/auth.py`, `database.py`, `mailer.py` | Sign-in: emailed codes, accounts, MongoDB |
| `vercel.json` | Runs the website and the backend as one Vercel project |

A new perspective or language goes in both `prompts.py` and the matching list in `src/app/`. A test fails if
they differ.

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
- Google's free tier also limits questions per minute and per day, for all your visitors together.

## License

MIT
