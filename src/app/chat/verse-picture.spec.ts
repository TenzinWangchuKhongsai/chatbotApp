import { drawVerse, VersePicture, wrap } from './verse-picture';

describe('verse picture', () => {
  const measure = (text: string) => text.length;

  it('breaks lines evenly and keeps the line breaks of the verse', () => {
    expect(wrap(measure, 'one two three four five six', 24)).toEqual(['one two three', 'four five six']);
    expect(wrap(measure, 'a b\nc', 10)).toEqual(['a b', 'c']);
  });

  it('keeps a word that is wider than the picture', () => {
    expect(wrap(measure, 'short averyveryverylongword end', 10)).toEqual(['short', 'averyveryverylongword', 'end']);
  });

  it('draws short and very long verses', async () => {
    const verse: VersePicture = {
      perspective: 'islam', scripture: 'مَعَ ٱلْعُسْرِ يُسْرًا', language: 'ar', direction: 'rtl',
      meaning: 'With hardship goeth ease.', meaningDirection: 'ltr', place: 'Quran 94:5', proof: 'Exact text', site: 'example.org',
    };
    for (const picture of [verse, { ...verse, meaning: 'word '.repeat(700) }]) {
      const blob = await drawVerse(picture);
      expect(blob.type).toBe('image/png');
      expect(blob.size).toBeGreaterThan(5000);
    }
  });
});
