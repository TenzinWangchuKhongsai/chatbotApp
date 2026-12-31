import { ComparisonPicture, drawComparison } from './comparison-picture';

describe('comparison picture', () => {
  const sayings = ['islam', 'hinduism', 'christianity', 'science'].map(id => ({ id, name: id, headline: 'Forgiving is better' }));
  const picture: ComparisonPicture = { question: 'How do I forgive?', sayings, more: 'More:', site: 'example.org', direction: 'ltr' };

  it('has the shape of a phone, also with long texts and from right to left', async () => {
    for (const each of [picture, { ...picture, direction: 'rtl' }, { ...picture, question: 'word '.repeat(300) }]) {
      const image = await createImageBitmap(await drawComparison(each));
      expect([image.width, image.height]).toEqual([1080, 1920]);
    }
  });
});
