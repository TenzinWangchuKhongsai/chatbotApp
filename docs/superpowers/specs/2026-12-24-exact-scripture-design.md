# Exact scripture, faster answers and a new look: design

Approved by Tenzin on 23 December 2026 ("Build with downloads").

## Why

People should trust the answers enough to come back and share them. Before this change, the AI
quoted scripture from memory: in our last check, 1 of 9 quotes was badly wrong. "All Perspectives"
showed nothing for about 12 seconds, then 5½ phone screens of text that never said what the faiths
have in common. Only the answers were in Indian languages; the buttons were in English.

## What people get

1. **Exact quotes.** The AI only chooses the verse. The words come from the scripture stored with
   the app, in the original script, with a link to check them. The explanation is written from that text.
2. **Fast answers.** The verse appears first, then the text as it is written.
3. **Easy comparing.** "All perspectives" starts with what the faiths share and where they differ,
   followed by nine short rows that open on a tap.
4. **New look.** Logo, white and gold stay. Scripture is large, in its own script, inside a ruled
   gold frame like a manuscript page. Dark mode is gold on deep indigo, as in old Quran, Buddhist
   and Jain manuscripts. On a computer the perspectives stand on the left and lines stay readable.
5. **More of India.** Buttons, hints and example questions in English and 12 Indian languages,
   spoken questions, and answers read aloud where the device can do it.
6. **A reason to return.** A verse for today, and any quote as a picture to share.
7. **Care.** Someone who writes about suicide first sees Tele-MANAS (14416).

## Not included

Accounts, streaks, points, new dependencies, a scripture service on the internet, or quotes for
Jainism (no open text found) and Science. Those two are always marked as a summary, not a quote.

## Rules

- The AI never supplies the words of a quote. A verse that is not in the stored text is not shown.
- Translations made by the AI are marked as such. That is every language except English, plus
  English for the Guru Granth Sahib, which has no English translation with clear rights.
- No tradition is ranked above another. When a person may be in danger, the answer comforts, names
  the helpline, and says nothing about sin or punishment.
- Answers stay escaped before they become HTML, and the strict security policy stays. All fonts are
  served by the app itself, so no page contacts Google Fonts any more.

## Approaches considered

| Approach | Verdict |
|---|---|
| **Look up the verse in texts stored with the app, then write the answer from it** | Chosen. Exact, fast and works without another service. It costs two Gemini requests per question. |
| Ask an online scripture service for each verse | Seven services with different rules and limits; one outage breaks answers. |
| Let the AI quote, then compare with the stored text | The wrong quote is already on screen by the time it is found. |

## Texts

| Tradition | Original | English | Source |
|---|---|---|---|
| Islam | Arabic, unchanged | Pickthall, 1930 | tanzil.net |
| Hinduism | Bhagavad Gita, Sanskrit | Shri Purohit Swami, 1935 | gita/gita on GitHub, version of July 2021 (later versions were reworded by an AI) |
| Christianity | – | World English Bible | ebible.org |
| Buddhism | Dhammapada, Pali | Bhikkhu Sujato | SuttaCentral |
| Judaism | Hebrew Bible, without chant marks | Jewish Publication Society, 1917 | ebible.org |
| Sikhism | Guru Granth Sahib, Gurmukhi: a list of well-known verses by theme | – | Shabad OS database |
| Zoroastrianism | – | Gathas, C. Bartholomae | avesta.org |

The AI knows the Granth and the Gathas less well, so it chooses those verses from a themed list.

## How an answer is made

1. Gemini gets the question and returns up to two references per scripture, and whether the person
   may be in danger. Nothing is shown from this step except the verses that exist.
2. Gemini gets the real text of those verses and writes the answer. It is sent on as it arrives.
3. If Google is busy or slow, a second model takes over.
