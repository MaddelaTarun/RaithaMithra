/* RaithaMithra UI prototype — mock assistant, real browser voice APIs. */
(function () {
  'use strict';

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var LOCALES = { en: 'en-IN', kn: 'kn-IN', hi: 'hi-IN', ta: 'ta-IN' };
  var LANG_NAMES = { en: 'English', kn: 'ಕನ್ನಡ', hi: 'हिन्दी', ta: 'தமிழ்' };

  var I18N = {
    en: {
      brandTag: "Farmer's voice friend", newChat: 'New conversation', demoQuestions: 'Demo questions',
      helplineShort: 'Kisan Call Centre', prototypeNote: 'UI prototype · responses are mocked',
      online: 'Online', demoMode: 'Demo mode', greeting: 'Namaskara, farmer friend',
      heroEyebrow: 'Voice-first farming assistant', heroTitle: 'Ask your farm questions. Out loud.',
      heroSub: 'Weather, government schemes and mandi prices — short, sourced answers in your language.',
      tapSpeak: 'Tap to speak', listeningStatus: 'Listening… tap to stop', micHint: 'Kannada · Hindi · Tamil · English',
      chipWeather: 'Weather & spraying', chipScheme: 'Scheme amounts', chipPrice: 'Mandi prices',
      placeholder: 'Or type your question…',
      disclaimer: 'General guidance only — no pesticide dosage advice. Helpline: Kisan Call Centre 1800-180-1551.',
      weatherCard: 'Weather', demoBadge: 'Demo', partlyCloudy: 'Partly cloudy', feelsLike: 'Feels like 31°',
      sprayingAdvice: 'Delay spraying. Rain likely Thu–Fri — best window Saturday morning.',
      askAbout: 'Ask about this', mandiCard: 'Mandi prices', sample: 'Sample',
      commodityTomato: 'Tomato', commodityRagi: 'Ragi', commodityOnion: 'Onion',
      perQuintal: 'Per quintal', today: 'Today', schemeCard: 'Scheme spotlight', centralScheme: 'Central scheme',
      perYear: ' / year', schemeDesc: 'Three installments of ₹2,000 straight to your bank account.',
      eligible: 'Small & marginal farmers', aadhaar: 'Aadhaar-linked bank account', officialPortal: 'Official portal',
      helpCard: 'Need a human?', helpTitle: 'Kisan Call Centre', helpNote: 'Free call · 6 AM – 10 PM · 22 languages',
      sourceLabel: 'Sources', grounded: 'Grounded answer', safeFallback: 'Safe fallback', details: 'Technical details',
      noSources: 'No source used — this question is outside the supported topics.',
      statusStt: 'Transcribing your voice…', statusSearch: 'Searching official sources…',
      statusFetch: 'Fetching live data…', statusWrite: 'Writing a short spoken answer…',
      sourceOfficial: 'Official', sourceGuide: 'Curated guide', sourceWeather: 'Weather API', sourceSample: 'Sample data',
      voice: 'Voice', text: 'Text', demo: 'Demo', copyAria: 'Copy answer', playAria: 'Play answer aloud',
      micAria: 'Speak your question', stopAria: 'Stop listening', inputAria: 'Your question', sendAria: 'Send question',
      langLabel: 'Language', soundOn: 'Turn spoken answers on', soundOff: 'Turn spoken answers off',
      themeDark: 'Switch to dark mode', themeLight: 'Switch to light mode',
      tStt: 'Transcription', tRetrieve: 'Source search', tFetch: 'Data fetch', tGenerate: 'Answer writing',
      tSpeech: 'Speech', tCheck: 'Intent check', tTotal: 'Total',
      toastCopied: 'Answer copied', toastCopyFail: "Couldn't copy — please select the text.",
      toastNoSpeech: 'No speech heard. Try again or type below.', toastMicBlocked: 'Microphone blocked — using a demo question.',
      toastVoiceUnavailable: 'Voice input unavailable here — using a demo question.', toastNoVoice: 'Speech playback is not available in this browser.'
    },
    hi: {
      brandTag: 'किसानों का आवाज़ साथी', newChat: 'नई बातचीत', demoQuestions: 'डेमो प्रश्न',
      helplineShort: 'किसान कॉल सेंटर', prototypeNote: 'UI प्रोटोटाइप · जवाब डेमो डेटा से',
      online: 'ऑनलाइन', demoMode: 'डेमो मोड', greeting: 'नमस्ते, किसान मित्र',
      heroEyebrow: 'आवाज़-आधारित कृषि सहायक', heroTitle: 'अपने खेत के सवाल बोलकर पूछें।',
      heroSub: 'मौसम, सरकारी योजनाएँ और मंडी भाव — आपकी भाषा में छोटे, स्रोत-सहित जवाब।',
      tapSpeak: 'बोलने के लिए दबाएँ', listeningStatus: 'सुन रहे हैं… रोकने के लिए दबाएँ', micHint: 'कन्नड़ · हिन्दी · तमिल · अंग्रेज़ी',
      chipWeather: 'मौसम और छिड़काव', chipScheme: 'योजना की राशि', chipPrice: 'मंडी भाव',
      placeholder: 'या अपना सवाल लिखें…',
      disclaimer: 'केवल सामान्य सलाह — कीटनाशक की मात्रा नहीं। हेल्पलाइन: किसान कॉल सेंटर 1800-180-1551।',
      weatherCard: 'मौसम', demoBadge: 'डेमो', partlyCloudy: 'कुछ बादल', feelsLike: 'महसूस 31°',
      sprayingAdvice: 'छिड़काव टालें। गुरु–शुक्र बारिश की संभावना — सबसे अच्छा समय शनिवार सुबह।',
      askAbout: 'इसके बारे में पूछें', mandiCard: 'मंडी भाव', sample: 'नमूना',
      commodityTomato: 'टमाटर', commodityRagi: 'रागी', commodityOnion: 'प्याज',
      perQuintal: 'प्रति क्विंटल', today: 'आज', schemeCard: 'योजना परिचय', centralScheme: 'केंद्रीय योजना',
      perYear: ' / वर्ष', schemeDesc: '₹2,000 की तीन किस्तें सीधे आपके बैंक खाते में।',
      eligible: 'छोटे और सीमांत किसान', aadhaar: 'आधार से जुड़ा बैंक खाता', officialPortal: 'आधिकारिक पोर्टल',
      helpCard: 'किसी इंसान से बात करें?', helpTitle: 'किसान कॉल सेंटर', helpNote: 'मुफ़्त कॉल · सुबह 6 – रात 10 · 22 भाषाएँ',
      sourceLabel: 'स्रोत', grounded: 'स्रोत-आधारित जवाब', safeFallback: 'सुरक्षित जवाब', details: 'तकनीकी जानकारी',
      noSources: 'कोई स्रोत नहीं — यह सवाल समर्थित विषयों से बाहर है।',
      statusStt: 'आपकी आवाज़ लिख रहे हैं…', statusSearch: 'आधिकारिक स्रोत खोज रहे हैं…',
      statusFetch: 'ताज़ा डेटा ला रहे हैं…', statusWrite: 'छोटा जवाब लिख रहे हैं…',
      sourceOfficial: 'आधिकारिक', sourceGuide: 'संकलित गाइड', sourceWeather: 'मौसम API', sourceSample: 'नमूना डेटा',
      voice: 'आवाज़', text: 'लिखा', demo: 'डेमो', copyAria: 'जवाब कॉपी करें', playAria: 'जवाब सुनें',
      micAria: 'अपना सवाल बोलें', stopAria: 'सुनना बंद करें', inputAria: 'आपका सवाल', sendAria: 'सवाल भेजें',
      langLabel: 'भाषा', soundOn: 'आवाज़ चालू करें', soundOff: 'आवाज़ बंद करें',
      themeDark: 'डार्क मोड चालू करें', themeLight: 'लाइट मोड चालू करें',
      tStt: 'ट्रांसक्रिप्शन', tRetrieve: 'स्रोत खोज', tFetch: 'डेटा लाना', tGenerate: 'जवाब लिखना',
      tSpeech: 'आवाज़', tCheck: 'इरादा जाँच', tTotal: 'कुल',
      toastCopied: 'जवाब कॉपी हो गया', toastCopyFail: 'कॉपी नहीं हुआ — टेक्स्ट चुनें।',
      toastNoSpeech: 'आवाज़ नहीं सुनाई दी। फिर कोशिश करें या नीचे लिखें।', toastMicBlocked: 'माइक्रोफ़ोन बंद है — डेमो सवाल लिया जा रहा है।',
      toastVoiceUnavailable: 'यहाँ आवाज़ इनपुट उपलब्ध नहीं — डेमो सवाल लिया जा रहा है।', toastNoVoice: 'इस ब्राउज़र में आवाज़ सुनाना उपलब्ध नहीं है।'
    },
    kn: {
      brandTag: 'ರೈತರ ಧ್ವನಿ ಮಿತ್ರ', newChat: 'ಹೊಸ ಸಂಭಾಷಣೆ', demoQuestions: 'ಡೆಮೊ ಪ್ರಶ್ನೆಗಳು',
      helplineShort: 'ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್', prototypeNote: 'UI ಮಾದರಿ · ಉತ್ತರಗಳು ಡೆಮೊ ಡೇಟಾ',
      online: 'ಆನ್‌ಲೈನ್', demoMode: 'ಡೆಮೊ ಮೋಡ್', greeting: 'ನಮಸ್ಕಾರ, ರೈತ ಮಿತ್ರ',
      heroEyebrow: 'ಧ್ವನಿ ಆಧಾರಿತ ಕೃಷಿ ಸಹಾಯಕ', heroTitle: 'ನಿಮ್ಮ ಬೆಳೆ ಪ್ರಶ್ನೆಗಳನ್ನು ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ.',
      heroSub: 'ಹವಾಮಾನ, ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು ಮತ್ತು ಮಂಡಿ ಬೆಲೆಗಳು — ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ಸಣ್ಣ, ಮೂಲಸಹಿತ ಉತ್ತರ.',
      tapSpeak: 'ಮಾತನಾಡಲು ಒತ್ತಿ', listeningStatus: 'ಕೇಳುತ್ತಿದ್ದೇವೆ… ನಿಲ್ಲಿಸಲು ಒತ್ತಿ', micHint: 'ಕನ್ನಡ · ಹಿಂದಿ · ತಮಿಳು · ಇಂಗ್ಲಿಷ್',
      chipWeather: 'ಹವಾಮಾನ ಮತ್ತು ಸಿಂಪಡಣೆ', chipScheme: 'ಯೋಜನೆ ಮೊತ್ತ', chipPrice: 'ಮಂಡಿ ಬೆಲೆ',
      placeholder: 'ಅಥವಾ ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಬರೆಯಿರಿ…',
      disclaimer: 'ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ ಮಾತ್ರ — ಕೀಟನಾಶಕ ಪ್ರಮಾಣ ಸೂಚನೆ ಇಲ್ಲ. ಸಹಾಯವಾಣಿ: ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551.',
      weatherCard: 'ಹವಾಮಾನ', demoBadge: 'ಡೆಮೊ', partlyCloudy: 'ಸ್ವಲ್ಪ ಮೇಘಾವೃತ', feelsLike: 'ಅನುಭವ 31°',
      sprayingAdvice: 'ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ. ಗುರು–ಶುಕ್ರ ಮಳೆ ಸಾಧ್ಯತೆ — ಶನಿವಾರ ಬೆಳಿಗ್ಗೆ ಉತ್ತಮ.',
      askAbout: 'ಇದರ ಬಗ್ಗೆ ಕೇಳಿ', mandiCard: 'ಮಂಡಿ ಬೆಲೆ', sample: 'ಮಾದರಿ',
      commodityTomato: 'ಟೊಮೆಟೊ', commodityRagi: 'ರಾಗಿ', commodityOnion: 'ಈರುಳ್ಳಿ',
      perQuintal: 'ಪ್ರತಿ ಕ್ವಿಂಟಲ್', today: 'ಇಂದು', schemeCard: 'ಯೋಜನೆ ಪರಿಚಯ', centralScheme: 'ಕೇಂದ್ರ ಯೋಜನೆ',
      perYear: ' / ವರ್ಷ', schemeDesc: '₹2,000ರ ಮೂರು ಕಂತುಗಳು ನೇರವಾಗಿ ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಖಾತೆಗೆ.',
      eligible: 'ಸಣ್ಣ ಮತ್ತು ಅಲ್ಪ ರೈತರು', aadhaar: 'ಆಧಾರ್ ಜೋಡಿತ ಬ್ಯಾಂಕ್ ಖಾತೆ', officialPortal: 'ಅಧಿಕೃತ ಪೋರ್ಟಲ್',
      helpCard: 'ಮನುಷ್ಯರೊಂದಿಗೆ ಮಾತನಾಡಬೇಕೇ?', helpTitle: 'ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್', helpNote: 'ಉಚಿತ ಕರೆ · ಬೆಳಿಗ್ಗೆ 6 – ರಾತ್ರಿ 10 · 22 ಭಾಷೆಗಳು',
      sourceLabel: 'ಮೂಲಗಳು', grounded: 'ಮೂಲಾಧಾರಿತ ಉತ್ತರ', safeFallback: 'ಸುರಕ್ಷಿತ ಉತ್ತರ', details: 'ತಾಂತ್ರಿಕ ವಿವರ',
      noSources: 'ಮೂಲ ಬಳಸಿಲ್ಲ — ಈ ಪ್ರಶ್ನೆ ಬೆಂಬಲಿತ ವಿಷಯಗಳ ಹೊರಗಿದೆ.',
      statusStt: 'ನಿಮ್ಮ ಧ್ವನಿ ಲಿಪ್ಯಂತರ ಮಾಡುತ್ತಿದ್ದೇವೆ…', statusSearch: 'ಅಧಿಕೃತ ಮೂಲಗಳನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇವೆ…',
      statusFetch: 'ತಾಜಾ ಡೇಟಾ ಪಡೆಯುತ್ತಿದ್ದೇವೆ…', statusWrite: 'ಸಣ್ಣ ಉತ್ತರ ಬರೆಯುತ್ತಿದ್ದೇವೆ…',
      sourceOfficial: 'ಅಧಿಕೃತ', sourceGuide: 'ಸಂಗ್ರಹಿತ ಮಾರ್ಗದರ್ಶಿ', sourceWeather: 'ಹವಾಮಾನ API', sourceSample: 'ಮಾದರಿ ಡೇಟಾ',
      voice: 'ಧ್ವನಿ', text: 'ಬರಹ', demo: 'ಡೆಮೊ', copyAria: 'ಉತ್ತರ ನಕಲಿಸಿ', playAria: 'ಉತ್ತರ ಕೇಳಿ',
      micAria: 'ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಮಾತನಾಡಿ', stopAria: 'ಕೇಳುವುದನ್ನು ನಿಲ್ಲಿಸಿ', inputAria: 'ನಿಮ್ಮ ಪ್ರಶ್ನೆ', sendAria: 'ಪ್ರಶ್ನೆ ಕಳುಹಿಸಿ',
      langLabel: 'ಭಾಷೆ', soundOn: 'ಧ್ವನಿ ಆನ್ ಮಾಡಿ', soundOff: 'ಧ್ವನಿ ಆಫ್ ಮಾಡಿ',
      themeDark: 'ಡಾರ್ಕ್ ಮೋಡ್ ಆನ್ ಮಾಡಿ', themeLight: 'ಲೈಟ್ ಮೋಡ್ ಆನ್ ಮಾಡಿ',
      tStt: 'ಲಿಪ್ಯಂತರ', tRetrieve: 'ಮೂಲ ಹುಡುಕಾಟ', tFetch: 'ಡೇಟಾ ಪಡೆಯುವಿಕೆ', tGenerate: 'ಉತ್ತರ ರಚನೆ',
      tSpeech: 'ಧ್ವನಿ', tCheck: 'ಉದ್ದೇಶ ಪರಿಶೀಲನೆ', tTotal: 'ಒಟ್ಟು',
      toastCopied: 'ಉತ್ತರ ನಕಲಾಗಿದೆ', toastCopyFail: 'ನಕಲಿಸಲಾಗಲಿಲ್ಲ — ಪಠ್ಯ ಆಯ್ಕೆಮಾಡಿ.',
      toastNoSpeech: 'ಧ್ವನಿ ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಬರೆಯಿರಿ.', toastMicBlocked: 'ಮೈಕ್ರೊಫೋನ್ ನಿರ್ಬಂಧಿತ — ಡೆಮೊ ಪ್ರಶ್ನೆ ಬಳಸಲಾಗುತ್ತಿದೆ.',
      toastVoiceUnavailable: 'ಇಲ್ಲಿ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಲಭ್ಯವಿಲ್ಲ — ಡೆಮೊ ಪ್ರಶ್ನೆ ಬಳಸಲಾಗುತ್ತಿದೆ.', toastNoVoice: 'ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಪ್ಲೇಬ್ಯಾಕ್ ಲಭ್ಯವಿಲ್ಲ.'
    },
    ta: {
      brandTag: 'விவசாயிகளின் குரல் நண்பன்', newChat: 'புதிய உரையாடல்', demoQuestions: 'டெமோ கேள்விகள்',
      helplineShort: 'கிசான் அழைப்பு மையம்', prototypeNote: 'UI மாதிரி · பதில்கள் டெமோ தரவு',
      online: 'ஆன்லைன்', demoMode: 'டெமோ பயன்முறை', greeting: 'வணக்கம், விவசாயி நண்பரே',
      heroEyebrow: 'குரல் அடிப்படையிலான விவசாய உதவியாளர்', heroTitle: 'உங்கள் விவசாயக் கேள்விகளைக் குரலில் கேளுங்கள்.',
      heroSub: 'வானிலை, அரசு திட்டங்கள், மண்டி விலைகள் — உங்கள் மொழியில் சுருக்கமான, ஆதாரத்துடன் கூடிய பதில்கள்.',
      tapSpeak: 'பேசத் தட்டுங்கள்', listeningStatus: 'கேட்கிறோம்… நிறுத்தத் தட்டுங்கள்', micHint: 'கன்னடம் · இந்தி · தமிழ் · ஆங்கிலம்',
      chipWeather: 'வானிலை & தெளிப்பு', chipScheme: 'திட்ட தொகை', chipPrice: 'மண்டி விலை',
      placeholder: 'அல்லது கேள்வியை எழுதுங்கள்…',
      disclaimer: 'பொதுவான வழிகாட்டல் மட்டும் — பூச்சிக்கொல்லி அளவு பரிந்துரை இல்லை. உதவி: கிசான் அழைப்பு மையம் 1800-180-1551.',
      weatherCard: 'வானிலை', demoBadge: 'டெமோ', partlyCloudy: 'பகுதி மேகமூட்டம்', feelsLike: 'உணர்வு 31°',
      sprayingAdvice: 'தெளிப்பைத் தள்ளிப் போடுங்கள். வியா–வெள்ளி மழை வாய்ப்பு — சிறந்த நேரம் சனிக்கிழமை காலை.',
      askAbout: 'இதைப் பற்றிக் கேளுங்கள்', mandiCard: 'மண்டி விலை', sample: 'மாதிரி',
      commodityTomato: 'தக்காளி', commodityRagi: 'கேழ்வரகு', commodityOnion: 'வெங்காயம்',
      perQuintal: 'ஒரு குவிண்டாலுக்கு', today: 'இன்று', schemeCard: 'திட்ட சிறப்பு', centralScheme: 'மத்திய திட்டம்',
      perYear: ' / ஆண்டு', schemeDesc: '₹2,000 வீதம் மூன்று தவணைகள் நேரடியாக உங்கள் வங்கிக் கணக்கில்.',
      eligible: 'சிறு மற்றும் குறு விவசாயிகள்', aadhaar: 'ஆதார் இணைந்த வங்கிக் கணக்கு', officialPortal: 'அதிகாரப்பூர்வ இணையதளம்',
      helpCard: 'மனித உதவி வேண்டுமா?', helpTitle: 'கிசான் அழைப்பு மையம்', helpNote: 'இலவச அழைப்பு · காலை 6 – இரவு 10 · 22 மொழிகள்',
      sourceLabel: 'ஆதாரங்கள்', grounded: 'ஆதாரப்பூர்வ பதில்', safeFallback: 'பாதுகாப்பான பதில்', details: 'தொழில்நுட்ப விவரங்கள்',
      noSources: 'ஆதாரம் பயன்படுத்தப்படவில்லை — இந்தக் கேள்வி ஆதரிக்கப்படும் தலைப்புகளுக்கு வெளியே உள்ளது.',
      statusStt: 'உங்கள் குரலை எழுத்தாக்குகிறோம்…', statusSearch: 'அதிகாரப்பூர்வ ஆதாரங்களைத் தேடுகிறோம்…',
      statusFetch: 'புதிய தரவைப் பெறுகிறோம்…', statusWrite: 'சுருக்கமான பதிலை எழுதுகிறோம்…',
      sourceOfficial: 'அதிகாரப்பூர்வம்', sourceGuide: 'தொகுத்த வழிகாட்டி', sourceWeather: 'வானிலை API', sourceSample: 'மாதிரி தரவு',
      voice: 'குரல்', text: 'எழுத்து', demo: 'டெமோ', copyAria: 'பதிலை நகலெடு', playAria: 'பதிலைக் கேளுங்கள்',
      micAria: 'உங்கள் கேள்வியைப் பேசுங்கள்', stopAria: 'கேட்பதை நிறுத்து', inputAria: 'உங்கள் கேள்வி', sendAria: 'கேள்வியை அனுப்பு',
      langLabel: 'மொழி', soundOn: 'குரலை இயக்கு', soundOff: 'குரலை நிறுத்து',
      themeDark: 'டார்க் பயன்முறையை இயக்கு', themeLight: 'லைட் பயன்முறையை இயக்கு',
      tStt: 'எழுத்தாக்கம்', tRetrieve: 'ஆதாரத் தேடல்', tFetch: 'தரவு பெறுதல்', tGenerate: 'பதில் எழுதுதல்',
      tSpeech: 'குரல்', tCheck: 'நோக்கு சரிபார்ப்பு', tTotal: 'மொத்தம்',
      toastCopied: 'பதில் நகலெடுக்கப்பட்டது', toastCopyFail: 'நகலெடுக்க முடியவில்லை — உரையைத் தேர்ந்தெடுங்கள்.',
      toastNoSpeech: 'குரல் கேட்கவில்லை. மீண்டும் முயற்சிக்கவும் அல்லது எழுதுங்கள்.', toastMicBlocked: 'மைக்ரோஃபோன் தடுக்கப்பட்டது — டெமோ கேள்வி பயன்படுத்தப்படுகிறது.',
      toastVoiceUnavailable: 'இங்கே குரல் உள்ளீடு இல்லை — டெமோ கேள்வி பயன்படுத்தப்படுகிறது.', toastNoVoice: 'இந்த உலாவியில் குரல் இயக்கம் இல்லை.'
    }
  };

  var QA = {
    weather: {
      en: {
        question: 'Can I spray in Kolar today?',
        answer: 'Light showers are likely in Kolar on Thursday and Friday — around 8 mm and 7 mm. Hold off on spraying until Saturday morning, when it should be dry. Source: Open-Meteo forecast and ICAR spray advisory.'
      },
      hi: {
        question: 'क्या मैं आज कोलार में छिड़काव कर सकता हूँ?',
        answer: 'कोलार में गुरुवार और शुक्रवार को हल्की बारिश की संभावना है — लगभग 8 मिमी और 7 मिमी। शनिवार सुबह सूखा रहने की उम्मीद है, तब तक छिड़काव टालें। स्रोत: Open-Meteo पूर्वानुमान और ICAR सलाह।'
      },
      kn: {
        question: 'ಇಂದು ಕೋಲಾರದಲ್ಲಿ ಸಿಂಪಡಣೆ ಮಾಡಬಹುದೇ?',
        answer: 'ಕೋಲಾರದಲ್ಲಿ ಗುರುವಾರ ಮತ್ತು ಶುಕ್ರವಾರ ಹಗುರ ಮಳೆ ಸಾಧ್ಯತೆ — ಸುಮಾರು 8 ಮಿಮೀ ಮತ್ತು 7 ಮಿಮೀ. ಶನಿವಾರ ಬೆಳಿಗ್ಗೆ ಒಣ ಹವೆ ನಿರೀಕ್ಷಿಸಬಹುದು; ಅಲ್ಲಿಯವರೆಗೆ ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ. ಮೂಲ: Open-Meteo ಮುನ್ಸೂಚನೆ ಮತ್ತು ICAR ಸಲಹೆ.'
      },
      ta: {
        question: 'இன்று கோலாரில் தெளிக்கலாமா?',
        answer: 'கோலாரில் வியாழன், வெள்ளிக்கிழமை லேசான மழை வாய்ப்பு — சுமார் 8 மிமீ, 7 மிமீ. சனிக்கிழமை காலை வரை தெளிப்பைத் தள்ளிப் போடுங்கள். ஆதாரம்: Open-Meteo முன்னறிவிப்பு மற்றும் ICAR வழிகாட்டல்.'
      }
    },
    scheme: {
      en: {
        question: 'How much do I get from PM-KISAN?',
        answer: 'Under PM-KISAN, eligible farmers receive ₹6,000 a year in three installments of ₹2,000. The money is sent straight to an Aadhaar-linked bank account. Source: pmkisan.gov.in.'
      },
      hi: {
        question: 'पीएम-किसान से कितने पैसे मिलते हैं?',
        answer: 'पीएम-किसान के तहत पात्र किसानों को सालाना ₹6,000 तीन किस्तों में मिलते हैं, हर किस्त ₹2,000। पैसा सीधे आधार से जुड़े बैंक खाते में आता है। स्रोत: pmkisan.gov.in।'
      },
      kn: {
        question: 'ಪಿಎಂ-ಕಿಸಾನ್‌ನಿಂದ ಎಷ್ಟು ಹಣ ಸಿಗುತ್ತದೆ?',
        answer: 'ಪಿಎಂ-ಕಿಸಾನ್ ಅಡಿಯಲ್ಲಿ ಅರ್ಹ ರೈತರಿಗೆ ವರ್ಷಕ್ಕೆ ₹6,000 ಮೂರು ಕಂತುಗಳಲ್ಲಿ ಸಿಗುತ್ತದೆ, ಪ್ರತಿ ಕಂತು ₹2,000. ಹಣ ನೇರವಾಗಿ ಆಧಾರ್ ಜೋಡಿತ ಬ್ಯಾಂಕ್ ಖಾತೆಗೆ ಬರುತ್ತದೆ. ಮೂಲ: pmkisan.gov.in.'
      },
      ta: {
        question: 'பிஎம்-கிசானில் எவ்வளவு பணம் கிடைக்கும்?',
        answer: 'பிஎம்-கிசான் திட்டத்தில் தகுதியான விவசாயிகளுக்கு ஆண்டுக்கு ₹6,000 மூன்று தவணைகளில் கிடைக்கும், தவணைக்கு ₹2,000. பணம் நேரடியாக ஆதார் இணைந்த வங்கிக் கணக்கில் வரும். ஆதாரம்: pmkisan.gov.in.'
      }
    },
    price: {
      en: {
        question: "Today's tomato price in Kolar mandi?",
        answer: 'Tomato at Kolar mandi today is ₹1,450 minimum, ₹1,780 modal and ₹2,100 maximum per quintal. This is sample demo data, not a live mandi feed. Source: Agmarknet.'
      },
      hi: {
        question: 'आज कोलार मंडी में टमाटर का भाव क्या है?',
        answer: 'आज कोलार मंडी में टमाटर न्यूनतम ₹1,450, सामान्य ₹1,780 और अधिकतम ₹2,100 प्रति क्विंटल है। यह नमूना डेमो डेटा है, लाइव मंडी फ़ीड नहीं। स्रोत: Agmarknet।'
      },
      kn: {
        question: 'ಇಂದು ಕೋಲಾರ ಮಂಡಿಯಲ್ಲಿ ಟೊಮೆಟೊ ಬೆಲೆ ಎಷ್ಟು?',
        answer: 'ಇಂದು ಕೋಲಾರ ಮಂಡಿಯಲ್ಲಿ ಟೊಮೆಟೊ ಕನಿಷ್ಠ ₹1,450, ಸಾಮಾನ್ಯ ₹1,780 ಮತ್ತು ಗರಿಷ್ಠ ₹2,100 ಪ್ರತಿ ಕ್ವಿಂಟಲ್. ಇದು ಮಾದರಿ ಡೆಮೊ ಡೇಟಾ, ನೇರ ಮಂಡಿ ಮಾಹಿತಿ ಅಲ್ಲ. ಮೂಲ: Agmarknet.'
      },
      ta: {
        question: 'இன்று கோலார் மண்டியில் தக்காளி விலை என்ன?',
        answer: 'இன்று கோலார் மண்டியில் தக்காளி குறைந்தபட்சம் ₹1,450, சராசரி ₹1,780, அதிகபட்சம் ₹2,100 ஒரு குவிண்டால். இது மாதிரி டெமோ தரவு, நேரடி மண்டி தகவல் அல்ல. ஆதாரம்: Agmarknet.'
      }
    },
    fallback: {
      en: {
        question: 'Who won the cricket match?',
        answer: 'Sorry, I can only help with weather, government schemes and mandi prices. Please ask me about one of those — for example, “Can I spray today?”'
      },
      hi: {
        question: 'क्रिकेट मैच कौन जीता?',
        answer: 'क्षमा करें, मैं केवल मौसम, सरकारी योजनाओं और मंडी भाव में मदद कर सकता हूँ। कृपया इनमें से कुछ पूछें — जैसे, “क्या मैं आज छिड़काव कर सकता हूँ?”'
      },
      kn: {
        question: 'ಕ್ರಿಕೆಟ್ ಪಂದ್ಯ ಯಾರು ಗೆದ್ದರು?',
        answer: 'ಕ್ಷಮಿಸಿ, ನಾನು ಹವಾಮಾನ, ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು ಮತ್ತು ಮಂಡಿ ಬೆಲೆಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ದಯವಿಟ್ಟು ಅವುಗಳಲ್ಲಿ ಒಂದನ್ನು ಕೇಳಿ — ಉದಾಹರಣೆಗೆ, “ಇಂದು ಸಿಂಪಡಣೆ ಮಾಡಬಹುದೇ?”'
      },
      ta: {
        question: 'கிரிக்கெட் போட்டியில் யார் வென்றார்கள்?',
        answer: 'மன்னிக்கவும், நான் வானிலை, அரசு திட்டங்கள் மற்றும் மண்டி விலைகள் பற்றி மட்டுமே உதவ முடியும். அவற்றில் ஒன்றைக் கேளுங்கள் — உதாரணமாக, “இன்று தெளிக்கலாமா?”'
      }
    }
  };

  var SOURCES = {
    weather: [
      { initial: 'O', title: 'Open-Meteo — Kolar forecast', domain: 'open-meteo.com', url: 'https://open-meteo.com/', tagKey: 'sourceWeather' },
      { initial: 'I', title: 'ICAR — Weather & spray advisory', domain: 'icar.org.in', url: 'https://icar.org.in/', tagKey: 'sourceGuide' }
    ],
    scheme: [
      { initial: 'P', title: 'PM-KISAN — Official portal', domain: 'pmkisan.gov.in', url: 'https://pmkisan.gov.in/', tagKey: 'sourceOfficial' }
    ],
    price: [
      { initial: 'A', title: 'Agmarknet — Kolar APMC prices', domain: 'agmarknet.gov.in', url: 'https://agmarknet.gov.in/', tagKey: 'sourceSample' }
    ],
    fallback: []
  };

  var META = {
    weather: { confidence: 0.93, tools: ['weather_api', 'rag_search'], timings: [['tStt', 340], ['tRetrieve', 120], ['tFetch', 260], ['tGenerate', 430], ['tSpeech', 240]] },
    scheme: { confidence: 0.96, tools: ['rag_search', 'source_verify'], timings: [['tStt', 310], ['tRetrieve', 190], ['tGenerate', 390], ['tSpeech', 220]] },
    price: { confidence: 0.88, tools: ['mandi_sample'], timings: [['tStt', 330], ['tFetch', 140], ['tGenerate', 360], ['tSpeech', 230]] },
    fallback: { confidence: 0, tools: ['intent_router'], timings: [['tStt', 300], ['tCheck', 40], ['tGenerate', 160], ['tSpeech', 210]] }
  };

  var DEMOS = {};
  ['weather', 'scheme', 'price', 'fallback'].forEach(function (intent) {
    DEMOS[intent] = {};
    Object.keys(QA[intent]).forEach(function (lang) {
      DEMOS[intent][lang] = {
        question: QA[intent][lang].question,
        answer: QA[intent][lang].answer,
        sources: SOURCES[intent],
        confidence: META[intent].confidence,
        tools: META[intent].tools,
        timings: META[intent].timings
      };
    });
  });

  var ICONS = { weather: 'i-cloud-sun', scheme: 'i-rupee', price: 'i-trend', fallback: 'i-info' };
  var state = {
    lang: 'en',
    sound: true,
    theme: document.documentElement.getAttribute('data-theme') || 'light',
    seq: 0,
    sendSeq: 0,
    pending: [],
    speakingBtn: null,
    backendOnline: false,
    geminiReady: false,
    activeAudio: null,
    activeAudioUrl: null,
    isProcessing: false
  };

  var els = {
    stage: $('#stage'), hero: $('#hero'), thread: $('#thread'), input: $('#composer-input'),
    composer: $('#composer'), demoList: $('#demoList'), langSelect: $('#langSelect'),
    heroLang: $('#heroLang'), micStatus: $('#micStatus'), micTimer: $('#micTimer'),
    bigMic: $('#bigMic'), composerMic: $('#composerMic'), soundBtn: $('#soundBtn'),
    themeBtn: $('#themeBtn'), newChatMobile: $('#newChatMobile'), toast: $('#toast'),
    stopBtn: $('#stopBtn'), sendBtn: $('.send-btn')
  };

  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  var listening = false;
  var recognition = null;
  var simTimer = null;
  var micTicker = null;
  var micStarted = 0;
  var sampleIdx = 0;
  var toastTimer = null;
  var micAbort = false;
  var speakSeq = 0;
  var mediaRecorder = null;
  var mediaStream = null;
  var recordedChunks = [];

  function t(key) { return I18N[state.lang][key] || I18N.en[key] || key; }

  function esc(str) {
    return String(str).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function safeGet(key, fallback) {
    try { return localStorage.getItem(key) || fallback; } catch (e) { return fallback; }
  }
  function safeSet(key, value) {
    try { localStorage.setItem(key, value); } catch (e) {}
  }

  function toast(message) {
    els.toast.textContent = message;
    els.toast.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { els.toast.classList.remove('is-visible'); }, 3000);
  }

  function icon(name) { return '<svg class="icon" aria-hidden="true"><use href="#' + name + '"/></svg>'; }

  /* ---------- Theme ---------- */
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute('data-theme', theme);
    safeSet('rm-theme', theme);
    els.themeBtn.setAttribute('aria-label', t(theme === 'dark' ? 'themeLight' : 'themeDark'));
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'dark' ? '#0b0a0a' : '#f4f1ec');
  }

  /* ---------- Language ---------- */
  function applyI18n() {
    document.documentElement.lang = state.lang;
    var dict = I18N[state.lang];

    $$('[data-i18n]').forEach(function (el) {
      var key = el.getAttribute('data-i18n');
      if (dict[key] != null) el.textContent = dict[key];
    });
    $$('[data-i18n-placeholder]').forEach(function (el) {
      var key = el.getAttribute('data-i18n-placeholder');
      if (dict[key] != null) el.setAttribute('placeholder', dict[key]);
    });

    els.heroLang.textContent = LANG_NAMES[state.lang];
    els.langSelect.setAttribute('aria-label', t('langLabel'));
    els.input.setAttribute('aria-label', t('inputAria'));
    $('.send-btn').setAttribute('aria-label', t('sendAria'));
    if (!listening) els.micStatus.textContent = t('tapSpeak');
    els.bigMic.setAttribute('aria-label', listening ? t('stopAria') : t('micAria'));
    els.composerMic.setAttribute('aria-label', listening ? t('stopAria') : t('micAria'));
    els.soundBtn.setAttribute('aria-label', state.sound ? t('soundOff') : t('soundOn'));
    els.themeBtn.setAttribute('aria-label', t(state.theme === 'dark' ? 'themeLight' : 'themeDark'));
    if (els.newChatMobile) els.newChatMobile.setAttribute('aria-label', t('newChat'));

    renderDemoList();
    renderForecastDays();
  }

  function renderDemoList() {
    els.demoList.innerHTML = ['weather', 'scheme', 'price', 'fallback'].map(function (intent) {
      return '<button class="demo-item" type="button" data-ask="' + intent + '">' +
        icon(ICONS[intent]) +
        '<span>' + esc(DEMOS[intent][state.lang].question) + '</span>' +
        '</button>';
    }).join('');
  }

  function renderForecastDays() {
    var locale = LOCALES[state.lang];
    var fmt = new Intl.DateTimeFormat(locale, { weekday: 'short' });
    $$('.fc-day').forEach(function (el) {
      var d = new Date();
      d.setDate(d.getDate() + Number(el.getAttribute('data-day-offset') || 0));
      el.textContent = fmt.format(d);
    });
  }

  function setLanguage(lang) {
    if (!I18N[lang]) return;
    state.lang = lang;
    safeSet('rm-lang', lang);
    applyI18n();
  }

  /* ---------- Voice output ---------- */
  function setSpeakingUI(btn) {
    if (state.speakingBtn) state.speakingBtn.classList.remove('is-speaking');
    state.speakingBtn = btn || null;
    if (btn) btn.classList.add('is-speaking');
  }

  function stopSpeaking() {
    speakSeq++;
    if (state.activeAudio) {
      try { state.activeAudio.pause(); } catch (e) {}
      state.activeAudio = null;
    }
    if (state.activeAudioUrl) {
      try { URL.revokeObjectURL(state.activeAudioUrl); } catch (e) {}
      state.activeAudioUrl = null;
    }
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    setSpeakingUI(null);
  }

  function stopProcessing() {
    stopListening();
    stopSpeaking();
    clearPending();
    state.isProcessing = false;
    if (els.stopBtn) els.stopBtn.hidden = true;
    if (els.bigMic) els.bigMic.disabled = false;
    if (els.composerMic) els.composerMic.disabled = false;
    if (els.input) els.input.disabled = false;
    if (els.sendBtn) els.sendBtn.disabled = false;
  }

  function speakBrowserFallback(text, lang, btn, token) {
    if (!('speechSynthesis' in window)) {
      if (token === speakSeq) setSpeakingUI(null);
      toast(t('toastNoVoice'));
      return;
    }
    var utter = new SpeechSynthesisUtterance(text);
    utter.lang = LOCALES[lang] || 'en-IN';
    utter.rate = 0.9;
    utter.pitch = 1;
    var voices = window.speechSynthesis.getVoices();
    var code = (LOCALES[lang] || 'en-IN').slice(0, 2);
    var voice = voices.find(function (v) { return v.lang === LOCALES[lang]; }) ||
      voices.find(function (v) { return v.lang && v.lang.indexOf(code) === 0; });
    if (voice) utter.voice = voice;
    utter.onend = function () { if (token === speakSeq) setSpeakingUI(null); };
    utter.onerror = function () { if (token === speakSeq) setSpeakingUI(null); };
    window.speechSynthesis.speak(utter);
    setSpeakingUI(btn || null);
  }

  function speak(text, lang, btn) {
    stopSpeaking();
    var token = ++speakSeq;
    if (!state.backendOnline) {
      speakBrowserFallback(text, lang, btn, token);
      return;
    }

    setSpeakingUI(btn || null);
    fetch('/api/tts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: text, lang: lang || state.lang })
    })
      .then(function (res) {
        if (!res.ok) throw new Error('TTS HTTP ' + res.status);
        return res.blob();
      })
      .then(function (blob) {
        if (token !== speakSeq) return;
        var url = URL.createObjectURL(blob);
        var audio = new Audio(url);
        state.activeAudio = audio;
        state.activeAudioUrl = url;
        audio.onended = function () {
          if (token === speakSeq) stopSpeaking();
        };
        audio.onerror = function () {
          if (token === speakSeq) speakBrowserFallback(text, lang, btn, token);
        };
        audio.play().catch(function () {
          if (token === speakSeq) speakBrowserFallback(text, lang, btn, token);
        });
      })
      .catch(function () {
        if (token === speakSeq) speakBrowserFallback(text, lang, btn, token);
      });
  }

  /* ---------- Messages ---------- */
  function detectIntent(text) {
    var q = text.toLowerCase();
    var has = function (words) { return words.some(function (w) { return q.indexOf(w) !== -1; }); };
    if (has(['scheme', 'pm-kisan', 'pm kisan', 'kisan', 'installment', 'subsidy', 'योजना', 'किसान', 'पीएम', 'ಯೋಜನೆ', 'ಕಿಸಾನ್', 'ಪಿಎಂ', 'திட்டம்', 'கிசான்', 'பிஎம்'])) return 'scheme';
    if (has(['mandi', 'price', 'market', 'tomato', 'agmarknet', 'भाव', 'मंडी', 'दाम', 'टमाटर', 'ಮಂಡಿ', 'ಬೆಲೆ', 'ದರ', 'ಟೊಮೆಟೊ', 'விலை', 'மண்டி', 'தக்காளி'])) return 'price';
    if (has(['weather', 'rain', 'spray', 'forecast', 'temperature', 'kolar', 'मौसम', 'बारिश', 'छिड़काव', 'कोलार', 'ಹವಾಮಾನ', 'ಮಳೆ', 'ಸಿಂಪಡ', 'ಕೋಲಾರ', 'வானிலை', 'மழை', 'தெளிப்ப', 'கோலார்'])) return 'weather';
    return 'fallback';
  }

  function timeLabel() {
    return new Date().toLocaleTimeString(LOCALES[state.lang], { hour: '2-digit', minute: '2-digit' });
  }

  function scrollThread() {
    requestAnimationFrame(function () { els.thread.scrollTop = els.thread.scrollHeight; });
  }

  function addUserMessage(question, via) {
    var viaIcon = via === 'voice' ? 'i-mic' : (via === 'demo' ? 'i-sparkle' : null);
    var viaLabel = via === 'voice' ? t('voice') : (via === 'demo' ? t('demo') : t('text'));
    var meta = (viaIcon ? icon(viaIcon) : '') + esc(viaLabel) + ' · ' + esc(timeLabel());
    var html = '<article class="msg msg-user">' +
      '<div class="msg-meta">' + meta + '</div>' +
      '<p>' + esc(question) + '</p>' +
      '</article>';
    els.thread.insertAdjacentHTML('beforeend', html);
  }

  function renderTimings(timings) {
    var max = Math.max.apply(null, timings.map(function (x) { return x[1]; }));
    var rows = timings.map(function (row) {
      var width = Math.max(8, Math.round((row[1] / max) * 100));
      return '<div class="timing-row"><span>' + esc(t(row[0])) + '</span>' +
        '<div class="bar"><i style="width:' + width + '%"></i></div>' +
        '<b>' + row[1] + ' ms</b></div>';
    }).join('');
    var total = timings.reduce(function (sum, row) { return sum + row[1]; }, 0);
    return '<div class="timings">' + rows +
      '<div class="timing-row timing-total"><span>' + esc(t('tTotal')) + '</span><div></div><b>' + total + ' ms</b></div>' +
      '</div>';
  }

  function renderSources(demo) {
    if (!demo.sources.length) {
      return '<div class="sources"><div class="no-sources">' + icon('i-info') + '<span>' + esc(t('noSources')) + '</span></div></div>';
    }
    var cards = demo.sources.map(function (s) {
      return '<a class="source" href="' + s.url + '" target="_blank" rel="noopener noreferrer">' +
        '<span class="source-logo">' + esc(s.initial) + '</span>' +
        '<span class="source-body"><b>' + esc(s.title) + '</b>' +
        '<span>' + esc(s.domain) + '<span class="source-tag">' + esc(t(s.tagKey)) + '</span></span></span>' +
        icon('i-arrow-up-right') +
        '</a>';
    }).join('');
    return '<div class="sources"><div class="sources-label">' + esc(t('sourceLabel')) + '</div>' +
      '<div class="source-grid">' + cards + '</div></div>';
  }

  function renderAnswer(demo, intent, lang) {
    var isFallback = demo.is_fallback != null ? Boolean(demo.is_fallback) : (intent === 'fallback');
    var badge = isFallback
      ? '<span class="pill pill-warn"><span class="status-dot"></span>' + esc(t('safeFallback')) + '</span>'
      : '<span class="pill"><span class="status-dot"></span>' + esc(t('grounded')) + ' · ' + Math.round((demo.confidence || 0) * 100) + '%</span>';
    var tools = (demo.tools || []).map(function (tool) { return '<span class="tool-chip">' + esc(tool) + '</span>'; }).join('');
    var answerText = demo.text != null ? demo.text : demo.answer;
    var timings = demo.timings_ms || demo.timings || [['tGenerate', 1]];

    return '<article class="msg msg-bot" data-lang="' + lang + '">' +
      '<header class="msg-head">' +
        '<span class="avatar">' + icon('i-sprout') + '</span>' +
        '<div class="msg-who"><b>RaithaMithra</b><span>' + esc(timeLabel()) + '</span></div>' +
        '<div class="msg-actions">' + badge +
          '<button class="ghost-icon" type="button" data-speak aria-label="' + esc(t('playAria')) + '">' + icon('i-speaker') + '</button>' +
          '<button class="ghost-icon" type="button" data-copy aria-label="' + esc(t('copyAria')) + '">' + icon('i-copy') + '</button>' +
        '</div>' +
      '</header>' +
      '<p class="answer">' + esc(answerText) + '</p>' +
      renderSources(demo) +
      '<footer class="msg-foot">' + tools +
        '<details class="debug"><summary>' + icon('i-chevron-right') + esc(t('details')) + '</summary>' +
        renderTimings(timings) + '</details>' +
      '</footer>' +
      '</article>';
  }

  function finishAsk(typingId, sendId, payload, intent, lang) {
    if (sendId !== state.sendSeq) return;
    var node = document.getElementById(typingId);
    if (!node) return;
    node.outerHTML = renderAnswer(payload, intent, lang);
    scrollThread();
    if (state.sound) {
      var cards = els.thread.querySelectorAll('.msg-bot');
      var lastCard = cards[cards.length - 1];
      var last = lastCard ? lastCard.querySelector('[data-speak]') : null;
      speak(payload.text != null ? payload.text : payload.answer, lang, last);
    }
    state.isProcessing = false;
    if (els.stopBtn) els.stopBtn.hidden = true;
    if (els.bigMic) els.bigMic.disabled = false;
    if (els.composerMic) els.composerMic.disabled = false;
    if (els.input) els.input.disabled = false;
    if (els.sendBtn) els.sendBtn.disabled = false;
  }

  function ask(question, forcedIntent, via) {
    var text = (question || '').trim();
    if (!text) return;
    stopListening();
    stopSpeaking();
    clearPending();

    state.isProcessing = true;
    if (els.stopBtn) els.stopBtn.hidden = false;
    if (els.bigMic) els.bigMic.disabled = true;
    if (els.composerMic) els.composerMic.disabled = true;
    if (els.input) els.input.disabled = true;
    if (els.sendBtn) els.sendBtn.disabled = true;

    var intent = forcedIntent || detectIntent(text);
    var lang = state.lang;
    var demo = DEMOS[intent][lang];
    var sendId = ++state.sendSeq;
    var typingId = 'typing-' + sendId;
    els.stage.classList.add('has-chat');
    $$('.msg-bot', els.thread).forEach(function (card) {
      if (card.querySelector('.typing-card')) card.remove();
    });
    addUserMessage(text, via || 'text');

    var typingHtml = '<article class="msg msg-bot" id="' + typingId + '">' +
      '<div class="typing-card">' +
        '<span class="avatar">' + icon('i-sprout') + '</span>' +
        '<div class="typing-text">' + esc(state.backendOnline ? t('statusSearch') : t('statusStt')) + '</div>' +
        '<span class="typing-dots"><i></i><i></i><i></i></span>' +
      '</div>' +
      '</article>';
    els.thread.insertAdjacentHTML('beforeend', typingHtml);
    scrollThread();

    if (window.innerWidth <= 1080 && via !== 'text') {
      requestAnimationFrame(function () { els.stage.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    }

    var typingEl = document.getElementById(typingId);
    var statusEl = typingEl ? typingEl.querySelector('.typing-text') : null;
    var setStatus = function (key) { if (statusEl) statusEl.textContent = t(key); };

    if (state.backendOnline) {
      schedule(function () { setStatus('statusFetch'); }, 450);
      schedule(function () { setStatus('statusWrite'); }, 1100);
      fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text, lang: lang })
      })
        .then(function (res) {
          if (!res.ok) throw new Error('HTTP ' + res.status);
          return res.json();
        })
        .then(function (data) {
          clearPending();
          finishAsk(typingId, sendId, data, data.is_fallback ? 'fallback' : intent, lang);
        })
        .catch(function () {
          clearPending();
          finishAsk(typingId, sendId, demo, intent, lang);
        });
      return;
    }

    schedule(function () { setStatus('statusSearch'); }, 380);
    schedule(function () { setStatus(intent === 'fallback' ? 'statusWrite' : 'statusFetch'); }, 760);
    schedule(function () { setStatus('statusWrite'); }, 1080);

    schedule(function () {
      finishAsk(typingId, sendId, demo, intent, lang);
    }, 1450);
  }

  function schedule(fn, ms) { state.pending.push(setTimeout(fn, ms)); }
  function clearPending() {
    state.pending.forEach(clearTimeout);
    state.pending = [];
  }

  function resetConversation() {
    stopProcessing();
    state.sendSeq++;
    els.thread.innerHTML = '';
    els.stage.classList.remove('has-chat');
    els.input.value = '';
    if (window.innerWidth <= 1080) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      els.input.focus();
    }
  }

  /* ---------- Voice input ---------- */
  function setListening(on) {
    listening = on;
    els.stage.classList.toggle('is-listening', on);
    els.bigMic.setAttribute('aria-pressed', String(on));
    els.composerMic.setAttribute('aria-pressed', String(on));
    els.micStatus.textContent = on ? t('listeningStatus') : t('tapSpeak');
    els.bigMic.setAttribute('aria-label', on ? t('stopAria') : t('micAria'));
    els.composerMic.setAttribute('aria-label', on ? t('stopAria') : t('micAria'));
    els.micTimer.hidden = !on;

    clearInterval(micTicker);
    if (on) {
      micStarted = Date.now();
      els.micTimer.textContent = '0:00';
      micTicker = setInterval(function () {
        var secs = Math.floor((Date.now() - micStarted) / 1000);
        els.micTimer.textContent = Math.floor(secs / 60) + ':' + String(secs % 60).padStart(2, '0');
      }, 500);
    }
  }

  function cleanupRecorder() {
    if (mediaStream) {
      mediaStream.getTracks().forEach(function (tr) { tr.stop(); });
      mediaStream = null;
    }
    mediaRecorder = null;
    recordedChunks = [];
  }

  function stopListening() {
    if (mediaRecorder && mediaRecorder.state === 'recording') {
      micAbort = false;
      try { mediaRecorder.stop(); } catch (e) { cleanupRecorder(); }
      if (listening) setListening(false);
      return;
    }
    micAbort = true;
    if (recognition) {
      try { recognition.abort(); } catch (e) {}
      recognition = null;
    }
    clearTimeout(simTimer);
    simTimer = null;
    if (listening) setListening(false);
  }

  function simulateVoice() {
    if (listening) return;
    toast(t('toastVoiceUnavailable'));
    setListening(true);
    simTimer = setTimeout(function () {
      simTimer = null;
      var order = ['weather', 'price', 'scheme', 'fallback'];
      var intent = order[sampleIdx % order.length];
      sampleIdx++;
      setListening(false);
      ask(DEMOS[intent][state.lang].question, intent, 'voice');
    }, 1800);
  }

  function startBackendRecording() {
    micAbort = false;
    recordedChunks = [];
    navigator.mediaDevices.getUserMedia({ audio: true })
      .then(function (stream) {
        mediaStream = stream;
        var mime = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '';
        mediaRecorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
        mediaRecorder.ondataavailable = function (e) {
          if (e.data && e.data.size > 0) recordedChunks.push(e.data);
        };
        mediaRecorder.onstop = function () {
          var chunks = recordedChunks.slice();
          var recMime = (mediaRecorder && mediaRecorder.mimeType) || 'audio/webm';
          cleanupRecorder();
          if (micAbort || !chunks.length) {
            toast(t('toastNoSpeech'));
            return;
          }
          var blob = new Blob(chunks, { type: recMime });
          var form = new FormData();
          form.append('audio', blob, 'recording.webm');
          form.append('lang', state.lang);
          els.micStatus.textContent = t('statusStt');
          fetch('/api/stt', { method: 'POST', body: form })
            .then(function (res) {
              if (!res.ok) throw new Error('STT ' + res.status);
              return res.json();
            })
            .then(function (data) {
              els.micStatus.textContent = t('tapSpeak');
              if (data && data.text) ask(data.text, null, 'voice');
              else toast(t('toastNoSpeech'));
            })
            .catch(function () {
              els.micStatus.textContent = t('tapSpeak');
              toast(t('toastNoSpeech'));
            });
        };
        mediaRecorder.start();
        setListening(true);
      })
      .catch(function () {
        cleanupRecorder();
        toast(t('toastMicBlocked'));
        setTimeout(simulateVoice, 350);
      });
  }

  function startListening() {
    if (listening) { stopListening(); return; }
    stopSpeaking();

    if (state.backendOnline && navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder) {
      startBackendRecording();
      return;
    }

    if (!SR) { simulateVoice(); return; }

    micAbort = false;
    try {
      recognition = new SR();
    } catch (err) { simulateVoice(); return; }

    recognition.lang = LOCALES[state.lang];
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = function () { setListening(true); };
    recognition.onresult = function (event) {
      var text = event.results && event.results[0] && event.results[0][0] ? event.results[0][0].transcript.trim() : '';
      setListening(false);
      if (text) ask(text, null, 'voice');
    };
    recognition.onerror = function (event) {
      if (micAbort) return;
      setListening(false);
      var code = event.error;
      if (code === 'no-speech') {
        toast(t('toastNoSpeech'));
      } else if (code === 'not-allowed' || code === 'service-not-allowed') {
        toast(t('toastMicBlocked'));
        setTimeout(simulateVoice, 350);
      } else {
        toast(t('toastNoSpeech'));
      }
    };
    recognition.onend = function () {
      if (!micAbort && listening) setListening(false);
      recognition = null;
    };

    try {
      recognition.start();
    } catch (err) {
      simulateVoice();
    }
  }

  function copyText(text, btn) {
    var done = function () { toast(t('toastCopied')); };
    var fail = function () { toast(t('toastCopyFail')); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(fail);
      return;
    }
    try {
      var area = document.createElement('textarea');
      area.value = text;
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.appendChild(area);
      area.select();
      document.execCommand('copy');
      document.body.removeChild(area);
      done();
    } catch (e) { fail(); }
  }

  function hydrateBackend() {
    fetch('/api/health')
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (h) {
        if (!h || !h.ok) return;
        state.backendOnline = true;
        state.geminiReady = Boolean(h.gemini_configured);
        var modeEl = $('[data-i18n="demoMode"]');
        var noteEl = $('[data-i18n="prototypeNote"]');
        if (modeEl && state.geminiReady) modeEl.textContent = 'Live AI';
        if (noteEl && state.geminiReady) noteEl.textContent = 'Gemini + RAG + edge-tts';

        return fetch('/api/weather?location=Kolar')
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (w) {
            if (!w || w.error || !w.current) return;
            var wCard = $('.weather-card');
            if (!wCard) return;
            var badge = wCard.querySelector('.badge-live');
            var tempEl = wCard.querySelector('.weather-temp');
            var condEl = wCard.querySelector('.weather-cond');
            var rainEls = $$('.fc-rain', wCard);
            var advEl = wCard.querySelector('.advice p');
            if (badge) badge.textContent = 'Live';
            if (tempEl && w.current.temperature_c != null) {
              tempEl.innerHTML = Math.round(w.current.temperature_c) + '<span>°C</span>';
            }
            if (condEl && w.current.condition) {
              var spans = condEl.querySelectorAll('span');
              if (spans[0]) spans[0].textContent = w.current.condition;
              if (spans[1] && w.current.apparent_c != null) spans[1].textContent = 'Feels like ' + Math.round(w.current.apparent_c) + '°';
            }
            if (Array.isArray(w.daily)) {
              w.daily.slice(0, 3).forEach(function (day, i) {
                if (rainEls[i] && day.precipitation_mm != null) {
                  rainEls[i].textContent = Math.round(day.precipitation_mm) + ' mm';
                }
              });
            }
            if (advEl && w.spray_advice && w.spray_advice.recommendation) {
              advEl.textContent = w.spray_advice.recommendation;
            }
          });
      })
      .catch(function () {
        state.backendOnline = false;
      });
  }

  /* ---------- Init ---------- */
  function init() {
    var savedLang = safeGet('rm-lang', '');
    var browserLang = (navigator.language || 'en').slice(0, 2);
    state.lang = I18N[savedLang] ? savedLang : (I18N[browserLang] ? browserLang : 'en');
    state.sound = safeGet('rm-sound', 'on') !== 'off';
    els.soundBtn.setAttribute('aria-pressed', String(state.sound));
    els.langSelect.value = state.lang;
    applyTheme(state.theme);
    applyI18n();
    hydrateBackend();

    els.langSelect.addEventListener('change', function (e) { setLanguage(e.target.value); });

    els.themeBtn.addEventListener('click', function () {
      applyTheme(state.theme === 'dark' ? 'light' : 'dark');
      applyI18n();
    });

    els.soundBtn.addEventListener('click', function () {
      state.sound = !state.sound;
      safeSet('rm-sound', state.sound ? 'on' : 'off');
      els.soundBtn.setAttribute('aria-pressed', String(state.sound));
      els.soundBtn.setAttribute('aria-label', t(state.sound ? 'soundOff' : 'soundOn'));
      if (!state.sound) stopSpeaking();
    });

    els.bigMic.addEventListener('click', startListening);
    els.composerMic.addEventListener('click', startListening);
    if (els.stopBtn) els.stopBtn.addEventListener('click', stopProcessing);
    $('#newChat').addEventListener('click', resetConversation);
    if (els.newChatMobile) els.newChatMobile.addEventListener('click', resetConversation);

    els.composer.addEventListener('submit', function (e) {
      e.preventDefault();
      var value = els.input.value.trim();
      if (!value) { els.input.focus(); return; }
      els.input.value = '';
      ask(value, null, 'text');
    });

    document.addEventListener('click', function (e) {
      var askBtn = e.target.closest('[data-ask]');
      if (askBtn) {
        e.preventDefault();
        var intent = askBtn.getAttribute('data-ask');
        ask(DEMOS[intent][state.lang].question, intent, 'demo');
        return;
      }

      var speakBtn = e.target.closest('[data-speak]');
      if (speakBtn) {
        var article = speakBtn.closest('.msg-bot');
        var answerEl = article ? article.querySelector('.answer') : null;
        if (!answerEl) return;
        if (state.speakingBtn === speakBtn) { stopSpeaking(); return; }
        speak(answerEl.textContent, article.getAttribute('data-lang') || state.lang, speakBtn);
        return;
      }

      var copyBtn = e.target.closest('[data-copy]');
      if (copyBtn) {
        var card = copyBtn.closest('.msg-bot');
        var answer = card ? card.querySelector('.answer') : null;
        if (answer) copyText(answer.textContent, copyBtn);
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (state.isProcessing) {
          stopProcessing();
        } else {
          stopListening();
          stopSpeaking();
        }
      }
    });

    window.addEventListener('pagehide', function () {
      stopListening();
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    });

    if ('speechSynthesis' in window) {
      window.speechSynthesis.onvoiceschanged = function () {};
    }

    setListening(false);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
