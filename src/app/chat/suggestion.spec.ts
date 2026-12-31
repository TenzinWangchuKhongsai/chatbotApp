import { linkTo, readLink } from './suggestion';

describe('links with a question', () => {
  const read = (link: string) => readLink(link.split('#')[1]);

  it('bring the question and the traditions along, but never send it', () => {
    expect(read(linkTo({ question: 'क्षमा & दया?', perspective: 'all', versus: ['islam', 'science'] })))
      .toEqual({ question: 'क्षमा & दया?', perspective: 'all', versus: ['islam', 'science'], send: false });
    expect(read(linkTo({ question: 'Why?', perspective: 'jainism' })))
      .toEqual({ question: 'Why?', perspective: 'jainism', versus: [], send: false });
  });

  it('are ignored when someone has changed them', () => {
    expect(readLink('')).toBeNull();
    expect(readLink('q=')).toBeNull();
    expect(readLink('q=Why&of=nonsense islam islam')).toEqual(jasmine.objectContaining({ perspective: 'all', versus: [] }));
    expect(readLink(`q=${'x'.repeat(5000)}`)?.question.length).toBe(300);
  });
});
