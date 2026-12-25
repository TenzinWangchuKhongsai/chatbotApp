export interface Perspective {
  id: string;    // Sent to the backend
  name: string;  // In English. The names in other languages are in the i18n files.
}

// The ids must match PERSPECTIVES in padho-backend-python/prompts.py, which holds
// the instructions sent to Gemini (test_app.py checks this)
export const PERSPECTIVES: Perspective[] = [
  { id: 'all', name: 'All Perspectives' },
  { id: 'islam', name: 'Islam' },
  { id: 'hinduism', name: 'Hinduism' },
  { id: 'christianity', name: 'Christianity' },
  { id: 'buddhism', name: 'Buddhism' },
  { id: 'judaism', name: 'Judaism' },
  { id: 'sikhism', name: 'Sikhism' },
  { id: 'zoroastrianism', name: 'Zoroastrianism' },
  { id: 'jainism', name: 'Jainism' },
  { id: 'science', name: 'Science' },
];
