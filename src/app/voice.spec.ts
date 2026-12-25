import { sentences } from './voice.service';

describe('sentences', () => {
  it('splits at the full stops of Indian languages', () => {
    expect(sentences('क्षमा बेहतर है। इससे मन शांत होता है॥ क्यों?')).toEqual(['क्षमा बेहतर है।', 'इससे मन शांत होता है॥', 'क्यों?']);
    expect(sentences('معاف کرنا بہتر ہے۔ کیوں؟')).toEqual(['معاف کرنا بہتر ہے۔', 'کیوں؟']);
  });

  it('starts a new part at every line, and leaves out parts without words', () => {
    expect(sentences('What they share\nAll teach kindness... Really!\n\n—\n')).toEqual(['What they share', 'All teach kindness...', 'Really!']);
    expect(sentences('')).toEqual([]);
  });
});
