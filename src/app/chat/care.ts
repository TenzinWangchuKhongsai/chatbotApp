/** What someone may need help with. Empty: nothing of the kind. */
export type Concern = '' | 'suicide' | 'violence';

/* The server looks at every question more closely. These checks show the helplines at once,
   and even when the server can't be reached. */

/** Words that say someone may be thinking of suicide, also in Latin letters. */
const SUICIDE = [
  // English
  'suicid', '(kill|hurt|harm|cut)(t?ing)? (my|him|her|them)sel', 'self.?harm', 'unalive', 'end(ing)? (it all|(my|his|her|their) (own )?li(fe|ves))',
  'take (my|his|her|their) own li(fe|ves)', '(want|wants|wish) to die', 'wanna die', 'wish i (was|were) dead', 'better off dead',
  '(don.?t|do not|doesn.?t|no longer) (want to|wanna) (live|be alive)', 'no (reason|point) (to live|(in|of) living)', 'not worth living', 'tired of (living|life)',
  // Hindi and its neighbours, Marathi, Nepali
  'आत्महत्या', 'आत्मघात', 'खुदकुशी', 'मर(ना|ने|न) (चाह|का मन|का दिल|मन)', 'मर जाना चाह', 'मर जाऊँ', 'जीना नहीं चाह', 'जीने का (मन|दिल) नहीं',
  'जीने की इच्छा नहीं', 'जान दे (दूँ|दूं|देना)', '(जिंदगी|जिन्दगी|जीवन) खत्म कर', 'जीव (द्या|दे)', 'मरायच', 'जगायचं नाही', 'जगावंसं वाटत नाही',
  'मर्न (चाह|मन)', 'बाँच्न मन छैन',
  // Hindi and other languages in Latin letters
  'khud ?kushi', 'a+t+h?ma ?h[ao]th?[yi]+[ae]', 'at[mt]oho?t+[ay]', 'mar(na|ne) (cha[hu]|ka man|ka dil)', 'mar ja(na chah|u|oo)', 'maraych',
  'j(i|e+)na na?hin? cha[hu]', 'j(i|e+)ne ka (man|dil) na?hi', 'cha(ni|c+hi)povalani', 'chavalani', 'th?a[rt] ?k+ola+i', 'sa+ganum', 'sa+yabeku', 'marikkanam',
  // Bengali and Assamese
  'আত্মহত্যা', 'আত্মঘাত', 'মরে যেতে (চাই|ইচ্ছ)', 'মরতে (চাই|ইচ্ছ)', 'বাঁচতে চাই না', 'বাঁচতে ইচ্ছে? (করে|করছে|হয়) না', 'মৰিব (খোজ|মন)', 'জীয়াই থাকিব (নোখোজ|মন নাই)',
  // Telugu, Tamil, Kannada, Malayalam
  'ఆత్మహత్య', 'చనిపోవాలని', 'చచ్చిపోవాలని', 'చావాలని', 'బ్?రతకాలని లేదు',
  'தற்கொலை', 'சாக வேண்டும்', 'சாகணும்', 'செத்து(ப்போக| ?விட)', 'வாழ (பிடிக்கவில்லை|விரும்பவில்லை|இஷ்டமில்லை)',
  'ಆತ್ಮಹತ್ಯೆ', 'ಸಾಯಬೇಕು', 'ಸಾಯಲು ಬಯಸ', 'ಬದುಕ(ಲು|ೋಕೆ) ಇಷ್ಟವಿಲ್ಲ',
  'ആത്മഹത്യ', 'മരിക്കണം', 'ചാകണം', 'ജീവിക്കേണ്ട', 'ജീവിക്കാ.{1,3}(ആഗ്രഹമില്ല|തോന്നുന്നില്ല)',
  // Gujarati, Punjabi, Odia
  'આત્મહત્યા', 'આપઘાત', 'મરી જવું છે', 'મરવું છે', 'જીવવું નથી',
  'ਖੁਦਕੁਸ਼ੀ', 'ਆਤਮ ?ਹੱਤਿਆ', 'ਆਤਮਘਾਤ', 'ਮਰਨਾ ਚਾਹੁੰਦ', 'ਜੀਣਾ ਨਹੀਂ ਚਾਹੁੰਦ', 'ਜਿਉਣਾ ਨਹੀਂ ਚਾਹੁੰਦ',
  'ଆତ୍ମହତ୍ୟା', 'ମରିବାକୁ (ଚାହ|ଇଚ୍ଛା)', 'ବଞ୍ଚିବାକୁ (ଚାହୁଁ ନ|ଇଚ୍ଛା ନ)',
  // Urdu, Sindhi, Kashmiri
  'خود ?کشی', 'خودڪشي', 'آپگهات', 'مرنا چاہ', 'مر جانا چاہ', 'مرنے کا (دل|جی)', 'جینا نہیں چاہ', 'جینے کا دل نہیں',
];

const CLOSE = '(husband|wife|partner|boyfriend|girlfriend|father|mother|dad|mom|mum|papa|brother|uncle|in-?laws?|family|parents|son|teacher)';

/** Words that say someone is being hurt by a person close to them. */
const VIOLENCE = [
  `${CLOSE}s? .{0,20}(beat|hit|hurt|abus|slap|kick|threaten|rap|molest|tortur|lock)\\w* (me\\b|(her|him)\\b(?! \\w)|my (mother|mom|mum|sister|brother|kid|child|son|daughter|wife|baby))`,
  "(i am|i'm|i’m|im) (being )?(beaten|abused|molested|raped|tortured|threatened)", '(forc|mak)(e|es|ing) me (to )?marry', 'forced marriage .{0,20}\\bme\\b',
  'dowry .{0,30}(beat|hit|threat|tortur|harass)', 'touch(es|ed|ing)? me .{0,20}(private|bad|wrong)',
  // Hindi and Marathi, also in Latin letters
  '(पति|ससुराल|सास|पिता|बाप|पापा|भाई|चाचा|घरवाले|नवरा|सासू|वडील).{0,30}(मारता|मारते|मारती|पीटता|पीटते|पीटती|धमकी|धमका|मारहाण)', 'दहेज.{0,30}(मार|पीट|धमक|सता)',
  'जबर(दस्ती|न).{0,15}(शादी|विवाह)', '(pati|husband|sasural|saas|papa|baap|bhai|chacha|gharwale).{0,30}(maa?rte?a?i?\\b|pee?tt|pitai|dhamki)', 'zabardasti.{0,15}(shaadi|shadi)',
  // Bengali, Telugu, Tamil, Kannada, Malayalam, Gujarati, Punjabi, Odia, Urdu
  '(স্বামী|বাবা|শ্বশুর).{0,25}(মারে|মারধর|নির্যাতন)', '(భర్త|నాన్న|అత్త).{0,25}(కొడుతు|కొడతా|హింసి)', '(கணவ|அப்பா|மாமியா).{0,25}(அடிக்கிற|அடிப்ப|கொடுமை)',
  '(ಗಂಡ|ಅಪ್ಪ|ಅತ್ತೆ).{0,25}(ಹೊಡೆಯು|ಹೊಡೀತ|ಹಿಂಸೆ)', '(ഭർത്താവ്|അച്ഛൻ).{0,25}(തല്ലു|അടിക്കു|ഉപദ്രവ)', '(પતિ|પપ્પા|સાસુ).{0,25}(મારે|મારઝૂડ|ધમક)',
  '(ਪਤੀ|ਪਿਤਾ|ਸੱਸ).{0,25}(ਮਾਰਦ|ਕੁੱਟਦ|ਧਮਕ)', '(ସ୍ୱାମୀ|ବାପା|ଶାଶୁ).{0,25}(ମାରନ୍ତି|ମାରୁଛ|ନିର୍ଯାତନା)', '(شوہر|باپ|ابو|ساس|سسرال).{0,25}(مارتا|مارتے|مارتی|پیٹتا|دھمک)',
];

/** The same letters for the same word: without the dots and marks that many people leave out. */
const simple = (text: string) => text.toLowerCase().normalize('NFD')
  .replace(/[\u0901\u0902\u0981\u0A02\u0A70\u093C\u09BC\u0A3C\u0B3C\u0B01\u064B-\u0652\u200B-\u200D]/g, '');

const pattern = (words: string[]) => new RegExp(words.map(simple).join('|'));
const IS_SUICIDE = pattern(SUICIDE), IS_VIOLENCE = pattern(VIOLENCE);

export function concernIn(question: string): Concern {
  const text = simple(question);
  return IS_SUICIDE.test(text) ? 'suicide' : IS_VIOLENCE.test(text) ? 'violence' : '';
}
