/* Global multilingual dictionary for My Farm (en, hi, kn, ta). */
(function () {
  'use strict';

  var FARM_I18N = {
    en: {
      kicker: 'My Farm · ನನ್ನ ಹೊಲ', title: 'My Farm',
      subtitle: 'Simple crop tracking, live weather, AI advice, and voice alerts.',
      voiceRegister: 'Voice Add Crop', addCrop: 'Add Crop',
      cropsKicker: 'My Fields', cropsHeading: 'My Crops',
      weatherKicker: 'Open-Meteo', weatherHeading: 'Weather', changeLocation: 'Location',
      aiKicker: 'AI Advice', aiHeading: 'Crop Advice', getAdvice: 'Refresh Advice',
      notifKicker: 'Voice Alerts', notifTitle: 'Important Alerts', notifHistory: 'Alert history',
      noCrops: 'No crops added yet. Tap "Add Crop" or "Voice Add Crop" above.',
      noWeather: 'Add a crop with a farm location to see live weather.',
      noAdvice: 'Select a crop to get AI advice.',
      noNotifs: 'No alerts right now.',
      daysAfterSowing: '{days} days since sowing', sownOn: 'Sown: {date}',
      reportIssue: 'Report Issue', archiveCrop: 'Archive',
      playAlert: 'Read Aloud', markRead: 'Mark as read', markDone: 'Completed',
      saveCrop: 'Confirm & Save', useMyLocation: 'Use My Location',
      speakBtn: 'Tap to Speak', stopBtn: 'Stop', nextBtn: 'Next', backBtn: 'Back',
      liveAi: 'Live Gemini AI', fallbackAi: 'Verified Fallback (AI unavailable)',
      notifDropdownTitle: 'Notifications', markAllRead: 'Mark all read',
      remindLater: 'Remind me later', dismiss: 'Dismiss', details: 'Details',
      popupTitle: 'Important Farm Alert', highPriority: 'High',
      q1Crop: 'Question 1 of 4: Which crop did you plant?',
      q2Area: 'Question 2 of 4: How much land have you used for this crop? (e.g. 1 acre, 30 guntas, 0.5 hectare)',
      q3Date: 'Question 3 of 4: On which date did you plant this crop? (e.g. today, yesterday, or YYYY-MM-DD)',
      q4Location: 'Question 4 of 4: Where is your farm located?',
      confirmSummary: 'Please confirm your crop details before saving:',
      whatDo: 'What to do', whyNow: 'Why now', howDo: 'How', whenDo: 'When', avoidDo: 'Avoid',
      voiceFailed: 'Voice recognition failed. Please type your answer below.',
      obsAsk: "What did you notice?",
      obsKindYellowLeaves: "Yellow leaves",
      obsKindPest: "Pest / insects",
      obsKindDisease: "Disease / spots",
      obsKindSoilMoisture: "Soil dry / wet",
      obsKindDamage: "Crop damage",
      obsDetails: "Details (optional)",
      obsSaveAdvice: "Save & Update Advice",
      obsPlaceholder: "Describe what you see..."
    },
    hi: {
      kicker: 'मेरा खेत', title: 'मेरा खेत',
      subtitle: 'आसान फसल ट्रैकिंग, ताज़ा मौसम, AI सलाह और आवाज़ अलर्ट।',
      voiceRegister: 'आवाज़ से जोड़ें', addCrop: 'फसल जोड़ें',
      cropsKicker: 'मेरे खेत', cropsHeading: 'मेरी फसलें',
      weatherKicker: 'Open-Meteo', weatherHeading: 'मौसम', changeLocation: 'स्थान बदलें',
      aiKicker: 'AI सलाह', aiHeading: 'फसल सलाह', getAdvice: 'सलाह ताज़ा करें',
      notifKicker: 'आवाज़ अलर्ट', notifTitle: 'जरूरी अलर्ट', notifHistory: 'अलर्ट इतिहास',
      noCrops: 'अभी कोई फसल नहीं जुड़ी है। ऊपर "फसल जोड़ें" या "आवाज़ से जोड़ें" दबाएँ।',
      noWeather: 'ताज़ा मौसम देखने के लिए स्थान के साथ फसल जोड़ें।',
      noAdvice: 'AI सलाह देखने के लिए कोई फसल चुनें।',
      noNotifs: 'अभी कोई अलर्ट नहीं है।',
      daysAfterSowing: 'बुवाई के {days} दिन', sownOn: 'बुवाई: {date}',
      reportIssue: 'समस्या लिखें', archiveCrop: 'हटाएँ',
      playAlert: 'सुनें', markRead: 'पढ़ा हुआ चिह्नित करें', markDone: 'पूर्ण',
      saveCrop: 'पुष्टि करें और सहेजें', useMyLocation: 'मेरा स्थान उपयोग करें',
      speakBtn: 'बोलें', stopBtn: 'रोकें', nextBtn: 'आगे', backBtn: 'पीछे',
      liveAi: 'लाइव Gemini AI', fallbackAi: 'सत्यापित सलाह (AI अनुपलब्ध)',
      notifDropdownTitle: 'सूचनाएँ', markAllRead: 'सभी पढ़ा हुआ चिह्नित करें',
      remindLater: 'बाद में याद दिलाएँ', dismiss: 'हटाएँ', details: 'विवरण',
      popupTitle: 'महत्वपूर्ण खेत अलर्ट', highPriority: 'जरूरी',
      q1Crop: 'प्रश्न 1 / 4: आपने कौन सी फसल बोई है?',
      q2Area: 'प्रश्न 2 / 4: आपने इस फसल के लिए कितनी ज़मीन उपयोग की है? (जैसे 1 एकड़, 30 गुंटा)',
      q3Date: 'प्रश्न 3 / 4: आपने यह फसल किस तारीख को बोई? (जैसे आज, कल, या YYYY-MM-DD)',
      q4Location: 'प्रश्न 4 / 4: आपका खेत कहाँ स्थित है?',
      confirmSummary: 'सहेजने से पहले अपनी फसल का विवरण पुष्टि करें:',
      whatDo: 'क्या करें', whyNow: 'अभी क्यों', howDo: 'कैसे करें', whenDo: 'कब करें', avoidDo: 'क्या न करें',
      voiceFailed: 'आवाज़ पहचान विफल रही। कृपया नीचे लिखें।',
      obsAsk: "आपने क्या देखा?",
      obsKindYellowLeaves: "पत्तियों के पीले पड़ गए",
      obsKindPest: "कीट / कीटाणु",
      obsKindDisease: "रोग / धब्बा",
      obsKindSoilMoisture: "मिट्टी सूखी / नमी ज्यादा",
      obsKindDamage: "फसल को नुकसान",
      obsDetails: "विवरण (वैकल्पिक)",
      obsSaveAdvice: "जानकारी अपडेट करें",
      obsPlaceholder: "आप क्या देखते हैं?"
    },
    kn: {
      kicker: 'ನನ್ನ ಹೊಲ', title: 'ನನ್ನ ಹೊಲ',
      subtitle: 'ಸರಳ ಬೆಳೆ ಮಾಹಿತಿ, ತಾಜಾ ಹವಾಮಾನ, AI ಸಲಹೆ ಮತ್ತು ಧ್ವನಿ ಎಚ್ಚರಿಕೆಗಳು.',
      voiceRegister: 'ಧ್ವನಿ ಮೂಲಕ ಸೇರಿಸಿ', addCrop: 'ಬೆಳೆ ಸೇರಿಸಿ',
      cropsKicker: 'ನನ್ನ ಹೊಲಗಳು', cropsHeading: 'ನನ್ನ ಬೆಳೆಗಳು',
      weatherKicker: 'Open-Meteo', weatherHeading: 'ಹವಾಮಾನ', changeLocation: 'ಸ್ಥಳ ಬದಲಿಸಿ',
      aiKicker: 'AI ಸಲಹೆ', aiHeading: 'ಬೆಳೆ ಸಲಹೆ', getAdvice: 'ಸಲಹೆ ನವೀಕರಿಸಿ',
      notifKicker: 'ಧ್ವನಿ ಎಚ್ಚರಿಕೆ', notifTitle: 'ಮುಖ್ಯ ಎಚ್ಚರಿಕೆಗಳು', notifHistory: 'ಎಚ್ಚರಿಕೆ ಇತಿಹಾಸ',
      noCrops: 'ಇನ್ನೂ ಯಾವುದೇ ಬೆಳೆ ಸೇರಿಸಿಲ್ಲ. ಮೇಲಿನ "ಬೆಳೆ ಸೇರಿಸಿ" ಒತ್ತಿರಿ.',
      noWeather: 'ತಾಜಾ ಹವಾಮಾನ ನೋಡಲು ಸ್ಥಳದೊಂದಿಗೆ ಬೆಳೆ ಸೇರಿಸಿ.',
      noAdvice: 'AI ಸಲಹೆ ಪಡೆಯಲು ಬೆಳೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ.',
      noNotifs: 'ಈಗ ಯಾವುದೇ ಎಚ್ಚರಿಕೆ ಇಲ್ಲ.',
      daysAfterSowing: 'ಬಿತ್ತನೆಯ {days} ದಿನಗಳು', sownOn: 'ಬಿತ್ತನೆ: {date}',
      reportIssue: 'ಸಮಸ್ಯೆ ತಿಳಿಸಿ', archiveCrop: 'ತೆಗೆದುಹಾಕಿ',
      playAlert: 'ಕೇಳಿ', markRead: 'ಓದಿದೆ ಎಂದು ಗುರುತಿಸಿ', markDone: 'ಮುಗಿದಿದೆ',
      saveCrop: 'ದೃಢೀಕರಿಸಿ ಮತ್ತು ಉಳಿಸಿ', useMyLocation: 'ನನ್ನ ಸ್ಥಳ ಬಳಸಿ',
      speakBtn: 'ಮಾತನಾಡಿ', stopBtn: 'ನಿಲ್ಲಿಸಿ', nextBtn: 'ಮುಂದೆ', backBtn: 'ಹಿಂದೆ',
      liveAi: 'ಲೈವ್ Gemini AI', fallbackAi: 'ಪರಿಶೀಲಿತ ಸಲಹೆ (AI ಲಭ್ಯವಿಲ್ಲ)',
      notifDropdownTitle: 'ಅಧಿಸೂಚನೆಗಳು', markAllRead: 'ಎಲ್ಲವನ್ನೂ ಓದಿದೆ ಎಂದು ಗುರುತಿಸಿ',
      remindLater: 'ನಂತರ ನೆನಪಿಸಿ', dismiss: 'ವಜಾಗೊಳಿಸಿ', details: 'ವಿವರಗಳು',
      popupTitle: 'ಪ್ರಮುಖ ಹೊಲ ಎಚ್ಚರಿಕೆ', highPriority: 'ಮುಖ್ಯ',
      q1Crop: 'ಪ್ರಶ್ನೆ 1 / 4: ನೀವು ಯಾವ ಬೆಳೆ ಬೆಳೆದಿದ್ದೀರಿ?',
      q2Area: 'ಪ್ರಶ್ನೆ 2 / 4: ಈ ಬೆಳೆಗೆ ಎಷ್ಟು ಭೂಮಿ ಬಳಸಿದ್ದೀರಿ? (ಉದಾ: 1 ಎಕರೆ, 30 ಗುಂಟೆ)',
      q3Date: 'ಪ್ರಶ್ನೆ 3 / 4: ನೀವು ಈ ಬೆಳೆಯನ್ನು ಯಾವ ದಿನಾಂಕದಂದು ನೆಟ್ಟಿದ್ದೀರಿ? (ಉದಾ: ಇಂದು, ನಿನ್ನೆ, ಅಥವಾ YYYY-MM-DD)',
      q4Location: 'ಪ್ರಶ್ನೆ 4 / 4: ನಿಮ್ಮ ಹೊಲ ಎಲ್ಲಿದೆ?',
      confirmSummary: 'ಉಳಿಸುವ ಮೊದಲು ನಿಮ್ಮ ಬೆಳೆ ವಿವರಗಳನ್ನು ದೃಢೀಕರಿಸಿ:',
      whatDo: 'ಏನು ಮಾಡಬೇಕು', whyNow: 'ಈಗ ಏಕೆ', howDo: 'ಹೇಗೆ', whenDo: 'ಯಾವಾಗ', avoidDo: 'ಏನನ್ನು ತಪ್ಪಿಸಬೇಕು',
      voiceFailed: 'ಧ್ವನಿ ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.',
      obsAsk: "ನೀವು ಏನನ್ನು ನೋಡುತ್ತಿದ್ದೀರಿ?",
      obsKindYellowLeaves: "ಹಣ್ಣುಗಳ ಹಳುಪಾಗುವುದು",
      obsKindPest: "ಕೀಟ / ಸೀಳು",
      obsKindDisease: "ರೋಗ / ಬೀಜ",
      obsKindSoilMoisture: "ಮಣ್ಣು ಒಣಗುವುದು / ತೇವಾಂಶ",
      obsKindDamage: "ಬೆಳೆ ಹಾನಿ",
      obsDetails: "ವಿವರಗಳು (ಐಚ್ಛಿಕ)",
      obsSaveAdvice: "ಸುಧಾರಣೆಯನ್ನು ಮಾಡಿ",
      obsPlaceholder: "ನೀವು ಏನನ್ನು ನೋಡುತ್ತಿದ್ದೀರಿ?"
    },
    ta: {
      kicker: 'என் பண்ணை', title: 'என் பண்ணை',
      subtitle: 'எளிய பயிர் கண்காணிப்பு, நேரடி வானிலை, AI ஆலோசனை மற்றும் குரல் எச்சரிக்கைகள்.',
      voiceRegister: 'குரல் மூலம் சேர்', addCrop: 'பயிர் சேர்',
      cropsKicker: 'என் நிலங்கள்', cropsHeading: 'என் பயிர்கள்',
      weatherKicker: 'Open-Meteo', weatherHeading: 'வானிலை', changeLocation: 'இடம் மாற்று',
      aiKicker: 'AI ஆலோசனை', aiHeading: 'பயிர் ஆலோசனை', getAdvice: 'ஆலோசனை புதுப்பி',
      notifKicker: 'குரல் எச்சரிக்கை', notifTitle: 'முக்கிய எச்சரிக்கைகள்', notifHistory: 'எச்சரிக்கை வரலாறு',
      noCrops: 'இன்னும் பயிர் சேர்க்கவில்லை. மேலே "பயிர் சேர்" என்பதை அழுத்தவும்.',
      noWeather: 'நேரடி வானிலையைப் பார்க்க இடத்துடன் பயிர் சேர்க்கவும்.',
      noAdvice: 'AI ஆலோசனை பெற பயிரைத் தேர்ந்தெடுக்கவும்.',
      noNotifs: 'இப்போது எச்சரிக்கைகள் இல்லை.',
      daysAfterSowing: 'விதைத்த {days} நாட்கள்', sownOn: 'விதைப்பு: {date}',
      reportIssue: 'பிரச்சினை தெரிவி', archiveCrop: 'அகற்று',
      playAlert: 'கேள்', markRead: 'படித்ததாக குறி', markDone: 'முடிந்தது',
      saveCrop: 'உறுதிப்படுத்தி சேமி', useMyLocation: 'என் இடத்தைப் பயன்படுத்து',
      speakBtn: 'பேசுங்கள்', stopBtn: 'நிறுத்து', nextBtn: 'அடுத்து', backBtn: 'பின்',
      liveAi: 'நேரடி Gemini AI', fallbackAi: 'சரிபார்க்கப்பட்ட ஆலோசனை',
      notifDropdownTitle: 'அறிவிப்புகள்', markAllRead: 'அனைத்தையும் படித்ததாக குறி',
      remindLater: 'பின்னர் நினைவூட்டு', dismiss: 'நீக்கு', details: 'விவரம்',
      popupTitle: 'முக்கிய பண்ணை எச்சரிக்கை', highPriority: 'முக்கியம்',
      q1Crop: 'கேள்வி 1 / 4: நீங்கள் எந்தப் பயிர் நட்டீர்கள்?',
      q2Area: 'கேள்வி 2 / 4: இந்தப் பயிருக்கு எவ்வளவு நிலம் பயன்படுத்தினீர்கள்?',
      q3Date: 'கேள்வி 3 / 4: இந்தப் பயிரை எந்தத் தேதியில் நட்டீர்கள்? (எ.கா: இன்று, நேற்று, YYYY-MM-DD)',
      q4Location: 'கேள்வி 4 / 4: உங்கள் பண்ணை எங்கே உள்ளது?',
      confirmSummary: 'சேமிக்கும் முன் உங்கள் பயிர் விவரங்களை உறுதிப்படுத்தவும்:',
      whatDo: 'என்ன செய்ய வேண்டும்', whyNow: 'இப்போது ஏன்', howDo: 'எப்படி', whenDo: 'எப்போது', avoidDo: 'தவிர்க்கவும்',
      voiceFailed: 'குரல் அடையாளம் தோல்வியடைந்தது. கீழே தட்டச்சு செய்யவும்.',
      obsAsk: "நீங்கள் என்னவை காண்கிறீர்கள்?",
      obsKindYellowLeaves: "இலைகள் மஞ்சளாகும்",
      obsKindPest: "பூச்சி / பூச்சித்",
      obsKindDisease: "நோய் / புள்ளி",
      obsKindSoilMoisture: "மண் வறண்டுள்ளது / ஈரமாகும்",
      obsKindDamage: "பயிர் சேதம்",
      obsDetails: "விவரம் (விருப்பம்)",
      obsSaveAdvice: "சரிசெய் புதுப்பி",
      obsPlaceholder: "நீங்கள் என்னவை காண்கிறீர்கள்?"
    }
  };

  var CROPS = {
    tomato: { en: 'Tomato', hi: 'टमाटर', kn: 'ಟೊಮೆಟೊ', ta: 'தக்காளி' },
    ragi: { en: 'Ragi', hi: 'रागी', kn: 'ರಾಗಿ', ta: 'கேழ்வரகு' },
    onion: { en: 'Onion', hi: 'प्याज', kn: 'ಈರುಳ್ಳಿ', ta: 'வெங்காயம்' },
    paddy: { en: 'Paddy', hi: 'धान', kn: 'ಭತ್ತ', ta: 'நெல்' },
    maize: { en: 'Maize', hi: 'मक्का', kn: 'ಮೆಕ್ಕೆಜೋಳ', ta: 'மக்காச்சೋளம்' },
    groundnut: { en: 'Groundnut', hi: 'मूंगफली', kn: 'ಶೇಂಗಾ', ta: 'நிலக்கடலை' },
    chilli: { en: 'Chilli', hi: 'मिर्च', kn: 'ಮೆಣಸಿನಕಾಯಿ', ta: 'மிளகாய்' }
  };

  var STAGES = {
    land_preparation: { en: 'Land preparation', hi: 'खेत की तैयारी', kn: 'ಭೂಮಿ ಸಿದ್ಧತೆ', ta: 'நிலம் தயாரிப்பு' },
    sowing: { en: 'Sowing', hi: 'बुवाई', kn: 'ಬಿತ್ತನೆ', ta: 'விதைப்பு' },
    germination: { en: 'Germination', hi: 'अंकुरण', kn: 'ಮೊಳಕೆಯೊಡೆಯುವಿಕೆ', ta: 'முளைப்பு' },
    seedling_establishment: { en: 'Seedling establishment', hi: 'रोपाई / पौध', kn: 'ಸಸಿ ಹಂತ', ta: 'நாற்று நிலை' },
    vegetative_growth: { en: 'Vegetative growth', hi: 'वानस्पतिक वृद्धि', kn: 'ಸಸ್ಯ ಬೆಳವಣಿಗೆ', ta: 'தாவர வளர்ச்சி' },
    flowering: { en: 'Flowering', hi: 'फूल आना', kn: 'ಹೂಬಿಡುವ ಹಂತ', ta: 'பூக்கும் நிலை' },
    fruiting: { en: 'Fruiting', hi: 'फल बनना', kn: 'ಕಾಯಿ / ಹಣ್ಣು ಹಂತ', ta: 'காய்க்கும் நிலை' },
    maturity: { en: 'Maturity', hi: 'पकना', kn: 'ಪಕ್ವತೆ', ta: 'முதிர்ச்சி' },
    harvesting: { en: 'Harvesting', hi: 'कटाई', kn: 'ಕೊಯ್ಲು', ta: 'அறுவடை' },
    post_harvest: { en: 'Post-harvest', hi: 'कटाई के बाद', kn: 'ಕೊಯ್ಲು ನಂತರ', ta: 'அறுவடைக்குப் பின்' }
  };

  var UNITS = {
    acres: { en: 'acres', hi: 'एकड़', kn: 'ಎಕರೆ', ta: 'ஏக்கர்' },
    hectares: { en: 'hectares', hi: 'हेक्टेयर', kn: 'ಹೆಕ್ಟೇರ್', ta: 'ஹெக்டேர்' },
    guntas: { en: 'guntas', hi: 'गुंटा', kn: 'ಗುಂಟೆ', ta: 'குண்டா' }
  };

  window.RMFarmI18n = {
    t: function (lang, key, vars) {
      var table = FARM_I18N[lang] || FARM_I18N.en;
      var str = table[key] || FARM_I18N.en[key] || key;
      if (vars) {
        Object.keys(vars).forEach(function (k) {
          str = str.replace(new RegExp('\\{' + k + '\\}', 'g'), vars[k] == null ? '' : String(vars[k]));
        });
      }
      return str;
    },
    cropLabel: function (lang, keyOrName) {
      var k = String(keyOrName || '').toLowerCase().trim();
      return (CROPS[k] && (CROPS[k][lang] || CROPS[k].en)) || keyOrName;
    },
    stageLabel: function (lang, stageKey, fallback) {
      var k = String(stageKey || '').toLowerCase().trim();
      return (STAGES[k] && (STAGES[k][lang] || STAGES[k].en)) || fallback || stageKey;
    },
    unitLabel: function (lang, unitKey) {
      var k = String(unitKey || 'acres').toLowerCase().trim();
      return (UNITS[k] && (UNITS[k][lang] || UNITS[k].en)) || unitKey;
    }
  };
})();
