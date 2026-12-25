import { formatAnswer, toPlainText } from './format-answer';

describe('formatAnswer', () => {
  it('puts a quote of several lines in one box, in any language', () => {
    expect(formatAnswer('> **उद्धरण:** "पहली पंक्ति\n> दूसरी पंक्ति"\n\n**व्याख्या:** पाठ')).toBe(
      '<div class="quote-box"><p><strong>उद्धरण:</strong> &quot;पहली पंक्ति</p><p>दूसरी पंक्ति&quot;</p></div>' +
      '<p><strong>व्याख्या:</strong> पाठ</p>'
    );
  });

  it('boxes quotes in answers saved without the ">" mark', () => {
    expect(formatAnswer('**Quote:** Peace')).toBe(
      '<div class="quote-box"><p><strong>Quote:</strong> Peace</p></div>'
    );
  });

  it('keeps quote lines without ">" in the box, but not what follows', () => {
    expect(formatAnswer('> **Quote:** One\n*Two*\n\n> Three\n**Explanation:** Four\nFive')).toBe(
      '<div class="quote-box"><p><strong>Quote:</strong> One</p><p><em>Two</em></p><p>Three</p></div>' +
      '<p><strong>Explanation:</strong> Four</p><p>Five</p>'
    );
  });

  it('escapes HTML in every part of an answer', () => {
    const attack = '<img src=x onerror=alert(1)>';
    const html = formatAnswer(`### ${attack}\n> ${attack}\n- ${attack}\n1. ${attack}\n**${attack}**`);
    expect(html).not.toContain('<img');
    expect(html.match(/&lt;img/g)?.length).toBe(5);
  });

  it('hides the first half of a bold mark while the rest is being written', () => {
    expect(formatAnswer('Call **Tele-MA')).toBe('<p>Call Tele-MA</p>');
  });

  it('keeps headings, list numbers and emphasis', () => {
    expect(formatAnswer('### ☪ Islam\n1. First\n- Second\n---\n*Third* & ***last***')).toBe(
      '<h3>☪ Islam</h3><p class="list-item">1. First</p><p class="list-item">• Second</p>' +
      '<p><em>Third</em> &amp; <strong><em>last</em></strong></p>'
    );
  });
});

describe('toPlainText', () => {
  it('removes the Markdown marks', () => {
    expect(toPlainText('### ☪ Islam\n> **Quote:** "Peace"\n\n* One\n**Source:** *Quran* 1:1\n')).toBe(
      '☪ Islam\nQuote: "Peace"\n\n• One\nSource: Quran 1:1'
    );
  });
});
