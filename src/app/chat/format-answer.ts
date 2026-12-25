import { Pipe, PipeTransform } from '@angular/core';

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatInline(text: string): string {
  return escapeHtml(text)
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/\*\*/g, '');  // half of a pair, while the answer is still being written
}

// Lines that start something new, so they can't be the next line of a quote
const NEW_BLOCK = /^(\*\*|#|---|[-*•]\s|\d+[.)]\s)/;

/**
 * Turns an answer (simple Markdown) into HTML. All text is escaped first,
 * so an answer can never add tags of its own. Styles: .ai-text in global.scss.
 */
export function formatAnswer(markdown: string): string {
  const html: string[] = [];
  let quote: string[] = [];
  let afterBlank = false;

  const endQuote = () => {
    if (quote.length) html.push(`<div class="quote-box">${quote.join('')}</div>`);
    quote = [];
  };

  for (const line of markdown.split('\n').map(l => l.trim())) {
    if (!line) {
      afterBlank = true;
      continue;
    }
    // Gemini often marks only the first line of a quote with ">". Answers saved by
    // older versions have no mark at all and start with **Quote:** instead.
    const nextLine = quote.length > 0 && !afterBlank && !NEW_BLOCK.test(line);
    afterBlank = false;
    if (line.startsWith('>') || line.startsWith('**Quote:**') || nextLine) {
      const text = line.replace(/^>\s*/, '');
      if (text) quote.push(`<p>${formatInline(text)}</p>`);
      continue;
    }
    endQuote();

    const heading = /^#{1,6}\s+(.+)$/.exec(line);
    const bullet = /^[-*•]\s+(.+)$/.exec(line);
    if (heading) {
      html.push(`<h3>${formatInline(heading[1])}</h3>`);
    } else if (bullet) {
      html.push(`<p class="list-item">• ${formatInline(bullet[1])}</p>`);
    } else if (/^\d+[.)]\s/.test(line)) {
      html.push(`<p class="list-item">${formatInline(line)}</p>`);
    } else if (!/^[-*_]{3,}$/.test(line)) {  // skips "---" lines
      html.push(`<p>${formatInline(line)}</p>`);
    }
  }
  endQuote();
  return html.join('');
}

/** The answer without Markdown marks, for copying and sharing. */
export function toPlainText(markdown: string): string {
  return markdown
    .replace(/^[ \t]*(#{1,6}|>)[ \t]*/gm, '')
    .replace(/^[ \t]*[-*][ \t]+/gm, '• ')
    .replace(/\*+/g, '')
    .trim();
}

@Pipe({ name: 'formatAnswer' })
export class FormatAnswerPipe implements PipeTransform {
  transform(markdown: string): string {
    return formatAnswer(markdown);
  }
}
