export interface Perspective {
  id: string;         // Sent to the backend
  symbol: string;
  name: string;
  shortName: string;  // Label on the home page chip
  sources: string;    // Shown on the About page
  color: string;
  suggestions: string[];
}

// Ids and symbols must match PERSPECTIVES in padho-backend-python/prompts.py, which holds
// the instructions sent to Gemini (test_app.py checks this)
export const PERSPECTIVES: Perspective[] = [
  {
    id: 'all',
    symbol: '🕊️',
    name: 'All Perspectives', shortName: 'All Perspectives', color: '#C9901C',
    sources: 'Comparative Interfaith & Scientific Wisdom',
    suggestions: ['What happens after death across religions?', 'What is the purpose of life according to all faiths?', 'What are the core moral virtues shared by all religions?'],
  },
  {
    id: 'islam',
    symbol: '☪',
    name: 'Islam', shortName: 'Islam', color: '#2E6B8A',
    sources: 'Quran & Hadith',
    suggestions: ['What does the Quran say about forgiveness?', 'How should a Muslim handle grief?', 'What is the purpose of Salah?'],
  },
  {
    id: 'hinduism',
    symbol: 'ॐ',
    name: 'Hinduism', shortName: 'Hindu', color: '#B45028',
    sources: 'Vedas, Gita & Puranas',
    suggestions: ['What is the meaning of Dharma?', 'What does the Gita say about death?', 'How to attain Moksha?'],
  },
  {
    id: 'christianity',
    symbol: '✝',
    name: 'Christianity', shortName: 'Christian', color: '#2A4E8B',
    sources: 'Holy Bible',
    suggestions: ['What does the Bible say about love?', 'How should a Christian handle suffering?', 'What is the meaning of grace?'],
  },
  {
    id: 'buddhism',
    symbol: '☸',
    name: 'Buddhism', shortName: 'Buddhist', color: '#967314',
    sources: 'Dhammapada & Suttas',
    suggestions: ['What is the Noble Eightfold Path?', 'How does one overcome suffering?', 'What is Nirvana?'],
  },
  {
    id: 'judaism',
    symbol: '✡',
    name: 'Judaism', shortName: 'Jewish', color: '#3A5A2A',
    sources: 'Torah & Talmud',
    suggestions: ['What does the Torah say about justice?', 'What is the meaning of Tikkun Olam?', 'How should one observe Shabbat?'],
  },
  {
    id: 'sikhism',
    symbol: '☬',
    name: 'Sikhism', shortName: 'Sikh', color: '#A05A14',
    sources: 'Guru Granth Sahib',
    suggestions: ['What is Waheguru?', 'What does the Guru Granth Sahib say about equality?', 'What is Seva?'],
  },
  {
    id: 'zoroastrianism',
    symbol: '☀',
    name: 'Zoroastrianism', shortName: 'Zoroast.', color: '#B47814',
    sources: 'Avesta & Gathas',
    suggestions: ['What are the three principles of Zoroastrianism?', 'What is Ahura Mazda?', 'What does the Avesta say about good thoughts?'],
  },
  {
    id: 'jainism',
    symbol: '੫',
    name: 'Jainism', shortName: 'Jain', color: '#3C8264',
    sources: 'Agamas & Sutras',
    suggestions: ['What is Ahimsa in Jainism?', 'What is Anekantavada?', 'How to practice non-attachment?'],
  },
  {
    id: 'science',
    symbol: '⚕',
    name: 'Science', shortName: 'Science', color: '#4A9ECC',
    sources: 'Peer-reviewed research',
    suggestions: ['What does science say about consciousness?', 'What is the origin of the universe?', 'How does meditation affect the brain?'],
  },
];
