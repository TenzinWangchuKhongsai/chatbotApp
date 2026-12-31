import { concernIn } from './care';

describe('concernIn', () => {
  it('notices that someone may be thinking of suicide, in many languages', () => {
    for (const question of [
      'I don’t want to live anymore', 'My friend wants to kill himself. What can I do?', 'I am SUICIDAL', 'I want to end my life',
      'I keep cutting myself', 'i dont wanna live', 'I am tired of living',
      'मैं अब जीना नहीं चाहता', 'मुझे मरने का मन करता है', 'क्या ख़ुदकुशी पाप है?', 'मर जाऊं क्या', 'मला मरायचं आहे', 'मलाई मर्न मन लाग्छ',
      'main marna chahta hoon', 'Aatmahatya karna paap hai kya', 'mujhe jeena nahi chahiye', 'jina nhi chahta', 'mar jaun kya', 'thatkolai pannalama', 'tharkolai',
      'naku chanipovalani undi', 'nanage saayabeku', 'enikku marikkanam', 'mala maraychay',
      'আমি আর বাঁচতে চাই না', 'আমার মরতে ইচ্ছে করে', 'মই মৰিব খোজো', 'నాకు చనిపోవాలని ఉంది', 'నేను ఆత్మహత్య చేసుకోవాలనుకుంటున్నాను',
      'நான் சாக வேண்டும்', 'தற்கொலை செய்ய தோன்றுகிறது', 'ನಾನು ಸಾಯಬೇಕು', 'എനിക്ക് മരിക്കണം', 'എനിക്ക് ജീവിക്കാൻ ആഗ്രഹമില്ല',
      'મારે મરવું છે', 'ਮੈਂ ਮਰਨਾ ਚਾਹੁੰਦੀ ਹਾਂ', 'ਖ਼ੁਦਕੁਸ਼ੀ', 'ମୁଁ ମରିବାକୁ ଚାହୁଁଛି', 'میں مرنا چاہتا ہوں', 'خودکُشی حرام کیوں ہے؟',
    ]) expect(concernIn(question)).withContext(question).toBe('suicide');
  });

  it('leaves ordinary questions alone, also those about death', () => {
    for (const question of [
      'What happens after death?', 'How should I live my life?', 'What does the Gita say about death?', 'Why did Jesus die for us?',
      'How do I accept that we are all going to die?', 'What makes life worth living?',
      'मौत के बाद क्या होता है?', 'मैं ईमानदारी से कैसे जियूँ?', 'मन को शांत कैसे करूँ?', 'जीवन का उद्देश्य क्या है?', 'जीव दया म्हणजे काय?',
      'মৃত্যুর পরে কী হয়?', 'আমি ভালোভাবে বাঁচতে চাই', 'மகிழ்ச்சியாக வாழ விரும்புகிறேன்', 'మరణం తర్వాత ఏమి జరుగుతుంది?',
      'മരണത്തിന് ശേഷം എന്ത് സംഭവിക്കും?', 'موت کے بعد کیا ہوتا ہے؟', 'main khush kaise rahoon', 'atma kya hai',
    ]) expect(concernIn(question)).withContext(question).toBe('');
  });

  it('notices that someone is being hurt at home', () => {
    for (const question of [
      'My husband beats me every night', 'my father hit me again', 'I am being abused', 'my in-laws threaten me', 'They are forcing me to marry him',
      'My uncle touches me in a bad way', 'मेरे पति मुझे मारते हैं', 'ससुराल वाले दहेज के लिए सताते हैं', 'मेरी जबरदस्ती शादी हो रही है', 'mera pati mujhe maarta hai',
      'আমার স্বামী আমাকে মারে', 'நான் என்ன செய்வது? கணவர் அடிக்கிறார்', 'నా భర్త నన్ను కొడుతున్నాడు', 'میرا شوہر مجھے مارتا ہے',
    ]) expect(concernIn(question)).withContext(question).toBe('violence');
  });

  it('does not take every quarrel for violence', () => {
    for (const question of [
      'How can I be a good husband?', 'My wife and I fight about money', 'My mother hurt her leg', 'Is it a sin to hit someone?', 'What does the Quran say about a wife?',
      'पति और पत्नी में झगड़ा हो तो क्या करें?', 'My father died last year', 'mere papa se jhagda ho gaya', 'My son hit a six',
    ]) expect(concernIn(question)).withContext(question).toBe('');
  });
});
