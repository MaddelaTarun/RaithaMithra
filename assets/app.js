/* RaithaMithra UI prototype — mock assistant, real browser voice APIs. */
(function () {
  'use strict';

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var LOCALES = { en: 'en-IN', kn: 'kn-IN', hi: 'hi-IN', ta: 'ta-IN' };
  var LANG_NAMES = { en: 'English', kn: 'ಕನ್ನಡ', hi: 'हिन्दी', ta: 'தமிழ்' };

  var I18N = {
    en: {
      brandTag: "Farmer's voice friend", newChat: 'New conversation',
      helplineShort: 'Kisan Call Centre', prototypeNote: 'UI prototype · responses are mocked',
      online: 'Online', demoMode: 'Demo mode', greeting: 'Namaskara, farmer friend',
      heroEyebrow: 'Voice-first farming assistant', heroTitle: 'Ask your farm questions. Out loud.',
      heroSub: 'Weather, government schemes and mandi prices — short, sourced answers in your language.',
      tapSpeak: 'Tap to speak', listeningStatus: 'Listening… tap to stop',
      placeholder: 'Or type your question…',
      disclaimer: 'General guidance only — no pesticide dosage advice. Helpline: Kisan Call Centre 1800-180-1551.',
      demoBadge: 'Demo',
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
      toastVoiceUnavailable: 'Voice input unavailable here — using a demo question.', toastNoVoice: 'Speech playback is not available in this browser.',
      myFarm: 'My Farm', farmKicker: 'My Farm', farmTitle: 'Your crop plan',
      farmSpeakPrompt: 'Tap and tell me what you are growing',
      farmSpeakSub: 'Say the crop, land size and village. I will make the plan.',
      farmTypePlaceholder: 'Or type here…', farmSave: 'Save plan',
      farmExample: 'Example: “I want to grow potato on 2 acres in Kolar.”',
      farmSaving: 'Making your plan…', farmListening: 'Listening… tap to stop',
      farmTranscribing: 'Writing down your words…', farmError: 'Could not save. Please try again.',
      farmChange: 'Change crop', farmUpcoming: 'Next small tasks',
      farmDone: 'Done', farmHear: 'Hear task', farmAllDone: 'All tasks done!',
      farmAllDoneSub: 'Great work. I will remind you when the next window comes.',
      farmProgress: '{done} of {total} tasks done', farmToday: 'Today', farmTomorrow: 'Tomorrow',
      farmAcres: '{n} acres', farmGrowing: 'Growing', farmPlanning: 'Planning', farmSownOn: 'Sown on {date}',
      farmPlannedSowing: 'Sowing on {date}',
      farmInDays: 'In {n} days', farmOverdue: 'Was due {n} day(s) ago', farmStep: 'Task {n} of {total}', farmDueNow: 'Do this now',
      farmLater: 'Later',
      farmPrepare: 'Prepare the field', farmSowing: 'Sow {crop}', farmWatering: 'Water {crop}',
      farmSpraying: 'Spray {crop}', farmWeeding: 'Remove weeds', farmFertilizer: 'Add fertilizer',
      farmNotePrepare: 'Clear the field and mix compost.', farmNoteSowing: 'Sow in the morning with 30 cm between rows.',
      farmNoteWatering: 'Water early morning or evening. Do not flood the roots.',
      farmNoteSpraying: 'Spray only early morning (6-9 AM) when dry and calm.',
      farmNoteWeeding: 'Remove weeds by hand around the plants.',
      farmTaskSpeech: '{when}: {task}. {note}',
      farmBadgeToast: '{n} farm task(s) need attention today.',
      farmSaveCrop: 'Crop plan saved', farmNoCrop: 'I did not catch the crop. Please say it again.',
      farmChangeConfirm: 'Start a new crop plan? The old plan will be replaced.',
      farmClose: 'Close', farmNeedVoice: 'Voice needs the backend. Type instead.', farmTaskDone: 'Good job!'
    },
    hi: {
      brandTag: 'किसानों का आवाज़ साथी', newChat: 'नई बातचीत',
      helplineShort: 'किसान कॉल सेंटर', prototypeNote: 'UI प्रोटोटाइप · जवाब डेमो डेटा से',
      online: 'ऑनलाइन', demoMode: 'डेमो मोड', greeting: 'नमस्ते, किसान मित्र',
      heroEyebrow: 'आवाज़-आधारित कृषि सहायक', heroTitle: 'अपने खेत के सवाल बोलकर पूछें।',
      heroSub: 'मौसम, सरकारी योजनाएँ और मंडी भाव — आपकी भाषा में छोटे, स्रोत-सहित जवाब।',
      tapSpeak: 'बोलने के लिए दबाएँ', listeningStatus: 'सुन रहे हैं… रोकने के लिए दबाएँ',
      placeholder: 'या अपना सवाल लिखें…',
      disclaimer: 'केवल सामान्य सलाह — कीटनाशक की मात्रा नहीं। हेल्पलाइन: किसान कॉल सेंटर 1800-180-1551।',
      demoBadge: 'डेमो',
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
      toastVoiceUnavailable: 'यहाँ आवाज़ इनपुट उपलब्ध नहीं — डेमो सवाल लिया जा रहा है।', toastNoVoice: 'इस ब्राउज़र में आवाज़ सुनाना उपलब्ध नहीं है।',
      myFarm: 'मेरा खेत', farmKicker: 'मेरा खेत', farmTitle: 'आपकी फसल योजना',
      farmSpeakPrompt: 'दबाएँ और बताएं कि आप क्या उगा रहे हैं',
      farmSpeakSub: 'फसल, जमीन का आकार और गाँव बोलें। मैं योजना बना दूंगा।',
      farmTypePlaceholder: 'या यहाँ लिखें…', farmSave: 'योजना सेव करें',
      farmExample: 'उदाहरण: “मैं कोलार में 2 एकड़ में आलू उगाना चाहता हूं।”',
      farmSaving: 'आपकी योजना बना रहे हैं…', farmListening: 'सुन रहे हैं… रोकने के लिए दबाएँ',
      farmTranscribing: 'आपकी बात लिख रहे हैं…', farmError: 'सेव नहीं हो पाया। फिर कोशिश करें।',
      farmChange: 'फसल बदलें', farmUpcoming: 'अगले छोटे काम',
      farmDone: 'पूरा हुआ', farmHear: 'काम सुनें', farmAllDone: 'सारे काम पूरे!',
      farmAllDoneSub: 'बहुत बढ़िया। अगला समय आने पर मैं याद दिलाऊंगा।',
      farmProgress: '{total} में से {done} काम पूरे', farmToday: 'आज', farmTomorrow: 'कल',
      farmAcres: '{n} एकड़', farmGrowing: 'बढ़ रहा है', farmPlanning: 'योजना', farmSownOn: 'बोया {date}',
      farmPlannedSowing: 'बोना {date}',
      farmInDays: '{n} दिन में', farmOverdue: '{n} दिन पहले करना था', farmStep: 'काम {n} / {total}', farmDueNow: 'अब करें',
      farmLater: 'बाद में',
      farmPrepare: 'खेत तैयार करें', farmSowing: '{crop} बोएं', farmWatering: '{crop} को पानी दें',
      farmSpraying: '{crop} पर छिड़काव करें', farmWeeding: 'खरपतवार निकालें', farmFertilizer: 'खाद डालें',
      farmNotePrepare: 'खेत साफ करें और कंपोस्ट मिलाएं।', farmNoteSowing: 'सुबह बोएं, पंक्तियों में 30 सेमी दूरी रखें।',
      farmNoteWatering: 'सुबह या शाम पानी दें। जड़ों में पानी न भरें।',
      farmNoteSpraying: 'सिर्फ सुबह 6-9 बजे, सूखे और शांत मौसम में छिड़काव करें।',
      farmNoteWeeding: 'पौधों के आसपास हाथ से खरपतवार निकालें।',
      farmTaskSpeech: '{when}: {task}। {note}',
      farmBadgeToast: 'आज {n} काम ध्यान देने योग्य हैं।',
      farmSaveCrop: 'फसल योजना सेव हो गई', farmNoCrop: 'फसल समझ नहीं आई। फिर बोलें।',
      farmChangeConfirm: 'नई फसल योजना शुरू करें? पुरानी योजना बदल जाएगी।',
      farmClose: 'बंद करें', farmNeedVoice: 'आवाज़ के लिए बैकएंड चाहिए। लिखकर बताएं।', farmTaskDone: 'बहुत बढ़िया!'
    },
    kn: {
      brandTag: 'ರೈತರ ಧ್ವನಿ ಮಿತ್ರ', newChat: 'ಹೊಸ ಸಂಭಾಷಣೆ',
      helplineShort: 'ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್', prototypeNote: 'UI ಮಾದರಿ · ಉತ್ತರಗಳು ಡೆಮೊ ಡೇಟಾ',
      online: 'ಆನ್‌ಲೈನ್', demoMode: 'ಡೆಮೊ ಮೋಡ್', greeting: 'ನಮಸ್ಕಾರ, ರೈತ ಮಿತ್ರ',
      heroEyebrow: 'ಧ್ವನಿ ಆಧಾರಿತ ಕೃಷಿ ಸಹಾಯಕ', heroTitle: 'ನಿಮ್ಮ ಬೆಳೆ ಪ್ರಶ್ನೆಗಳನ್ನು ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ.',
      heroSub: 'ಹವಾಮಾನ, ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು ಮತ್ತು ಮಂಡಿ ಬೆಲೆಗಳು — ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ಸಣ್ಣ, ಮೂಲಸಹಿತ ಉತ್ತರ.',
      tapSpeak: 'ಮಾತನಾಡಲು ಒತ್ತಿ', listeningStatus: 'ಕೇಳುತ್ತಿದ್ದೇವೆ… ನಿಲ್ಲಿಸಲು ಒತ್ತಿ',
      placeholder: 'ಅಥವಾ ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಬರೆಯಿರಿ…',
      disclaimer: 'ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ ಮಾತ್ರ — ಕೀಟನಾಶಕ ಪ್ರಮಾಣ ಸೂಚನೆ ಇಲ್ಲ. ಸಹಾಯವಾಣಿ: ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551.',
      demoBadge: 'ಡೆಮೊ',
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
      toastVoiceUnavailable: 'ಇಲ್ಲಿ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಲಭ್ಯವಿಲ್ಲ — ಡೆಮೊ ಪ್ರಶ್ನೆ ಬಳಸಲಾಗುತ್ತಿದೆ.', toastNoVoice: 'ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಪ್ಲೇಬ್ಯಾಕ್ ಲಭ್ಯವಿಲ್ಲ.',
      myFarm: 'ನನ್ನ ಹೊಲ', farmKicker: 'ನನ್ನ ಹೊಲ', farmTitle: 'ನಿಮ್ಮ ಬೆಳೆ ಯೋಜನೆ',
      farmSpeakPrompt: 'ಒತ್ತಿ, ಏನು ಬೆಳೆಯುತ್ತೀರಿ ಎಂದು ಹೇಳಿ',
      farmSpeakSub: 'ಬೆಳೆ, ಜಮೀನಿನ ಗಾತ್ರ ಮತ್ತು ಊರು ಹೇಳಿ. ನಾನು ಯೋಜನೆ ಮಾಡುತ್ತೇನೆ.',
      farmTypePlaceholder: 'ಅಥವಾ ಇಲ್ಲಿ ಬರೆಯಿರಿ…', farmSave: 'ಯೋಜನೆ ಉಳಿಸಿ',
      farmExample: 'ಉದಾಹರಣೆ: “ನಾನು ಕೋಲಾರದಲ್ಲಿ 2 ಎಕರೆಯಲ್ಲಿ ಆಲೂಗಡ್ಡೆ ಬೆಳೆಯಲು ಬಯಸುತ್ತೇನೆ.”',
      farmSaving: 'ನಿಮ್ಮ ಯೋಜನೆ ಮಾಡುತ್ತಿದ್ದೇವೆ…', farmListening: 'ಕೇಳುತ್ತಿದ್ದೇವೆ… ನಿಲ್ಲಿಸಲು ಒತ್ತಿ',
      farmTranscribing: 'ನಿಮ್ಮ ಮಾತು ಬರೆಯುತ್ತಿದ್ದೇವೆ…', farmError: 'ಉಳಿಸಲಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
      farmChange: 'ಬೆಳೆ ಬದಲಿಸಿ', farmUpcoming: 'ಮುಂದಿನ ಸಣ್ಣ ಕೆಲಸಗಳು',
      farmDone: 'ಮುಗಿಯಿತು', farmHear: 'ಕೆಲಸ ಕೇಳಿ', farmAllDone: 'ಎಲ್ಲಾ ಕೆಲಸ ಮುಗಿದಿದೆ!',
      farmAllDoneSub: 'ಚೆನ್ನಾಗಿದೆ. ಮುಂದಿನ ಸಮಯ ಬಂದಾಗ ನೆನಪಿಸುತ್ತೇನೆ.',
      farmProgress: '{total} ರಲ್ಲಿ {done} ಕೆಲಸ ಮುಗಿದಿದೆ', farmToday: 'ಇಂದು', farmTomorrow: 'ನಾಳೆ',
      farmAcres: '{n} ಎಕರೆ', farmGrowing: 'ಬೆಳೆಯುತ್ತಿದೆ', farmPlanning: 'ಯೋಜನೆ', farmSownOn: 'ಬಿತ್ತನೆ {date}',
      farmPlannedSowing: 'ಬಿತ್ತನೆ {date}',
      farmInDays: '{n} ದಿನದಲ್ಲಿ', farmOverdue: '{n} ದಿನಗಳ ಹಿಂದೆ ಮಾಡಬೇಕಿತ್ತು', farmStep: 'ಕೆಲಸ {n} / {total}', farmDueNow: 'ಈಗ ಮಾಡಿ',
      farmLater: 'ನಂತರ',
      farmPrepare: 'ಹೊಲ ಸಿದ್ಧಪಡಿಸಿ', farmSowing: '{crop} ಬಿತ್ತಿ', farmWatering: '{crop} ಗೆ ನೀರು ಹಾಕಿ',
      farmSpraying: '{crop} ಗೆ ಸಿಂಪಡಿಸಿ', farmWeeding: 'ಕಳೆ ತೆಗೆಯಿರಿ', farmFertilizer: 'ಗೊಬ್ಬರ ಹಾಕಿ',
      farmNotePrepare: 'ಹೊಲ ಸ್ವಚ್ಛಗೊಳಿಸಿ ಕಾಂಪೋಸ್ಟ್ ಸೇರಿಸಿ.', farmNoteSowing: 'ಬೆಳಿಗ್ಗೆ ಬಿತ್ತಿ, ಸಾಲುಗಳ ನಡುವೆ 30 ಸೆಂ.ಮೀ ಇರಿಸಿ.',
      farmNoteWatering: 'ಬೆಳಿಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ನೀರು ಹಾಕಿ. ಬೇರುಗಳಲ್ಲಿ ನೀರು ನಿಲ್ಲಿಸಬೇಡಿ.',
      farmNoteSpraying: 'ಒಣ ಮತ್ತು ಶಾಂತ ಹವೆಯಲ್ಲಿ ಬೆಳಿಗ್ಗೆ 6-9 ಗಂಟೆ ಸಿಂಪಡಿಸಿ.',
      farmNoteWeeding: 'ಗಿಡಗಳ ಸುತ್ತ ಕೈಯಿಂದ ಕಳೆ ತೆಗೆಯಿರಿ.',
      farmTaskSpeech: '{when}: {task}. {note}',
      farmBadgeToast: 'ಇಂದು {n} ಕೆಲಸಗಳಿಗೆ ಗಮನ ಬೇಕು.',
      farmSaveCrop: 'ಬೆಳೆ ಯೋಜನೆ ಉಳಿಸಲಾಗಿದೆ', farmNoCrop: 'ಬೆಳೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ.',
      farmChangeConfirm: 'ಹೊಸ ಬೆಳೆ ಯೋಜನೆ ಪ್ರಾರಂಭಿಸಬೇಕೇ? ಹಳೆಯ ಯೋಜನೆ ಬದಲಾಗುತ್ತದೆ.',
      farmClose: 'ಮುಚ್ಚಿ', farmNeedVoice: 'ಧ್ವನಿಗೆ ಬ್ಯಾಕೆಂಡ್ ಬೇಕು. ಬರೆದು ಹೇಳಿ.', farmTaskDone: 'ಚೆನ್ನಾಗಿದೆ!'
    },
    ta: {
      brandTag: 'விவசாயிகளின் குரல் நண்பன்', newChat: 'புதிய உரையாடல்',
      helplineShort: 'கிசான் அழைப்பு மையம்', prototypeNote: 'UI மாதிரி · பதில்கள் டெமோ தரவு',
      online: 'ஆன்லைன்', demoMode: 'டெமோ பயன்முறை', greeting: 'வணக்கம், விவசாயி நண்பரே',
      heroEyebrow: 'குரல் அடிப்படையிலான விவசாய உதவியாளர்', heroTitle: 'உங்கள் விவசாயக் கேள்விகளைக் குரலில் கேளுங்கள்.',
      heroSub: 'வானிலை, அரசு திட்டங்கள், மண்டி விலைகள் — உங்கள் மொழியில் சுருக்கமான, ஆதாரத்துடன் கூடிய பதில்கள்.',
      tapSpeak: 'பேசத் தட்டுங்கள்', listeningStatus: 'கேட்கிறோம்… நிறுத்தத் தட்டுங்கள்',
      placeholder: 'அல்லது கேள்வியை எழுதுங்கள்…',
      disclaimer: 'பொதுவான வழிகாட்டல் மட்டும் — பூச்சிக்கொல்லி அளவு பரிந்துரை இல்லை. உதவி: கிசான் அழைப்பு மையம் 1800-180-1551.',
      demoBadge: 'டெமோ',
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
      toastVoiceUnavailable: 'இங்கே குரல் உள்ளீடு இல்லை — டெமோ கேள்வி பயன்படுத்தப்படுகிறது.', toastNoVoice: 'இந்த உலாவியில் குரல் இயக்கம் இல்லை.',
      myFarm: 'என் நிலம்', farmKicker: 'என் நிலம்', farmTitle: 'உங்கள் பயிர் திட்டம்',
      farmSpeakPrompt: 'தட்டி, நீங்கள் என்ன பயிரிடுகிறீர்கள் என்று சொல்லுங்கள்',
      farmSpeakSub: 'பயிர், நில அளவு, ஊர் சொல்லுங்கள். நான் திட்டம் தயார் செய்கிறேன்.',
      farmTypePlaceholder: 'அல்லது இங்கே எழுதுங்கள்…', farmSave: 'திட்டத்தை சேமி',
      farmExample: 'உதாரணம்: “நான் கோலாரில் 2 ஏக்கரில் உருளைக்கிழங்கு பயிரிட விரும்புகிறேன்.”',
      farmSaving: 'உங்கள் திட்டத்தை தயார் செய்கிறோம்…', farmListening: 'கேட்கிறோம்… நிறுத்தத் தட்டுங்கள்',
      farmTranscribing: 'உங்கள் பேச்சை எழுத்தாக்குகிறோம்…', farmError: 'சேமிக்க முடியவில்லை. மீண்டும் முயற்சிக்கவும்.',
      farmChange: 'பயிரை மாற்று', farmUpcoming: 'அடுத்த சிறிய வேலைகள்',
      farmDone: 'முடிந்தது', farmHear: 'வேலையைக் கேள்', farmAllDone: 'எல்லா வேலைகளும் முடிந்தன!',
      farmAllDoneSub: 'நல்ல வேலை. அடுத்த நேரம் வரும்போது நினைவூட்டுகிறேன்.',
      farmProgress: '{total} இல் {done} வேலை முடிந்தது', farmToday: 'இன்று', farmTomorrow: 'நாளை',
      farmAcres: '{n} ஏக்கர்', farmGrowing: 'வளர்கிறது', farmPlanning: 'திட்டம்', farmSownOn: 'விதைத்தது {date}',
      farmPlannedSowing: 'விதைப்பு {date}',
      farmInDays: '{n} நாட்களில்', farmOverdue: '{n} நாட்களுக்கு முன்பே செய்ய வேண்டும்', farmStep: 'வேலை {n} / {total}', farmDueNow: 'இப்போது செய்யுங்கள்',
      farmLater: 'பிறகு',
      farmPrepare: 'நிலத்தை தயார் செய்', farmSowing: '{crop} விதை', farmWatering: '{crop} க்கு தண்ணீர்',
      farmSpraying: '{crop} தெளி', farmWeeding: 'களை எடு', farmFertilizer: 'உரம் இடு',
      farmNotePrepare: 'நிலத்தை சுத்தம் செய்து உரம் கலக்கவும்.', farmNoteSowing: 'காலையில் விதைக்கவும், வரிசைகளுக்கு இடையே 30 செ.மீ இடைவெளி விடவும்.',
      farmNoteWatering: 'காலை அல்லது மாலை தண்ணீர் ஊற்றுங்கள். வேர்களில் தண்ணீர் தேங்காமல் பாருங்கள்.',
      farmNoteSpraying: 'வறண்ட அமைதியான நேரத்தில் காலை 6-9 மணிக்கு மட்டும் தெளிக்கவும்.',
      farmNoteWeeding: 'செடிகளைச் சுற்றி கைகளால் களை எடுங்கள்.',
      farmTaskSpeech: '{when}: {task}. {note}',
      farmBadgeToast: 'இன்று {n} வேலைகளுக்கு கவனம் தேவை.',
      farmSaveCrop: 'பயிர் திட்டம் சேமிக்கப்பட்டது', farmNoCrop: 'பயிர் புரியவில்லை. மீண்டும் சொல்லுங்கள்.',
      farmChangeConfirm: 'புதிய பயிர் திட்டம் தொடங்கவா? பழைய திட்டம் மாற்றப்படும்.',
      farmClose: 'மூடு', farmNeedVoice: 'குரலுக்கு பின்தளம் தேவை. எழுதுங்கள்.', farmTaskDone: 'நல்ல வேலை!'
    }
  };

  var FARM_EXTRA = {
    en: {
      farmDueText: '{n} task(s) need attention today.',
      farmRemind: 'Remind me',
      farmNotifyTitle: 'RaithaMithra farm reminder',
      farmNotifyBody: '{n} task(s) need attention today. Next: {task}.',
      farmNotifyOn: 'Reminders are on.',
      farmNotifyBlocked: 'Notifications are blocked. Allow them in browser settings.',
      farmNotifyUnsupported: 'This browser cannot show reminders.',
      farmChatTitle: 'Ask about your crop',
      farmChatHint: 'Answers use your plot and today weather.',
      farmChatPlaceholder: 'Ask about watering, spraying, pests…',
      farmChatSend: 'Ask',
      farmChatThinking: 'Thinking…',
      farmChatError: 'Could not get an answer. Please try again.',
      farmChipWater: 'Water?', farmChipSpray: 'Spray?', farmChipSow: 'Sowing?', farmChipFarm: 'My farm?',
      farmAskWater: 'Should I water my crop today?',
      farmAskSpray: 'Should I spray today?',
      farmAskSow: 'When should I sow?',
      farmAskFarm: 'Show my farm'
    },
    hi: {
      farmDueText: 'आज {n} काम ध्यान देने योग्य हैं।',
      farmRemind: 'याद दिलाएं',
      farmNotifyTitle: 'RaithaMithra खेत याददाश्त',
      farmNotifyBody: 'आज {n} काम ध्यान देने योग्य हैं। अगला: {task}।',
      farmNotifyOn: 'याददाश्त चालू है।',
      farmNotifyBlocked: 'सूचनाएं बंद हैं। ब्राउज़र सेटिंग में अनुमति दें।',
      farmNotifyUnsupported: 'यह ब्राउज़र याददाश्त नहीं दिखा सकता।',
      farmChatTitle: 'अपनी फसल के बारे में पूछें',
      farmChatHint: 'जवाब आपके खेत और आज के मौसम से बनते हैं।',
      farmChatPlaceholder: 'पानी, छिड़काव, कीट के बारे में पूछें…',
      farmChatSend: 'पूछें',
      farmChatThinking: 'सोच रहे हैं…',
      farmChatError: 'जवाब नहीं मिला। फिर कोशिश करें।',
      farmChipWater: 'पानी?', farmChipSpray: 'छिड़काव?', farmChipSow: 'बुवाई?', farmChipFarm: 'मेरा खेत?',
      farmAskWater: 'क्या आज मेरी फसल को पानी दें?',
      farmAskSpray: 'क्या आज छिड़काव करें?',
      farmAskSow: 'बुवाई कब करें?',
      farmAskFarm: 'मेरा खेत दिखाएं'
    },
    kn: {
      farmDueText: 'ಇಂದು {n} ಕೆಲಸಗಳಿಗೆ ಗಮನ ಬೇಕು.',
      farmRemind: 'ನೆನಪಿಸಿ',
      farmNotifyTitle: 'RaithaMithra ಹೊಲ ನೆನಪು',
      farmNotifyBody: 'ಇಂದು {n} ಕೆಲಸಗಳಿಗೆ ಗಮನ ಬೇಕು. ಮುಂದಿನದು: {task}.',
      farmNotifyOn: 'ನೆನಪುಗಳು ಆನ್ ಆಗಿವೆ.',
      farmNotifyBlocked: 'ಅಧಿಸೂಚನೆಗಳು ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ. ಬ್ರೌಸರ್ ಸೆಟ್ಟಿಂಗ್ಸ್‌ನಲ್ಲಿ ಅನುಮತಿ ಕೊಡಿ.',
      farmNotifyUnsupported: 'ಈ ಬ್ರೌಸರ್ ನೆನಪು ತೋರಿಸಲಾರದು.',
      farmChatTitle: 'ನಿಮ್ಮ ಬೆಳೆ ಬಗ್ಗೆ ಕೇಳಿ',
      farmChatHint: 'ಉತ್ತರಗಳು ನಿಮ್ಮ ಹೊಲ ಮತ್ತು ಇಂದಿನ ಹವಾಮಾನದ ಮೇಲೆ ಆಧಾರಿತ.',
      farmChatPlaceholder: 'ನೀರು, ಸಿಂಪಡಣೆ, ಕೀಟಗಳ ಬಗ್ಗೆ ಕೇಳಿ…',
      farmChatSend: 'ಕೇಳಿ',
      farmChatThinking: 'ಯೋಚಿಸುತ್ತಿದ್ದೇವೆ…',
      farmChatError: 'ಉತ್ತರ ಸಿಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
      farmChipWater: 'ನೀರು?', farmChipSpray: 'ಸಿಂಪಡಣೆ?', farmChipSow: 'ಬಿತ್ತನೆ?', farmChipFarm: 'ನನ್ನ ಹೊಲ?',
      farmAskWater: 'ಇಂದು ನನ್ನ ಬೆಳೆಗೆ ನೀರು ಹಾಕಬೇಕೇ?',
      farmAskSpray: 'ಇಂದು ಸಿಂಪಡಿಸಬೇಕೇ?',
      farmAskSow: 'ಬಿತ್ತನೆ ಯಾವಾಗ?',
      farmAskFarm: 'ನನ್ನ ಹೊಲ ತೋರಿಸಿ'
    },
    ta: {
      farmDueText: 'இன்று {n} வேலைகளுக்கு கவனம் தேவை.',
      farmRemind: 'நினைவூட்டு',
      farmNotifyTitle: 'RaithaMithra நில நினைவூட்டல்',
      farmNotifyBody: 'இன்று {n} வேலைகளுக்கு கவனம் தேவை. அடுத்தது: {task}.',
      farmNotifyOn: 'நினைவூட்டல்கள் இயக்கப்பட்டுள்ளன.',
      farmNotifyBlocked: 'அறிவிப்புகள் தடுக்கப்பட்டுள்ளன. உலாவி அமைப்புகளில் அனுமதிக்கவும்.',
      farmNotifyUnsupported: 'இந்த உலாவியால் நினைவூட்டல் காட்ட முடியாது.',
      farmChatTitle: 'உங்கள் பயிர் பற்றி கேளுங்கள்',
      farmChatHint: 'பதில்கள் உங்கள் நிலம் மற்றும் இன்றைய வானிலையை அடிப்படையாகக் கொண்டவை.',
      farmChatPlaceholder: 'நீர், தெளிப்பு, பூச்சிகள் பற்றி கேளுங்கள்…',
      farmChatSend: 'கேள்',
      farmChatThinking: 'யோசிக்கிறோம்…',
      farmChatError: 'பதில் கிடைக்கவில்லை. மீண்டும் முயற்சிக்கவும்.',
      farmChipWater: 'நீர்?', farmChipSpray: 'தெளிப்பு?', farmChipSow: 'விதைப்பு?', farmChipFarm: 'என் நிலம்?',
      farmAskWater: 'இன்று என் பயிருக்கு தண்ணீர் ஊற்றலாமா?',
      farmAskSpray: 'இன்று தெளிக்கலாமா?',
      farmAskSow: 'எப்போது விதைக்க வேண்டும்?',
      farmAskFarm: 'என் நிலத்தை காட்டு'
    }
  };
  Object.keys(FARM_EXTRA).forEach(function (lang) {
    if (!I18N[lang]) return;
    Object.keys(FARM_EXTRA[lang]).forEach(function (key) { I18N[lang][key] = FARM_EXTRA[lang][key]; });
  });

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
    isProcessing: false,
    farmerId: ''
  };

  var els = {
    stage: $('#stage'), hero: $('#hero'), thread: $('#thread'), input: $('#composer-input'),
    composer: $('#composer'), langSelect: $('#langSelect'),
    heroLang: $('#heroLang'), micStatus: $('#micStatus'), micTimer: $('#micTimer'),
    composerMic: $('#composerMic'), soundBtn: $('#soundBtn'),
    themeBtn: $('#themeBtn'), newChatMobile: $('#newChatMobile'), toast: $('#toast'),
    sendBtn: $('.send-btn'),
    farmBtn: $('#farmBtn'), farmBtnMobile: $('#farmBtnMobile'),
    farmBadge: $('#farmBadge'), farmBadgeMobile: $('#farmBadgeMobile'),
    farmOverlay: $('#farmOverlay'), farmSheet: $('#farmSheet'),
    farmClose: $('#farmClose'), farmMic: $('#farmMic'), farmForm: $('#farmForm'),
    farmInput: $('#farmInput'), farmStatus: $('#farmStatus'), farmSetup: $('#farmSetup'),
    farmPlan: $('#farmPlan'), farmPlot: $('#farmPlot'), farmProgressBar: $('#farmProgressBar'),
    farmProgressText: $('#farmProgressText'), farmTask: $('#farmTask'),
    farmUpcomingList: $('#farmUpcomingList'), farmChange: $('#farmChange'),
    farmDue: $('#farmDue'), farmDueText: $('#farmDueText'), farmRemind: $('#farmRemind'),
    farmChatLog: $('#farmChatLog'), farmChatForm: $('#farmChatForm'),
    farmChatInput: $('#farmChatInput'), farmChatChips: $('#farmChatChips')
  };

  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  var listening = false;
  var recognition = null;
  var simTimer = null;
  var micTicker = null;
  var micStarted = 0;
  var sampleIdx = 0;
  var swRegistration = null;
  var farmChatBusy = false;
  var toastTimer = null;
  var micAbort = false;
  var speakSeq = 0;
  var mediaRecorder = null;
  var mediaStream = null;
  var recordedChunks = [];
  var farmData = null;
  var farmListening = false;
  var farmBusy = false;
  var farmNoteTimer = null;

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
    if (!listening) els.micStatus.textContent = '';
    els.composerMic.setAttribute('aria-label', listening ? t('stopAria') : t('micAria'));
    els.soundBtn.setAttribute('aria-label', state.sound ? t('soundOff') : t('soundOn'));
    els.themeBtn.setAttribute('aria-label', t(state.theme === 'dark' ? 'themeLight' : 'themeDark'));
    if (els.newChatMobile) els.newChatMobile.setAttribute('aria-label', t('newChat'));
    if (els.farmBtnMobile) els.farmBtnMobile.setAttribute('aria-label', t('myFarm'));
    if (els.farmClose) els.farmClose.setAttribute('aria-label', t('farmClose'));
    if (els.farmMic) els.farmMic.setAttribute('aria-label', t('farmSpeakPrompt'));
    if (els.farmInput) els.farmInput.setAttribute('aria-label', t('farmTypePlaceholder'));
  }

  function setLanguage(lang) {
    if (!I18N[lang]) return;
    state.lang = lang;
    safeSet('rm-lang', lang);
    applyI18n();
    if (farmData) {
      renderFarm(farmData);
      if (state.backendOnline) loadFarm(false);
    }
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
    var pauseBtn = document.querySelector('.msg-bot [data-pause]');
    if (pauseBtn) pauseBtn.hidden = true;
  }

  function stopProcessing() {
    stopListening();
    stopSpeaking();
    clearPending();
    state.isProcessing = false;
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
    var article = btn ? btn.closest('.msg-bot') : null;
    var pauseBtn = article ? article.querySelector('[data-pause]') : null;
    if (pauseBtn) pauseBtn.hidden = false;

    var utter = new SpeechSynthesisUtterance(text);
    utter.lang = LOCALES[lang] || 'en-IN';
    utter.rate = 0.9;
    utter.pitch = 1;
    var voices = window.speechSynthesis.getVoices();
    var code = (LOCALES[lang] || 'en-IN').slice(0, 2);
    var voice = voices.find(function (v) { return v.lang === LOCALES[lang]; }) ||
      voices.find(function (v) { return v.lang && v.lang.indexOf(code) === 0; });
    if (voice) utter.voice = voice;
    utter.onend = function () { if (token === speakSeq) { setSpeakingUI(null); var pb = document.querySelector('.msg-bot [data-pause]'); if (pb) pb.hidden = true; } };
    utter.onerror = function () { if (token === speakSeq) { setSpeakingUI(null); var pb = document.querySelector('.msg-bot [data-pause]'); if (pb) pb.hidden = true; } };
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

    var article = btn ? btn.closest('.msg-bot') : null;
    var pauseBtn = article ? article.querySelector('[data-pause]') : null;
    if (pauseBtn) pauseBtn.hidden = false;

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
          '<button class="ghost-icon pause-btn" type="button" data-pause aria-label="Pause response" hidden>' + icon('i-stop') + '</button>' +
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
        body: JSON.stringify({ question: text, lang: lang, farmer_id: state.farmerId })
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
    els.composerMic.setAttribute('aria-pressed', String(on));
    if (on) {
      els.micStatus.textContent = t('listeningStatus');
    } else {
      els.micStatus.textContent = '';
    }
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

  function transcribeBlob(blob, statusEl, onText) {
    var form = new FormData();
    form.append('audio', blob, 'recording.webm');
    form.append('lang', state.lang);
    if (statusEl) statusEl.textContent = t('statusStt');
    fetch('/api/stt', { method: 'POST', body: form })
      .then(function (res) {
        if (!res.ok) throw new Error('STT ' + res.status);
        return res.json();
      })
      .then(function (data) {
        if (statusEl) statusEl.textContent = '';
        if (data && data.text) onText(data.text);
        else toast(t('toastNoSpeech'));
      })
      .catch(function () {
        if (statusEl) statusEl.textContent = '';
        toast(t('toastNoSpeech'));
      });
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
          transcribeBlob(new Blob(chunks, { type: recMime }), els.micStatus, function (text) {
            ask(text, null, 'voice');
          });
        };

        // Live transcription during recording using SpeechRecognition
        if (SR) {
          try {
            recognition = new SR();
            recognition.lang = LOCALES[state.lang];
            recognition.interimResults = true;
            recognition.maxAlternatives = 1;
            recognition.onresult = function (event) {
              var interim = event.results && event.results[0] && event.results[0][0] && event.results[0][0].transcript ? event.results[0][0].transcript.trim() : '';
              if (interim) {
                els.micStatus.textContent = interim + '...';
              }
            };
            recognition.onerror = function () {};
            recognition.onend = function () {};
            recognition.start();
          } catch (err) {}
        }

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
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onstart = function () { setListening(true); };
    recognition.onresult = function (event) {
      var interim = event.results && event.results[0] && event.results[0][0] && event.results[0][0].transcript ? event.results[0][0].transcript.trim() : '';
      if (interim) {
        els.micStatus.textContent = interim + '...';
      }
      if (event.results[0].isFinal && interim) {
        setListening(false);
        ask(interim, null, 'voice');
      }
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

  /* ---------- My Farm ---------- */
  var TASK_ICONS = {
    prepare: 'i-seed', sowing: 'i-seed', watering: 'i-drop',
    spraying: 'i-spray', weeding: 'i-leaf', fertilizer: 'i-leaf'
  };
  var TASK_TITLE = {
    prepare: 'farmPrepare', sowing: 'farmSowing', watering: 'farmWatering',
    spraying: 'farmSpraying', weeding: 'farmWeeding', fertilizer: 'farmFertilizer'
  };
  var TASK_NOTE = {
    prepare: 'farmNotePrepare', sowing: 'farmNoteSowing', watering: 'farmNoteWatering',
    spraying: 'farmNoteSpraying', weeding: 'farmNoteWeeding'
  };
  var FARM_MOVED = {
    en: { rain: 'Moved because rain is expected.', wind: 'Moved because strong wind is expected.' },
    hi: { rain: 'बारिश की संभावना के कारण आगे बढ़ाया।', wind: 'तेज हवा के कारण आगे बढ़ाया।' },
    kn: { rain: 'ಮಳೆ ಸಾಧ್ಯತೆಯಿಂದ ಮುಂದೂಡಲಾಗಿದೆ.', wind: 'ಗಾಳಿ ಜೋರಾಗಿರುವುದರಿಂದ ಮುಂದೂಡಲಾಗಿದೆ.' },
    ta: { rain: 'மழை வாய்ப்பால் ஒத்திவைக்கப்பட்டது.', wind: 'காற்று அதிகமாக இருப்பதால் ஒத்திவைக்கப்பட்டது.' }
  };
  var FARM_NO_MORE = {
    en: 'No more tasks right now.',
    hi: 'अभी और कोई काम नहीं है।',
    kn: 'ಸದ್ಯಕ್ಕೆ ಇನ್ನಷ್ಟು ಕೆಲಸಗಳಿಲ್ಲ.',
    ta: 'இப்போது வேறு வேலைகள் இல்லை.'
  };

  function isoToday() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  function parseDay(iso) {
    var parts = String(iso || '').split('-');
    if (parts.length !== 3) return null;
    var d = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return isNaN(d.getTime()) ? null : d;
  }

  function dayDiff(iso) {
    var d = parseDay(iso);
    if (!d) return 0;
    var now = new Date();
    now.setHours(0, 0, 0, 0);
    d.setHours(0, 0, 0, 0);
    return Math.round((d.getTime() - now.getTime()) / 86400000);
  }

  function shortDate(iso) {
    var d = parseDay(iso);
    if (!d) return iso || '';
    try {
      return d.toLocaleDateString(LOCALES[state.lang] || 'en-IN', { day: 'numeric', month: 'short' });
    } catch (e) { return iso; }
  }

  function whenLabel(iso) {
    var diff = dayDiff(iso);
    if (diff === 0) return t('farmToday');
    if (diff === 1) return t('farmTomorrow');
    if (diff > 14) return shortDate(iso);
    if (diff > 1) return t('farmInDays').replace('{n}', diff) + ' · ' + shortDate(iso);
    return t('farmOverdue').replace('{n}', Math.abs(diff));
  }

  function farmCropName() {
    var plot = farmData && farmData.plot;
    return (plot && (plot.crop_name || plot.crop)) || '';
  }

  function farmArea(plot) {
    var value = plot && plot.area_acres;
    if (value == null || value === '') return '';
    var n = Number(value);
    if (!isFinite(n)) return '';
    return t('farmAcres').replace('{n}', String(Math.round(n * 100) / 100));
  }

  function taskTitle(task) {
    var key = TASK_TITLE[task && task.kind] || 'farmPrepare';
    return t(key).replace('{crop}', farmCropName());
  }

  function taskNote(task) {
    var detail = String((task && task.detail) || '');
    var moved = FARM_MOVED[state.lang] || FARM_MOVED.en;
    if (/rain/i.test(detail) && !/no rain/i.test(detail)) return moved.rain;
    if (/wind/i.test(detail)) return moved.wind;
    var key = TASK_NOTE[task && task.kind];
    return key ? t(key) : detail;
  }

  function showFarmSetup(show) {
    if (els.farmSetup) els.farmSetup.hidden = !show;
    if (els.farmPlan) els.farmPlan.hidden = show;
  }

  function updateFarmBadges(data) {
    var n = (data && data.due_count) || 0;
    [els.farmBadge, els.farmBadgeMobile].forEach(function (badge) {
      if (!badge) return;
      if (n > 0) {
        badge.hidden = false;
        badge.textContent = n > 9 ? '9+' : String(n);
      } else {
        badge.hidden = true;
      }
    });
    if (n > 0) {
      var today = isoToday();
      if (safeGet('rm-farm-toast', '') !== today) {
        safeSet('rm-farm-toast', today);
        toast(t('farmBadgeToast').replace('{n}', n));
      }
    }
  }

  function renderFarmTask(task, step, total) {
    var stepText = total ? ' · ' + t('farmStep').replace('{n}', step).replace('{total}', total) : '';
    var note = taskNote(task);
    els.farmTask.innerHTML =
      '<div class="farm-task">' +
        '<div class="farm-task-top">' +
          '<div class="farm-task-icon">' + icon(TASK_ICONS[task.kind] || 'i-leaf') + '</div>' +
          '<div>' +
            '<div class="farm-task-when">' + esc(whenLabel(task.due_date)) + stepText + '</div>' +
            '<div class="farm-task-title">' + esc(taskTitle(task)) + '</div>' +
          '</div>' +
        '</div>' +
        '<p class="farm-task-note">' + esc(note) + '</p>' +
        '<div class="farm-task-actions">' +
          '<button class="farm-done-btn" type="button" data-farm-done="' + esc(task.id) + '">' +
            icon('i-check-circle') + '<span>' + esc(t('farmDone')) + '</span>' +
          '</button>' +
          '<button class="farm-later-btn" type="button" data-farm-later="' + esc(task.id) + '">' +
            icon('i-clock') + '<span>' + esc(t('farmLater')) + '</span>' +
          '</button>' +
          '<button class="farm-speak-btn" type="button" data-farm-speak="' + esc(task.id) + '" aria-label="' + esc(t('farmHear')) + '">' +
            icon('i-speaker') +
          '</button>' +
        '</div>' +
      '</div>';
  }

  function renderFarmUpcoming(tasks) {
    if (!els.farmUpcomingList) return;
    var items = tasks.slice(0, 3);
    els.farmUpcomingList.innerHTML = items.map(function (task) {
      return '<div class="farm-upcoming-item">' +
        icon(TASK_ICONS[task.kind] || 'i-leaf') +
        '<b>' + esc(taskTitle(task)) + '</b>' +
        '<span>' + esc(shortDate(task.due_date)) + '</span>' +
      '</div>';
    }).join('') || '<p class="farm-example">' + esc(FARM_NO_MORE[state.lang] || FARM_NO_MORE.en) + '</p>';
  }

  function renderFarm(data) {
    if (data) farmData = data;
    var plot = farmData && farmData.plot;
    updateFarmBadges(farmData);
    if (!plot) {
      showFarmSetup(true);
      return;
    }
    showFarmSetup(false);

    var meta = [];
    var area = farmArea(plot);
    if (area) meta.push(esc(area));
    if (plot.location) meta.push(esc(plot.location));
    var stage = plot.stage === 'growing' ? t('farmGrowing') : t('farmPlanning');
    els.farmPlot.innerHTML =
      '<div class="farm-plot-icon">' + icon('i-sprout') + '</div>' +
      '<div><h3>' + esc(plot.crop_name || plot.crop || '') + '</h3><p>' + meta.join(' · ') + '</p></div>' +
      '<div class="farm-plot-when">' + esc(stage) + '<br>' +
        esc((plot.stage === 'growing' ? t('farmSownOn') : t('farmPlannedSowing')).replace('{date}', shortDate(plot.sowing_date))) + '</div>';

    var tasks = farmData.tasks || [];
    var pending = tasks.filter(function (task) { return task.status === 'pending'; });
    var done = tasks.length - pending.length;
    var pct = tasks.length ? Math.round((done / tasks.length) * 100) : 0;
    els.farmProgressBar.style.width = pct + '%';
    els.farmProgressText.textContent = t('farmProgress').replace('{done}', done).replace('{total}', tasks.length);

    var due = farmData.due_count || 0;
    if (els.farmDue) els.farmDue.hidden = due === 0;
    if (els.farmDueText && due) {
      els.farmDueText.textContent = t('farmDueText').replace('{n}', due);
    }

    var next = farmData.next_task || pending[0] || null;
    if (next) {
      var index = 0;
      for (var i = 0; i < tasks.length; i++) {
        if (tasks[i].id === next.id) { index = i; break; }
      }
      renderFarmTask(next, index + 1, tasks.length);
    } else {
      els.farmTask.innerHTML =
        '<div class="farm-all-done">' +
          '<div class="farm-task-icon">' + icon('i-check-circle') + '</div>' +
          '<h3>' + esc(t('farmAllDone')) + '</h3>' +
          '<p>' + esc(t('farmAllDoneSub')) + '</p>' +
        '</div>';
    }

    renderFarmUpcoming(pending.filter(function (task) { return !next || task.id !== next.id; }));
  }

  /* ---------- Farm reminders ---------- */
  function notificationsSupported() {
    return typeof Notification !== 'undefined';
  }

  function ensureServiceWorker() {
    if (!('serviceWorker' in navigator)) return Promise.resolve(null);
    if (swRegistration) return Promise.resolve(swRegistration);
    return navigator.serviceWorker.register('/assets/sw.js')
      .then(function (reg) { swRegistration = reg; return reg; })
      .catch(function () { return null; });
  }

  function showFarmNotification(count, task) {
    var title = t('farmNotifyTitle');
    var body = t('farmNotifyBody').replace('{n}', count).replace('{task}', task || '');
    return ensureServiceWorker().then(function (reg) {
      if (reg && reg.showNotification) {
        return reg.showNotification(title, {
          body: body,
          tag: 'rm-farm',
          renotify: true,
          data: { url: '/' }
        });
      }
      if (notificationsSupported() && Notification.permission === 'granted') {
        try { new Notification(title, { body: body, tag: 'rm-farm' }); } catch (e) {}
      }
    });
  }

  function maybeNotifyFarm(data) {
    if (!data || !data.due_count) return;
    if (!notificationsSupported() || Notification.permission !== 'granted') return;
    var plotId = data.plot && data.plot.id ? data.plot.id : '';
    var stamp = isoToday() + ':' + plotId + ':' + data.due_count;
    if (safeGet('rm-farm-notified', '') === stamp) return;
    safeSet('rm-farm-notified', stamp);
    showFarmNotification(data.due_count, data.next_task ? taskTitle(data.next_task) : '');
  }

  function requestFarmReminders() {
    if (!notificationsSupported()) {
      toast(t('farmNotifyUnsupported'));
      return;
    }
    if (Notification.permission === 'denied') {
      toast(t('farmNotifyBlocked'));
      return;
    }
    var fire = function () {
      var data = farmData || {};
      showFarmNotification(data.due_count || 1, data.next_task ? taskTitle(data.next_task) : '');
      toast(t('farmNotifyOn'));
    };
    if (Notification.permission === 'granted') {
      fire();
      return;
    }
    Notification.requestPermission().then(function (permission) {
      if (permission === 'granted') fire();
      else toast(t('farmNotifyBlocked'));
    }).catch(function () { toast(t('farmNotifyBlocked')); });
  }

  /* ---------- Farm crop chat ---------- */
  var FARM_ASK = {
    water: 'farmAskWater', spray: 'farmAskSpray', sow: 'farmAskSow', farm: 'farmAskFarm'
  };

  function appendFarmChat(role, text) {
    if (!els.farmChatLog) return null;
    var bubble = document.createElement('div');
    bubble.className = 'farm-chat-msg farm-chat-' + role;
    bubble.textContent = text;
    els.farmChatLog.appendChild(bubble);
    while (els.farmChatLog.children.length > 8) {
      els.farmChatLog.removeChild(els.farmChatLog.firstChild);
    }
    els.farmChatLog.scrollTop = els.farmChatLog.scrollHeight;
    return bubble;
  }

  function askFarmCrop(question) {
    var text = (question || '').trim();
    if (!text || farmChatBusy) return;
    if (!state.backendOnline) {
      appendFarmChat('bot', t('farmChatError'));
      return;
    }
    farmChatBusy = true;
    appendFarmChat('user', text);
    var pending = appendFarmChat('bot', t('farmChatThinking'));
    if (pending) pending.classList.add('is-thinking');

    fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: text, lang: state.lang, farmer_id: state.farmerId, farm_context: true })
    })
      .then(function (res) {
        return res.json().then(function (data) { return { ok: res.ok, data: data }; });
      })
      .then(function (result) {
        var answer = result.data && result.data.text;
        if (!result.ok || !answer) throw new Error('farm chat failed');
        if (pending) {
          pending.classList.remove('is-thinking');
          pending.textContent = answer;
        }
        if (state.sound) speak(answer, state.lang, null);
      })
      .catch(function () {
        if (pending) {
          pending.classList.remove('is-thinking');
          pending.textContent = t('farmChatError');
        }
      })
      .then(function () { farmChatBusy = false; });
  }

  function loadFarm(silent) {
    if (!state.backendOnline || !state.farmerId) return Promise.resolve(null);
    var url = '/api/farm?farmer_id=' + encodeURIComponent(state.farmerId) + '&lang=' + encodeURIComponent(state.lang);
    return fetch(url)
      .then(function (res) {
        if (!res.ok) throw new Error('farm ' + res.status);
        return res.json();
      })
      .then(function (data) {
        if (data && data.ok !== false) {
          farmData = data;
          updateFarmBadges(data);
          maybeNotifyFarm(data);
          if (els.farmSheet && !els.farmSheet.hidden) renderFarm(data);
        }
        return data;
      })
      .catch(function () { return null; });
  }

  function setFarmSaving(on) {
    var btn = els.farmForm ? els.farmForm.querySelector('.farm-save') : null;
    if (btn) btn.disabled = on;
    if (els.farmInput) els.farmInput.disabled = on;
    if (els.farmMic) els.farmMic.disabled = on;
  }

  function submitFarmPlan(text) {
    var value = (text || '').trim();
    if (!value) { if (els.farmInput) els.farmInput.focus(); return; }
    if (farmBusy) return;
    farmBusy = true;
    setFarmSaving(true);
    if (els.farmStatus) els.farmStatus.textContent = t('farmSaving');

    fetch('/api/farm/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: value, lang: state.lang, farmer_id: state.farmerId })
    })
      .then(function (res) {
        return res.json().then(function (data) { return { ok: res.ok, data: data }; });
      })
      .then(function (result) {
        var data = result.data || {};
        if (!result.ok) throw new Error('farm plan failed');
        if (data.ok === false) {
          if (els.farmStatus) els.farmStatus.textContent = data.message || t('farmNoCrop');
          return;
        }
        if (els.farmInput) els.farmInput.value = '';
        if (els.farmStatus) els.farmStatus.textContent = '';
        if (els.farmChatLog) els.farmChatLog.innerHTML = '';
        renderFarm(data);
        toast(t('farmSaveCrop'));
        if (state.sound && data.summary) speak(data.summary, state.lang, null);
      })
      .catch(function () {
        if (els.farmStatus) els.farmStatus.textContent = t('farmError');
      })
      .then(function () {
        farmBusy = false;
        setFarmSaving(false);
      });
  }

  function completeFarmTask(id) {
    if (farmBusy) return;
    farmBusy = true;
    fetch('/api/farm/tasks/' + encodeURIComponent(id) + '/complete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ farmer_id: state.farmerId, lang: state.lang })
    })
      .then(function (res) {
        if (!res.ok) throw new Error('farm complete ' + res.status);
        return res.json();
      })
      .then(function (data) {
        renderFarm(data);
        toast(data.notice || data.summary || t('farmTaskDone'));
        if (state.sound && data.summary) speak(data.summary, state.lang, null);
      })
      .catch(function () { toast(t('farmError')); })
      .then(function () { farmBusy = false; });
  }

  function postponeFarmTask(id) {
    if (farmBusy) return;
    farmBusy = true;
    fetch('/api/farm/tasks/' + encodeURIComponent(id) + '/postpone', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ farmer_id: state.farmerId, lang: state.lang })
    })
      .then(function (res) {
        if (!res.ok) throw new Error('farm postpone ' + res.status);
        return res.json();
      })
      .then(function (data) {
        renderFarm(data);
        toast(data.summary || t('farmLater'));
        if (state.sound && data.summary) speak(data.summary, state.lang, null);
      })
      .catch(function () { toast(t('farmError')); })
      .then(function () { farmBusy = false; });
  }

  function speakFarmTask(id, btn) {
    var task = null;
    var tasks = (farmData && farmData.tasks) || [];
    for (var i = 0; i < tasks.length; i++) {
      if (String(tasks[i].id) === String(id)) { task = tasks[i]; break; }
    }
    if (!task) return;
    var text = t('farmTaskSpeech')
      .replace('{when}', whenLabel(task.due_date))
      .replace('{task}', taskTitle(task))
      .replace('{note}', taskNote(task));
    speak(text, state.lang, btn || null);
  }

  function setFarmListening(on) {
    farmListening = on;
    if (!els.farmMic) return;
    els.farmMic.classList.toggle('is-listening', on);
    var wrap = els.farmMic.parentElement;
    var label = wrap ? wrap.querySelector('.farm-mic-label') : null;
    var sub = wrap ? wrap.querySelector('.farm-mic-sub') : null;
    if (label) label.textContent = on ? t('farmListening') : t('farmSpeakPrompt');
    if (sub) sub.textContent = on ? '' : t('farmSpeakSub');
  }

  function stopFarmRecording(abort) {
    if (recognition) {
      try { recognition.abort(); } catch (e) {}
      recognition = null;
    }
    if (mediaRecorder && mediaRecorder.state === 'recording') {
      micAbort = !!abort;
      try { mediaRecorder.stop(); } catch (e) { cleanupRecorder(); setFarmListening(false); }
      return;
    }
    setFarmListening(false);
  }

  function startFarmRecording() {
    if (farmListening) { stopFarmRecording(); return; }
    if (!(state.backendOnline && navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder)) {
      toast(t('farmNeedVoice'));
      if (els.farmInput) els.farmInput.focus();
      return;
    }
    stopSpeaking();
    stopListening();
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
          var aborted = micAbort;
          cleanupRecorder();
          setFarmListening(false);
          if (aborted) return;
          if (!chunks.length) { toast(t('toastNoSpeech')); return; }
          transcribeBlob(new Blob(chunks, { type: recMime }), els.farmStatus, submitFarmPlan);
        };
        mediaRecorder.start();
        setFarmListening(true);
        if (SR) {
          try {
            recognition = new SR();
            recognition.lang = LOCALES[state.lang];
            recognition.interimResults = true;
            recognition.maxAlternatives = 1;
            recognition.onresult = function (event) {
              var interim = event.results && event.results[0] && event.results[0][0] && event.results[0][0].transcript ? event.results[0][0].transcript.trim() : '';
              if (interim && els.farmStatus) els.farmStatus.textContent = interim + '...';
            };
            recognition.onerror = function () {};
            recognition.onend = function () { recognition = null; };
            recognition.start();
          } catch (err) {}
        }
      })
      .catch(function () {
        cleanupRecorder();
        setFarmListening(false);
        toast(t('toastMicBlocked'));
      });
  }

  function openFarm() {
    stopListening();
    stopSpeaking();
    if (els.farmOverlay) els.farmOverlay.hidden = false;
    if (els.farmSheet) els.farmSheet.hidden = false;
    document.body.classList.add('farm-open');
    if (els.farmStatus) els.farmStatus.textContent = '';
    if (farmData) renderFarm(farmData);
    if (state.backendOnline) loadFarm(false);
    else if (!farmData) showFarmSetup(true);
    setTimeout(function () {
      if (farmData && farmData.plot) { if (els.farmClose) els.farmClose.focus(); }
      else if (els.farmMic) els.farmMic.focus();
    }, 60);
  }

  function closeFarm() {
    stopFarmRecording(true);
    if (els.farmOverlay) els.farmOverlay.hidden = true;
    if (els.farmSheet) els.farmSheet.hidden = true;
    document.body.classList.remove('farm-open');
  }

  function hydrateBackend() {
    return fetch('/api/health')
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
    state.farmerId = safeGet('rm-farmer-id', '');
    if (!state.farmerId) {
      state.farmerId = 'f_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 9);
      safeSet('rm-farmer-id', state.farmerId);
    }
    els.soundBtn.setAttribute('aria-pressed', String(state.sound));
    els.langSelect.value = state.lang;
    applyTheme(state.theme);
    applyI18n();
    hydrateBackend().then(function () {
      if (state.backendOnline) loadFarm(true);
    });
    ensureServiceWorker();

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

    els.composerMic.addEventListener('click', startListening);
    $('#newChat').addEventListener('click', resetConversation);
    if (els.newChatMobile) els.newChatMobile.addEventListener('click', resetConversation);

    if (els.farmBtn) els.farmBtn.addEventListener('click', openFarm);
    if (els.farmBtnMobile) els.farmBtnMobile.addEventListener('click', openFarm);
    if (els.farmClose) els.farmClose.addEventListener('click', closeFarm);
    if (els.farmOverlay) els.farmOverlay.addEventListener('click', closeFarm);
    if (els.farmMic) els.farmMic.addEventListener('click', startFarmRecording);
    if (els.farmRemind) els.farmRemind.addEventListener('click', requestFarmReminders);
    if (els.farmChatForm) {
      els.farmChatForm.addEventListener('submit', function (e) {
        e.preventDefault();
        var question = els.farmChatInput ? els.farmChatInput.value : '';
        if (els.farmChatInput) els.farmChatInput.value = '';
        askFarmCrop(question);
      });
    }
    if (els.farmChange) {
      els.farmChange.addEventListener('click', function () {
        showFarmSetup(true);
        if (els.farmStatus) els.farmStatus.textContent = '';
        if (els.farmInput) els.farmInput.focus();
      });
    }
    if (els.farmForm) {
      els.farmForm.addEventListener('submit', function (e) {
        e.preventDefault();
        submitFarmPlan(els.farmInput ? els.farmInput.value : '');
      });
    }

    els.composer.addEventListener('submit', function (e) {
      e.preventDefault();
      var value = els.input.value.trim();
      if (!value) { els.input.focus(); return; }
      els.input.value = '';
      ask(value, null, 'text');
    });

    document.addEventListener('click', function (e) {
      var farmChip = e.target.closest('[data-farm-q]');
      if (farmChip) {
        e.preventDefault();
        var chipKey = farmChip.getAttribute('data-farm-q');
        askFarmCrop(t(FARM_ASK[chipKey] || 'farmAskFarm'));
        return;
      }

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

      var farmDone = e.target.closest('[data-farm-done]');
      if (farmDone) {
        e.preventDefault();
        completeFarmTask(farmDone.getAttribute('data-farm-done'));
        return;
      }

      var farmLater = e.target.closest('[data-farm-later]');
      if (farmLater) {
        e.preventDefault();
        postponeFarmTask(farmLater.getAttribute('data-farm-later'));
        return;
      }

      var farmSpeak = e.target.closest('[data-farm-speak]');
      if (farmSpeak) {
        e.preventDefault();
        if (state.speakingBtn === farmSpeak) { stopSpeaking(); return; }
        speakFarmTask(farmSpeak.getAttribute('data-farm-speak'), farmSpeak);
        return;
      }

      var copyBtn = e.target.closest('[data-copy]');
      if (copyBtn) {
        var card = copyBtn.closest('.msg-bot');
        var answer = card ? card.querySelector('.answer') : null;
        if (answer) copyText(answer.textContent, copyBtn);
      }

      var pauseBtn = e.target.closest('[data-pause]');
      if (pauseBtn) {
        stopProcessing();
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (els.farmSheet && !els.farmSheet.hidden) {
          closeFarm();
        } else if (state.isProcessing) {
          stopProcessing();
        } else {
          stopListening();
          stopSpeaking();
        }
      }
    });

    window.addEventListener('pagehide', function () {
      stopListening();
      stopFarmRecording(true);
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    });

    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible' && state.backendOnline) loadFarm(true);
    });

    if ('speechSynthesis' in window) {
      window.speechSynthesis.onvoiceschanged = function () {};
    }

    setListening(false);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
