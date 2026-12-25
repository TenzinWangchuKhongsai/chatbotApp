# Exact scripture, faster answers and a new look: plan

**Goal:** Every quote comes from stored scripture, answers appear as they are written, and the app
works in 13 languages.

**Architecture:** FastAPI makes two Gemini requests per question (choose verses, then write) and
streams events to the Angular page. Scripture is stored as compressed text next to the backend.

**Tech stack:** Angular 20, Ionic 8, FastAPI, Gemini. No new dependencies.

**Spec:** [2026-12-24-exact-scripture-design.md](../specs/2026-12-24-exact-scripture-design.md)

## Shared shapes

- **Stored text** `padho-backend-python/scriptures/<perspective>.tsv.gz`, one verse per line:
  `reference, original, English, theme, author`. Line breaks inside a verse are written as ` / `.
- **Passage** (backend to page): `{id, ref, original, lang, english, by, url}`.
- **Stream** `POST /api/chat`, `text/event-stream`, one JSON object per `data:` line:
  `{"type":"verses","passages":[…],"danger":bool}`, `{"type":"text","text":"…"}`,
  `{"type":"done"}` or `{"type":"error","detail":"…"}`. Problems before the first event use normal
  HTTP errors with `detail`.
- **Answer text** from Gemini is divided by lines that start with `@@`:
  `@@shared`, `@@differ`, `@@<perspective> <number of the chosen passage>`, `@@1`, `@@2`, `@@answer`.
  In a section, lines that start with `>` are the translation of the passage, and in a perspective's
  section the first other line is its answer in one sentence.

## Tasks

Each task ends with its tests passing.

**Where it stands (24 December 2026):** all seven tasks are built and tested, but not online yet.
Changes to the plan: the Granth has 109 verses with an English translation by AI, "All together" uses one verse
per tradition, a broken answer starts over by itself (event "restart"), and answers use the stored translations
of the daily verses. Not tested: a real microphone and real voices (stand-ins were used), and a real deployment
on Vercel (its file collector was run and picks up all seven scripture files).

- [x] **1. Stored scripture.** `tools/build_scriptures.py` turns the downloads into the files above
  and stops if a text has gaps. `scriptures.py`: `find(perspective, reference) -> Passage | None`,
  `themes(perspective) -> list[(reference, theme)]`.
  Tests: known verses word for word; ranges (at most 4 verses); wrong or unknown references give `None`.
- [x] **2. Choose, then write.** `prompts.py` (choosing, answering, challenging, danger),
  `gemini_proxy.py` (streaming, second model when Google is busy or slow).
  Tests: order of events; an invented reference is dropped; busy or slow model; error before and
  during the stream; danger; challenge uses one request.
- [x] **3. Show it.** `src/app/chat/`: `answer.ts` (split the answer text, plain text for copying),
  `chat-api.ts` (read the stream), `verse.component`, `answer.component`.
  Tests: half-received text, a chunk that ends inside a letter, bookmarks saved by the old version.
- [x] **4. New look.** Colors for light and dark in `src/theme/variables.scss` for all pages, fonts in
  `src/assets/fonts`, layout for computers, Google Fonts removed from `index.html` and `vercel.json`.
- [x] **5. Languages and voice.** `src/app/i18n/<code>.json`, `i18n.service.ts`, `voice.service.ts`.
  Tests: every language has every text; the page switches direction for Urdu.
- [x] **6. Verse for today, pictures, helpline.** `src/app/daily/`, and in `src/app/chat/`
  `verse-picture.ts`, `share.service.ts` and `care.ts`.
  Tests: a different verse each day; the helpline shows for clear messages in every language and not
  for ordinary questions about death.
- [x] **7. Check everything** in the running app, on phone and computer, light and dark, then update
  `README.md`, the About page and the privacy page.

## Review focus

1. The connection drops halfway: keep what arrived, say what happened, offer "Try again".
2. Someone switches perspective or asks again while an answer is arriving: the old one stops.
3. Gemini breaks the layout or translates an `@@` line: the text is still readable.
4. Bookmarks and history saved by the old version still open.
5. A very long verse or a very long word does not break the page on a small phone.
