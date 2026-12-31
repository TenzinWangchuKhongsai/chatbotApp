# What the review of January 2027 asked for, and what was built

**Goal:** Answer an outside review of the app. Each claim was checked against the code first.

| The review | What the code said | What was built |
|---|---|---|
| Jainism and science have no texts | True | 67 Jain verses from three public-domain translations, 76 sentences from open research. Every line was compared with its source |
| AI translates scripture on the fly | True | Translations by people for the Quran (10 languages), Bible (12) and Gita (2). Elsewhere English first, the AI's version only after a tap |
| Original script and transliteration | The original was there | "How to say it" for Arabic, Hebrew, Sanskrit and Gurmukhi. Pali is stored in Latin letters anyway. The Avestan text is not stored: no source with a clear licence |
| Nine Gemini calls for one question | Wrong: two | Left as it is |
| Semantic cache | There was none | A cache for exactly the same question. Not by similarity: opposite questions look alike to embeddings, and it would need another paid service |
| Limits by address | 20 a minute existed | 12 a minute and 200 a day for one address, 2000 a day for all |
| Common ground and friction | "Shared" and "differ" existed | A third part: why they differ |
| Context and commentary | True | "Read around it": three verses on each side and a commentary, `GET /api/passage` |
| Life topics | True | Six topics with two answers each, stored in 13 languages, `/topic/grief` |
| Head-to-head | True | "Compare two" |
| Report a mistake | True | A form under each answer, `POST /api/report` |
| Status pictures | True | 1080 x 1920, two to four traditions, with a link that opens the question |
| Journal | Saved answers existed | Own thoughts and single verses as well |
| Offline and installable | True | `src/sw.js`, written by hand, and a manifest |
| Baiting and crisis | Only suicide | Violence at home as well, and hostile questions: calm answer, nothing to share, nothing kept |

## Decisions

- Texts whose licence is unclear were left out, also where the review named them (APA, WHO, Stanford Encyclopedia).
- Links to a question put it after `#`, so no server sees it, and never send it by themselves.
- The answers of the topics were written by hand in English, checked against the verse or the whole abstract, and
  translated by a larger model. `tools/topics/` holds the texts, `tools/translate.py` puts the verses in.
- One research sentence was replaced because it hid that the study was about brain injuries.

## Still open

- People who speak the languages, and scholars of each tradition, should read the topics and the page texts.
- No translation by a person that may be used: Dhammapada, Hebrew Bible, Guru Granth Sahib, Gathas and Jain texts in
  Indian languages, the Quran in Marathi and Odia, the Gita outside Gujarati and Tamil.
