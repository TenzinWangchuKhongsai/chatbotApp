export interface Language {
  code: string;
  name: string;    // English name, sent to the backend
  native: string;  // Name in native script
  rtl?: boolean;   // Written from right to left
}

// Must match LANGUAGES in padho-backend-python/prompts.py (test_app.py checks this)
export const LANGUAGES: Language[] = [
  { code: 'en', name: 'English', native: 'English' },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी' },
  { code: 'bn', name: 'Bengali', native: 'বাংলা' },
  { code: 'te', name: 'Telugu', native: 'తెలుగు' },
  { code: 'mr', name: 'Marathi', native: 'मराठी' },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்' },
  { code: 'gu', name: 'Gujarati', native: 'ગુજરાતી' },
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം' },
  { code: 'pa', name: 'Punjabi', native: 'ਪੰਜਾਬੀ' },
  { code: 'or', name: 'Odia', native: 'ଓଡ଼ିଆ' },
  { code: 'as', name: 'Assamese', native: 'অসমীয়া' },
  { code: 'ur', name: 'Urdu', native: 'اردو', rtl: true },
  { code: 'sa', name: 'Sanskrit', native: 'संस्कृतम्' },
  { code: 'kok', name: 'Konkani', native: 'कोंकणी' },
  { code: 'mai', name: 'Maithili', native: 'मैथिली' },
  { code: 'doi', name: 'Dogri', native: 'डोगरी' },
  { code: 'ks', name: 'Kashmiri', native: 'كشميري', rtl: true },
  { code: 'sd', name: 'Sindhi', native: 'سنڌي', rtl: true },
  { code: 'ne', name: 'Nepali', native: 'नेपाली' },
  { code: 'mni', name: 'Manipuri', native: 'মৈতৈলোন্' },
  { code: 'sat', name: 'Santali', native: 'ᱥᱟᱱᱛᱟᱲᱤ' },
  { code: 'bho', name: 'Bhojpuri', native: 'भोजपुरी' },
  { code: 'raj', name: 'Rajasthani', native: 'राजस्थानी' },
  { code: 'chhattisgarhi', name: 'Chhattisgarhi', native: 'छत्तीसगढ़ी' },
];

/** Writing direction for a language code, also for the languages of the scriptures. */
export function direction(code: string): 'ltr' | 'rtl' | 'auto' {
  if (!code) return 'auto';
  return ['ar', 'he'].includes(code) || LANGUAGES.find(l => l.code === code)?.rtl ? 'rtl' : 'ltr';
}
