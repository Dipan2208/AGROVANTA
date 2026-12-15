import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, ArrowLeft, CheckCheck, ImagePlus, Languages, LoaderCircle, Mic, Plus, Send, Sprout, Square } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { supportedLanguages, useLanguage } from '../context/LanguageContext'
import BrandLogo from '../components/common/BrandLogo'
import { askAgrovanta, checkChatStatus, predictPlantImage, translateAgrovanta } from '../services/api'

const suggestedQuestions = [
  'What is crop rotation, and why is it important?',
  'What is the difference between Kharif and Rabi crops?',
  'Why do plants need sunlight?',
]
const MAX_QUESTION_LENGTH = 800
const contextFieldLabels = {
  crop: 'crop',
  state: 'state',
  district: 'district',
  season: 'season or month',
}
const localizedChat = {
  en: {
    subtitle: 'Agricultural AI Assistant',
    newChat: 'New chat',
    connecting: 'Connecting',
    ready: 'Assistant configured',
    setup: 'Setup required',
    offline: 'Offline',
    welcome: 'How can I help with your farming question?',
    welcomeNote: 'Ask in your own words. Replies follow the selected language; important farm decisions should be checked with a qualified agricultural expert.',
    prompts: suggestedQuestions,
    replyLanguage: 'Reply language',
    placeholder: 'Type a message',
    safety: 'Educational information only · verify farm-specific decisions with an expert',
    retry: 'Try again',
    sources: 'Sources',
    safetyNotice: 'Safety notice',
    serviceNotice: 'Service notice',
    historical: 'Historical context · unverified',
    newChatLabel: 'Start a new conversation',
    sendLabel: 'Send message',
    waitingLabel: 'Waiting for AGROVANTA',
    today: 'TODAY',
    capacity: 'The AI response service is at capacity right now. Your question is kept—please try again shortly.',
    disconnected: 'Could not reach the backend. Check that it is running, then reload this page.',
    notConfigured: 'The backend is connected, but the AI assistant is not configured.',
    back: 'Back',
    addPhoto: 'Analyze a plant photo',
    photoMessage: 'Plant photo submitted for screening',
    imageCandidates: 'Image model candidate labels',
    imageScore: 'uncalibrated score',
    imageDisclaimer: 'These are unconfirmed classifier candidates, not a diagnosis. If you ask the assistant, it receives only the candidate label—not the photo—and can give general information, not image-based treatment advice.',
    imageEmpty: 'No candidate labels were returned.',
    imageFileType: 'Choose a JPEG, PNG, or BMP image.',
    imageTooLarge: 'Choose an image smaller than 10 MB.',
  },
  bn: {
    subtitle: 'কৃষি AI সহায়ক',
    newChat: 'নতুন চ্যাট',
    connecting: 'সংযোগ হচ্ছে',
    ready: 'সহায়ক কনফিগার করা হয়েছে',
    setup: 'সেটআপ প্রয়োজন',
    offline: 'অফলাইন',
    welcome: 'কৃষি বিষয়ে কীভাবে সাহায্য করতে পারি?',
    welcomeNote: 'আপনার নিজের ভাষায় প্রশ্ন করুন। নির্বাচিত ভাষায় উত্তর দেওয়া হবে। গুরুত্বপূর্ণ কৃষি সিদ্ধান্ত বিশেষজ্ঞের সঙ্গে যাচাই করুন।',
    prompts: ['ফসল পর্যায়ক্রম কী এবং কেন গুরুত্বপূর্ণ?', 'খরিফ ও রবি ফসলের পার্থক্য কী?', 'গাছের সূর্যালোক কেন প্রয়োজন?'],
    replyLanguage: 'উত্তরের ভাষা',
    placeholder: 'বার্তা লিখুন',
    safety: 'শুধু শিক্ষামূলক তথ্য · খামার-সংক্রান্ত সিদ্ধান্ত বিশেষজ্ঞের সঙ্গে যাচাই করুন',
    retry: 'আবার চেষ্টা করুন',
    sources: 'তথ্যসূত্র',
    safetyNotice: 'সতর্কতা',
    serviceNotice: 'পরিষেবা বিজ্ঞপ্তি',
    historical: 'ঐতিহাসিক তথ্য · যাচাইকৃত নয়',
    newChatLabel: 'নতুন কথোপকথন শুরু করুন',
    sendLabel: 'বার্তা পাঠান',
    waitingLabel: 'AGROVANTA-এর অপেক্ষায়',
    today: 'আজ',
    capacity: 'AI উত্তর পরিষেবা এখন ব্যস্ত। আপনার প্রশ্নটি রাখা হয়েছে—কিছুক্ষণ পর আবার চেষ্টা করুন।',
    disconnected: 'ব্যাকএন্ডে সংযোগ করা যায়নি। এটি চালু আছে কি না দেখুন, তারপর পৃষ্ঠা আবার লোড করুন।',
    notConfigured: 'ব্যাকএন্ড সংযুক্ত, কিন্তু AI সহায়ক সেটআপ করা নেই।',
    back: 'ফিরে যান',
    addPhoto: 'গাছের ছবি বিশ্লেষণ করুন',
    photoMessage: 'গাছের ছবি পরীক্ষার জন্য পাঠানো হয়েছে',
    imageCandidates: 'ছবি মডেলের সম্ভাব্য লেবেল',
    imageScore: 'অযাচাইকৃত স্কোর',
    imageDisclaimer: 'এগুলি নিশ্চিত রোগনির্ণয় নয়। সহায়ককে জিজ্ঞাসা করলে সে শুধু সম্ভাব্য লেবেলটি পায়, ছবিটি নয়; সে সাধারণ তথ্য দিতে পারে, ছবিভিত্তিক চিকিৎসার পরামর্শ নয়।',
    imageEmpty: 'কোনও সম্ভাব্য লেবেল ফেরত আসেনি।',
    imageFileType: 'JPEG, PNG বা BMP ছবি বেছে নিন।',
    imageTooLarge: '১০ MB-এর কম আকারের ছবি বেছে নিন।',
  },
  hi: {
    subtitle: 'कृषि AI सहायक',
    newChat: 'नई चैट',
    connecting: 'कनेक्ट हो रहा है',
    ready: 'सहायक कॉन्फ़िगर है',
    setup: 'सेटअप आवश्यक',
    offline: 'ऑफ़लाइन',
    welcome: 'खेती से जुड़े किस सवाल में मदद करूँ?',
    welcomeNote: 'अपनी भाषा में सवाल पूछें। जवाब चुनी गई भाषा में होगा। खेती के महत्वपूर्ण फैसले कृषि विशेषज्ञ से ज़रूर जाँचें।',
    prompts: ['फसल चक्र क्या है और यह क्यों ज़रूरी है?', 'खरीफ और रबी फसलों में क्या अंतर है?', 'पौधों को धूप क्यों चाहिए?'],
    replyLanguage: 'जवाब की भाषा',
    placeholder: 'संदेश लिखें',
    safety: 'केवल शैक्षिक जानकारी · खेती के फैसले विशेषज्ञ से जाँचें',
    retry: 'फिर से कोशिश करें',
    sources: 'स्रोत',
    safetyNotice: 'सुरक्षा सूचना',
    serviceNotice: 'सेवा सूचना',
    historical: 'ऐतिहासिक जानकारी · सत्यापित नहीं',
    newChatLabel: 'नई बातचीत शुरू करें',
    sendLabel: 'संदेश भेजें',
    waitingLabel: 'AGROVANTA के जवाब की प्रतीक्षा',
    today: 'आज',
    capacity: 'AI सेवा अभी व्यस्त है। आपका सवाल सुरक्षित है—कुछ देर बाद फिर कोशिश करें।',
    disconnected: 'बैकएंड से कनेक्ट नहीं हो पाया। उसके चलने की जाँच करें और पेज फिर से लोड करें।',
    notConfigured: 'बैकएंड जुड़ा है, लेकिन AI सहायक कॉन्फ़िगर नहीं है।',
    back: 'वापस',
    addPhoto: 'पौधे की तस्वीर जाँचें',
    photoMessage: 'पौधे की तस्वीर जाँच के लिए भेजी गई',
    imageCandidates: 'इमेज मॉडल के संभावित लेबल',
    imageScore: 'अप्रमाणित स्कोर',
    imageDisclaimer: 'ये अपुष्ट मॉडल परिणाम हैं, निदान नहीं। सहायक से पूछने पर उसे केवल संभावित लेबल मिलता है, तस्वीर नहीं; वह सामान्य जानकारी दे सकता है, तस्वीर के आधार पर उपचार की सलाह नहीं।',
    imageEmpty: 'कोई संभावित लेबल नहीं मिला।',
    imageFileType: 'JPEG, PNG या BMP तस्वीर चुनें।',
    imageTooLarge: '10 MB से छोटी तस्वीर चुनें।',
  },
  te: {
    subtitle: 'వ్యవసాయ AI సహాయకుడు',
    newChat: 'కొత్త చాట్',
    connecting: 'కనెక్ట్ అవుతోంది',
    ready: 'సహాయకుడు కాన్ఫిగర్ అయ్యారు',
    setup: 'సెటప్ అవసరం',
    offline: 'ఆఫ్‌లైన్',
    welcome: 'వ్యవసాయం గురించి మీకు ఏ ప్రశ్నలో సహాయం కావాలి?',
    welcomeNote: 'మీకు నచ్చిన భాషలో అడగండి. ఎంపిక చేసిన భాషలో సమాధానం వస్తుంది. ముఖ్యమైన వ్యవసాయ నిర్ణయాలను నిపుణుడితో నిర్ధారించండి.',
    prompts: ['పంట మార్పిడి అంటే ఏమిటి, అది ఎందుకు ముఖ్యం?', 'ఖరీఫ్, రబీ పంటల మధ్య తేడా ఏమిటి?', 'మొక్కలకు సూర్యకాంతి ఎందుకు అవసరం?'],
    replyLanguage: 'సమాధాన భాష',
    placeholder: 'సందేశం టైప్ చేయండి',
    safety: 'విద్యాపరమైన సమాచారం మాత్రమే · వ్యవసాయ నిర్ణయాలను నిపుణుడితో నిర్ధారించండి',
    retry: 'మళ్లీ ప్రయత్నించండి',
    sources: 'మూలాలు',
    safetyNotice: 'భద్రతా సూచన',
    serviceNotice: 'సేవా సమాచారం',
    historical: 'చారిత్రక సమాచారం · ధృవీకరించబడలేదు',
    newChatLabel: 'కొత్త సంభాషణ ప్రారంభించండి',
    sendLabel: 'సందేశం పంపండి',
    waitingLabel: 'AGROVANTA సమాధానం కోసం వేచి ఉంది',
    today: 'ఈరోజు',
    capacity: 'AI సమాధాన సేవ ప్రస్తుతం అందుబాటులో లేదు. మీ ప్రశ్న అలాగే ఉంది—కొద్దిసేపటి తర్వాత మళ్లీ ప్రయత్నించండి.',
    disconnected: 'బ్యాకెండ్‌కు కనెక్ట్ కాలేదు. అది నడుస్తోందో చూసి పేజీని మళ్లీ లోడ్ చేయండి.',
    notConfigured: 'బ్యాకెండ్ కనెక్ట్ అయింది, కానీ AI సహాయకుడు కాన్ఫిగర్ కాలేదు.',
    back: 'వెనక్కి',
    addPhoto: 'మొక్క ఫోటోను విశ్లేషించండి',
    photoMessage: 'మొక్క ఫోటో పరిశీలన కోసం పంపబడింది',
    imageCandidates: 'చిత్ర మోడల్ సూచించిన లేబుళ్లు',
    imageScore: 'ధృవీకరించని స్కోరు',
    imageDisclaimer: 'ఇవి నిర్ధారించని మోడల్ సూచనలు మాత్రమే, నిర్ధారణ కాదు. సహాయకుడిని అడిగితే చిత్రాన్ని కాకుండా సూచించిన లేబుల్‌ను మాత్రమే అందుకుంటాడు; సాధారణ సమాచారం ఇస్తాడు, చిత్రాధారిత చికిత్స సలహా కాదు.',
    imageEmpty: 'సూచించిన లేబుళ్లు అందలేదు.',
    imageFileType: 'JPEG, PNG లేదా BMP చిత్రాన్ని ఎంచుకోండి.',
    imageTooLarge: '10 MB కంటే చిన్న చిత్రాన్ని ఎంచుకోండి.',
  },
  ta: {
    subtitle: 'விவசாய AI உதவியாளர்',
    newChat: 'புதிய உரையாடல்',
    connecting: 'இணைக்கிறது',
    ready: 'உதவியாளர் அமைக்கப்பட்டுள்ளார்',
    setup: 'அமைப்பு தேவை',
    offline: 'இணைப்பு இல்லை',
    welcome: 'விவசாயக் கேள்வியில் நான் எப்படி உதவலாம்?',
    welcomeNote: 'உங்கள் மொழியில் கேளுங்கள். தேர்ந்தெடுத்த மொழியில் பதில் வரும். முக்கியமான விவசாய முடிவுகளை நிபுணரிடம் சரிபார்க்கவும்.',
    prompts: ['பயிர் சுழற்சி என்றால் என்ன, அது ஏன் முக்கியம்?', 'காரீஃப் மற்றும் ரபி பயிர்களின் வேறுபாடு என்ன?', 'தாவரங்களுக்கு சூரியஒளி ஏன் தேவை?'],
    replyLanguage: 'பதில் மொழி',
    placeholder: 'செய்தியை உள்ளிடவும்',
    safety: 'கல்வித் தகவல் மட்டும் · விவசாய முடிவுகளை நிபுணரிடம் சரிபார்க்கவும்',
    retry: 'மீண்டும் முயற்சிக்கவும்',
    sources: 'ஆதாரங்கள்',
    safetyNotice: 'பாதுகாப்பு அறிவிப்பு',
    serviceNotice: 'சேவை அறிவிப்பு',
    historical: 'வரலாற்றுத் தகவல் · சரிபார்க்கப்படவில்லை',
    newChatLabel: 'புதிய உரையாடலைத் தொடங்கவும்',
    sendLabel: 'செய்தியை அனுப்பவும்',
    waitingLabel: 'AGROVANTA பதிலுக்காக காத்திருக்கிறது',
    today: 'இன்று',
    capacity: 'AI பதில் சேவை இப்போது கிடைக்கவில்லை. உங்கள் கேள்வி பாதுகாக்கப்பட்டுள்ளது—சிறிது நேரம் கழித்து மீண்டும் முயற்சிக்கவும்.',
    disconnected: 'பின்புற சேவையகத்துடன் இணைக்க முடியவில்லை. அது இயங்குகிறதா எனச் சரிபார்த்து பக்கத்தை மீண்டும் ஏற்றவும்.',
    notConfigured: 'பின்புற சேவையகம் இணைக்கப்பட்டுள்ளது, ஆனால் AI உதவியாளர் அமைக்கப்படவில்லை.',
    back: 'பின்னால்',
    addPhoto: 'தாவரப் படத்தை ஆய்வு செய்யவும்',
    photoMessage: 'தாவரப் படம் ஆய்வுக்காக அனுப்பப்பட்டது',
    imageCandidates: 'பட மாதிரியின் சாத்தியமான குறிச்சொற்கள்',
    imageScore: 'உறுதிப்படுத்தப்படாத மதிப்பெண்',
    imageDisclaimer: 'இவை உறுதிப்படுத்தப்படாத மாதிரி முடிவுகள்; நோயறிதல் அல்ல. உதவியாளரிடம் கேட்டால் படத்தை அல்ல, சாத்தியமான குறிச்சொல்லை மட்டுமே பெறும்; பொதுவான தகவல் தரும், படத்தை வைத்து சிகிச்சை ஆலோசனை தராது.',
    imageEmpty: 'சாத்தியமான குறிச்சொற்கள் எதுவும் வரவில்லை.',
    imageFileType: 'JPEG, PNG அல்லது BMP படத்தைத் தேர்ந்தெடுக்கவும்.',
    imageTooLarge: '10 MB-க்கு குறைவான படத்தைத் தேர்ந்தெடுக்கவும்.',
  },
  pa: {
    subtitle: 'ਖੇਤੀਬਾੜੀ AI ਸਹਾਇਕ',
    newChat: 'ਨਵੀਂ ਗੱਲਬਾਤ',
    connecting: 'ਜੁੜ ਰਿਹਾ ਹੈ',
    ready: 'ਸਹਾਇਕ ਕੌਂਫਿਗਰ ਕੀਤਾ ਹੈ',
    setup: 'ਸੈੱਟਅੱਪ ਲੋੜੀਂਦਾ',
    offline: 'ਆਫ਼ਲਾਈਨ',
    welcome: 'ਖੇਤੀਬਾੜੀ ਦੇ ਕਿਹੜੇ ਸਵਾਲ ਵਿੱਚ ਮਦਦ ਕਰਾਂ?',
    welcomeNote: 'ਆਪਣੀ ਭਾਸ਼ਾ ਵਿੱਚ ਪੁੱਛੋ। ਜਵਾਬ ਚੁਣੀ ਭਾਸ਼ਾ ਵਿੱਚ ਮਿਲੇਗਾ। ਖੇਤੀ ਦੇ ਅਹਿਮ ਫ਼ੈਸਲੇ ਮਾਹਿਰ ਨਾਲ ਜਾਂਚੋ।',
    prompts: ['ਫ਼ਸਲ ਚੱਕਰ ਕੀ ਹੈ ਅਤੇ ਇਹ ਕਿਉਂ ਜ਼ਰੂਰੀ ਹੈ?', 'ਖਰੀਫ਼ ਅਤੇ ਹਾੜ੍ਹੀ ਦੀਆਂ ਫ਼ਸਲਾਂ ਵਿੱਚ ਕੀ ਫ਼ਰਕ ਹੈ?', 'ਪੌਦਿਆਂ ਨੂੰ ਧੁੱਪ ਦੀ ਲੋੜ ਕਿਉਂ ਹੈ?'],
    replyLanguage: 'ਜਵਾਬ ਦੀ ਭਾਸ਼ਾ',
    placeholder: 'ਸੁਨੇਹਾ ਲਿਖੋ',
    safety: 'ਸਿਰਫ਼ ਸਿੱਖਿਆ ਲਈ ਜਾਣਕਾਰੀ · ਖੇਤੀ ਦੇ ਫ਼ੈਸਲੇ ਮਾਹਿਰ ਨਾਲ ਜਾਂਚੋ',
    retry: 'ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ',
    sources: 'ਸਰੋਤ',
    safetyNotice: 'ਸੁਰੱਖਿਆ ਸੂਚਨਾ',
    serviceNotice: 'ਸੇਵਾ ਸੂਚਨਾ',
    historical: 'ਇਤਿਹਾਸਕ ਜਾਣਕਾਰੀ · ਤਸਦੀਕਸ਼ੁਦਾ ਨਹੀਂ',
    newChatLabel: 'ਨਵੀਂ ਗੱਲਬਾਤ ਸ਼ੁਰੂ ਕਰੋ',
    sendLabel: 'ਸੁਨੇਹਾ ਭੇਜੋ',
    waitingLabel: 'AGROVANTA ਦੇ ਜਵਾਬ ਦੀ ਉਡੀਕ',
    today: 'ਅੱਜ',
    capacity: 'AI ਜਵਾਬ ਸੇਵਾ ਇਸ ਵੇਲੇ ਵਿਅਸਤ ਹੈ। ਤੁਹਾਡਾ ਸਵਾਲ ਸੰਭਾਲਿਆ ਹੋਇਆ ਹੈ—ਥੋੜ੍ਹੀ ਦੇਰ ਬਾਅਦ ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ।',
    disconnected: 'ਬੈਕਐਂਡ ਨਾਲ ਜੁੜ ਨਹੀਂ ਸਕੇ। ਇਸ ਦੇ ਚੱਲਣ ਦੀ ਜਾਂਚ ਕਰੋ ਅਤੇ ਪੰਨਾ ਮੁੜ ਲੋਡ ਕਰੋ।',
    notConfigured: 'ਬੈਕਐਂਡ ਜੁੜਿਆ ਹੈ, ਪਰ AI ਸਹਾਇਕ ਕੌਂਫਿਗਰ ਨਹੀਂ ਹੈ।',
    back: 'ਵਾਪਸ',
    addPhoto: 'ਪੌਦੇ ਦੀ ਤਸਵੀਰ ਜਾਂਚੋ',
    photoMessage: 'ਪੌਦੇ ਦੀ ਤਸਵੀਰ ਜਾਂਚ ਲਈ ਭੇਜੀ ਗਈ',
    imageCandidates: 'ਚਿੱਤਰ ਮਾਡਲ ਦੇ ਸੰਭਾਵੀ ਲੇਬਲ',
    imageScore: 'ਅਣਪ੍ਰਮਾਣਿਤ ਸਕੋਰ',
    imageDisclaimer: 'ਇਹ ਅਣਪੁਸ਼ਟ ਨਤੀਜੇ ਹਨ, ਨਿਦਾਨ ਨਹੀਂ। ਸਹਾਇਕ ਨੂੰ ਪੁੱਛਣ ਤੇ ਉਸਨੂੰ ਤਸਵੀਰ ਨਹੀਂ, ਸਿਰਫ਼ ਸੰਭਾਵੀ ਲੇਬਲ ਮਿਲਦਾ ਹੈ; ਇਹ ਆਮ ਜਾਣਕਾਰੀ ਦੇ ਸਕਦਾ ਹੈ, ਤਸਵੀਰ ਦੇ ਆਧਾਰ ਤੇ ਇਲਾਜ ਦੀ ਸਲਾਹ ਨਹੀਂ।',
    imageEmpty: 'ਕੋਈ ਸੰਭਾਵੀ ਲੇਬਲ ਵਾਪਸ ਨਹੀਂ ਆਇਆ।',
    imageFileType: 'JPEG, PNG ਜਾਂ BMP ਤਸਵੀਰ ਚੁਣੋ।',
    imageTooLarge: '10 MB ਤੋਂ ਛੋਟੀ ਤਸਵੀਰ ਚੁਣੋ।',
  },
}
const localizedVoice = {
  en: {
    speak: 'Speak',
    stop: 'Stop recording',
    speechLanguage: 'Spoken language',
    translate: 'Translate draft',
    translating: 'Translating…',
    translated: 'Machine translation · please review before sending',
    restore: 'Restore original',
    imageAsk: 'Ask AGROVANTA about this candidate',
    transcriptTooLong: 'The transcript exceeds the message limit. Shorten it before sending.',
    translationTooLong: 'The translated draft exceeds the message limit. Shorten the original and try again.',
    unsupported: 'Voice input is not supported in this browser. You can type your question instead.',
    error: 'Voice input could not be started. Check microphone permission and try again.',
  },
  bn: {
    speak: 'কথা বলুন',
    stop: 'রেকর্ডিং বন্ধ করুন',
    speechLanguage: 'কথার ভাষা',
    translate: 'খসড়া অনুবাদ করুন',
    translating: 'অনুবাদ হচ্ছে…',
    translated: 'মেশিন অনুবাদ · পাঠানোর আগে দেখে নিন',
    restore: 'মূল লেখা ফিরিয়ে আনুন',
    imageAsk: 'এই সম্ভাব্য ফলটি সম্পর্কে AGROVANTA-কে জিজ্ঞাসা করুন',
    transcriptTooLong: 'লিখিত রূপটি বার্তার সীমা ছাড়িয়েছে। পাঠানোর আগে সংক্ষিপ্ত করুন।',
    translationTooLong: 'অনূদিত খসড়াটি বার্তার সীমা ছাড়িয়েছে। মূল লেখাটি সংক্ষিপ্ত করে আবার চেষ্টা করুন।',
    unsupported: 'এই ব্রাউজারে ভয়েস ইনপুট নেই। পরিবর্তে প্রশ্ন লিখুন।',
    error: 'ভয়েস ইনপুট শুরু করা যায়নি। মাইক্রোফোনের অনুমতি পরীক্ষা করে আবার চেষ্টা করুন।',
  },
  hi: {
    speak: 'बोलें',
    stop: 'रिकॉर्डिंग रोकें',
    speechLanguage: 'बोलने की भाषा',
    translate: 'ड्राफ़्ट अनुवाद करें',
    translating: 'अनुवाद हो रहा है…',
    translated: 'मशीन अनुवाद · भेजने से पहले जाँचें',
    restore: 'मूल पाठ वापस लें',
    imageAsk: 'इस संभावित परिणाम के बारे में AGROVANTA से पूछें',
    transcriptTooLong: 'लिखा हुआ संदेश सीमा से बड़ा है। भेजने से पहले छोटा करें।',
    translationTooLong: 'अनुवादित मसौदा सीमा से बड़ा है। मूल संदेश छोटा करके फिर कोशिश करें।',
    unsupported: 'इस ब्राउज़र में वॉइस इनपुट समर्थित नहीं है। सवाल टाइप करें।',
    error: 'वॉइस इनपुट शुरू नहीं हुआ। माइक्रोफ़ोन अनुमति जाँचकर फिर कोशिश करें।',
  },
  te: {
    speak: 'మాట్లాడండి',
    stop: 'రికార్డింగ్ ఆపండి',
    speechLanguage: 'మాట్లాడే భాష',
    translate: 'డ్రాఫ్ట్‌ను అనువదించండి',
    translating: 'అనువదిస్తోంది…',
    translated: 'యంత్ర అనువాదం · పంపే ముందు పరిశీలించండి',
    restore: 'అసలు వచనాన్ని తిరిగి పెట్టండి',
    imageAsk: 'ఈ సంభావ్య ఫలితం గురించి AGROVANTAను అడగండి',
    transcriptTooLong: 'వాయిస్ వచనం సందేశ పరిమితిని మించింది. పంపే ముందు తగ్గించండి.',
    translationTooLong: 'అనువదించిన డ్రాఫ్ట్ సందేశ పరిమితిని మించింది. అసలు వచనాన్ని తగ్గించి మళ్లీ ప్రయత్నించండి.',
    unsupported: 'ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్‌కు మద్దతు లేదు. ప్రశ్నను టైప్ చేయండి.',
    error: 'వాయిస్ ఇన్‌పుట్ ప్రారంభం కాలేదు. మైక్రోఫోన్ అనుమతిని చూసి మళ్లీ ప్రయత్నించండి.',
  },
  ta: {
    speak: 'பேசவும்',
    stop: 'பதிவை நிறுத்தவும்',
    speechLanguage: 'பேசும் மொழி',
    translate: 'வரைவை மொழிபெயர்க்கவும்',
    translating: 'மொழிபெயர்க்கிறது…',
    translated: 'இயந்திர மொழிபெயர்ப்பு · அனுப்பும் முன் சரிபார்க்கவும்',
    restore: 'அசல் உரையை மீட்டெடுக்கவும்',
    imageAsk: 'இந்த சாத்தியமான முடிவைப் பற்றி AGROVANTA-விடம் கேட்கவும்',
    transcriptTooLong: 'குரல் உரை செய்தி வரம்பை மீறுகிறது. அனுப்புவதற்கு முன் சுருக்கவும்.',
    translationTooLong: 'மொழிபெயர்க்கப்பட்ட வரைவு செய்தி வரம்பை மீறுகிறது. அசல் உரையைச் சுருக்கி மீண்டும் முயற்சிக்கவும்.',
    unsupported: 'இந்த உலாவியில் குரல் உள்ளீடு ஆதரிக்கப்படவில்லை. கேள்வியைத் தட்டச்சு செய்யவும்.',
    error: 'குரல் உள்ளீட்டைத் தொடங்க முடியவில்லை. மைக்ரோஃபோன் அனுமதியைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.',
  },
  pa: {
    speak: 'ਬੋਲੋ',
    stop: 'ਰਿਕਾਰਡਿੰਗ ਰੋਕੋ',
    speechLanguage: 'ਬੋਲਣ ਦੀ ਭਾਸ਼ਾ',
    translate: 'ਡਰਾਫ਼ਟ ਦਾ ਅਨੁਵਾਦ ਕਰੋ',
    translating: 'ਅਨੁਵਾਦ ਹੋ ਰਿਹਾ ਹੈ…',
    translated: 'ਮਸ਼ੀਨੀ ਅਨੁਵਾਦ · ਭੇਜਣ ਤੋਂ ਪਹਿਲਾਂ ਜਾਂਚੋ',
    restore: 'ਅਸਲ ਲਿਖਤ ਵਾਪਸ ਲਵੋ',
    imageAsk: 'ਇਸ ਸੰਭਾਵੀ ਨਤੀਜੇ ਬਾਰੇ AGROVANTA ਨੂੰ ਪੁੱਛੋ',
    transcriptTooLong: 'ਬੋਲੀ ਲਿਖਤ ਸੁਨੇਹੇ ਦੀ ਹੱਦ ਤੋਂ ਵੱਧ ਹੈ। ਭੇਜਣ ਤੋਂ ਪਹਿਲਾਂ ਛੋਟੀ ਕਰੋ।',
    translationTooLong: 'ਅਨੁਵਾਦ ਕੀਤਾ ਡਰਾਫ਼ਟ ਸੁਨੇਹੇ ਦੀ ਹੱਦ ਤੋਂ ਵੱਧ ਹੈ। ਅਸਲ ਲਿਖਤ ਛੋਟੀ ਕਰਕੇ ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ।',
    unsupported: 'ਇਸ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਆਵਾਜ਼ ਇਨਪੁੱਟ ਸਮਰਥਿਤ ਨਹੀਂ। ਸਵਾਲ ਟਾਈਪ ਕਰੋ।',
    error: 'ਆਵਾਜ਼ ਇਨਪੁੱਟ ਸ਼ੁਰੂ ਨਹੀਂ ਹੋਇਆ। ਮਾਈਕ੍ਰੋਫ਼ੋਨ ਦੀ ਇਜਾਜ਼ਤ ਜਾਂਚ ਕੇ ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ।',
  },
}

function renderInlineMarkdown(text, keyPrefix) {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g).filter(Boolean).map((part, index) => {
    const key = `${keyPrefix}-${index}`
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={key}>{part.slice(2, -2)}</strong>
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return <code key={key}>{part.slice(1, -1)}</code>
    }
    if (part.startsWith('*') && part.endsWith('*')) {
      return <em key={key}>{part.slice(1, -1)}</em>
    }
    return <span key={key}>{part}</span>
  })
}

function AssistantMarkdown({ text }) {
  const blocks = []
  let paragraph = []
  let listItems = []
  let listType = null

  const flushParagraph = () => {
    if (paragraph.length) {
      const content = paragraph.join(' ').trim()
      blocks.push(<p key={`p-${blocks.length}`}>{renderInlineMarkdown(content, `p-${blocks.length}`)}</p>)
      paragraph = []
    }
  }
  const flushList = () => {
    if (listItems.length) {
      const List = listType === 'ordered' ? 'ol' : 'ul'
      blocks.push(
        <List key={`list-${blocks.length}`}>
          {listItems.map((item, index) => (
            <li key={`list-${blocks.length}-${index}`}>{renderInlineMarkdown(item, `list-${blocks.length}-${index}`)}</li>
          ))}
        </List>,
      )
      listItems = []
      listType = null
    }
  }

  for (const line of (text || '').split(/\r?\n/)) {
    const heading = line.match(/^\s{0,3}(#{1,3})\s+(.+)$/)
    const unordered = line.match(/^\s*[-*]\s+(.+)$/)
    const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/)
    if (heading) {
      flushParagraph()
      flushList()
      blocks.push(<h3 key={`h-${blocks.length}`}>{renderInlineMarkdown(heading[2], `h-${blocks.length}`)}</h3>)
    } else if (unordered || ordered) {
      flushParagraph()
      const type = ordered ? 'ordered' : 'unordered'
      if (listType && listType !== type) flushList()
      listType = type
      listItems.push((ordered || unordered)[1])
    } else if (!line.trim()) {
      flushParagraph()
      flushList()
    } else {
      flushList()
      paragraph.push(line.trim())
    }
  }
  flushParagraph()
  flushList()
  return <div className="assistant-markdown">{blocks}</div>
}

function messageTime(timestamp) {
  return new Intl.DateTimeFormat(undefined, {
    hour: 'numeric',
    minute: '2-digit',
  }).format(new Date(timestamp))
}

function responseLabel(source, capacityError = false) {
  if (source === 'kcc_historical') return 'historical'
  if (source === 'clarification') return 'AGROVANTA'
  if (source === 'abstained') return capacityError ? 'serviceNotice' : 'safetyNotice'
  return 'AGROVANTA'
}

function sourceUrl(value) {
  if (!value) return null
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null
  } catch {
    return null
  }
}

function displaySafetyNotice(notice, copy) {
  if (notice?.toLowerCase().includes('temporarily at capacity')) {
    return copy.capacity
  }
  return notice
}

export default function AskAgrovanta() {
  const navigate = useNavigate()
  const { language, setLanguage } = useLanguage()
  const copy = localizedChat[language] || localizedChat.en
  const voiceCopy = localizedVoice[language] || localizedVoice.en
  const [query, setQuery] = useState('')
  const [speechLanguage, setSpeechLanguage] = useState('en')
  const [turns, setTurns] = useState([])
  const [context, setContext] = useState({ crop: '', state: '', district: '', season: '' })
  const [nextContextField, setNextContextField] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isTranslating, setIsTranslating] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [voiceError, setVoiceError] = useState('')
  const [translationError, setTranslationError] = useState('')
  const [translatedDraft, setTranslatedDraft] = useState(null)
  const [streamedAnswer, setStreamedAnswer] = useState('')
  const [serviceStatus, setServiceStatus] = useState('connecting')
  const composerRef = useRef(null)
  const imageInputRef = useRef(null)
  const imagePreviewUrlsRef = useRef(new Set())
  const recognitionRef = useRef(null)
  const queryRef = useRef('')
  const transcriptEndRef = useRef(null)

  function updateQuery(value) {
    queryRef.current = value
    setQuery(value)
  }

  useEffect(() => {
    let active = true
    checkChatStatus()
      .then(({ assistant_configured: configured }) => {
        if (active) setServiceStatus(configured ? 'ready' : 'setup')
      })
      .catch(() => {
        if (active) setServiceStatus('offline')
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => () => {
    imagePreviewUrlsRef.current.forEach((url) => URL.revokeObjectURL(url))
    imagePreviewUrlsRef.current.clear()
    recognitionRef.current?.abort()
  }, [])

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [turns, isSubmitting, streamedAnswer])

  function startNewConversation() {
    if (isSubmitting) return
    imagePreviewUrlsRef.current.forEach((url) => URL.revokeObjectURL(url))
    imagePreviewUrlsRef.current.clear()
    setTurns([])
    updateQuery('')
    setContext({ crop: '', state: '', district: '', season: '' })
    setNextContextField(null)
    setStreamedAnswer('')
    composerRef.current?.focus()
  }

  function returnToPreviousPage() {
    navigate(window.history.state?.idx > 0 ? -1 : '/')
  }

  function toggleVoiceInput() {
    if (isRecording) {
      recognitionRef.current?.stop()
      return
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setVoiceError(voiceCopy.unsupported)
      return
    }

    try {
      const recognition = new SpeechRecognition()
      recognition.lang = `${speechLanguage}-IN`
      recognition.interimResults = false
      recognition.maxAlternatives = 1
      recognition.onresult = (event) => {
        const transcript = Array.from(event.results)
          .map((result) => result[0]?.transcript || '')
          .join(' ')
          .trim()
        if (transcript) {
          const current = queryRef.current
          const next = `${current.trim()}${current.trim() ? ' ' : ''}${transcript}`
          if (next.length > MAX_QUESTION_LENGTH) {
            setVoiceError(voiceCopy.transcriptTooLong)
            return
          }
          updateQuery(next)
          setTranslatedDraft(null)
        }
      }
      recognition.onerror = () => setVoiceError(voiceCopy.error)
      recognition.onend = () => {
        setIsRecording(false)
        recognitionRef.current = null
      }
      recognitionRef.current = recognition
      setVoiceError('')
      setIsRecording(true)
      recognition.start()
    } catch {
      setIsRecording(false)
      setVoiceError(voiceCopy.error)
    }
  }

  async function translateDraft() {
    const original = query.trim()
    if (!original || isTranslating || speechLanguage === language) return
    setIsTranslating(true)
    setTranslationError('')
    try {
      const result = await translateAgrovanta(original, speechLanguage, language)
      if (result.translated_text.length > MAX_QUESTION_LENGTH) {
        setTranslationError(voiceCopy.translationTooLong)
        return
      }
      updateQuery(result.translated_text)
      setTranslatedDraft({ original, targetLanguage: result.target_language })
    } catch (requestError) {
      setTranslationError(requestError.message)
    } finally {
      setIsTranslating(false)
    }
  }

  function restoreOriginalDraft() {
    if (!translatedDraft) return
    updateQuery(translatedDraft.original)
    setTranslatedDraft(null)
    setTranslationError('')
  }

  function askAboutImageCandidate(candidate) {
    const label = candidate?.label?.trim()
    if (!label || isSubmitting) return
    const cropNote = context.crop ? ` The crop is ${context.crop}.` : ''
    void sendQuestion(
      `The plant photo classifier returned "${label}" as an unconfirmed candidate. ` +
      `Can you explain this label in general terms and what additional visual signs should be checked?${cropNote}`,
    )
  }

  async function submitPlantImage(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file || isSubmitting) return

    const acceptedTypes = ['image/jpeg', 'image/png', 'image/bmp', 'image/x-ms-bmp']
    if (!acceptedTypes.includes(file.type) || file.size > 10 * 1024 * 1024) {
      setTurns((current) => [...current, {
        kind: 'image',
        question: copy.photoMessage,
        userTime: Date.now(),
        imageError: acceptedTypes.includes(file.type) ? copy.imageTooLarge : copy.imageFileType,
        assistantTime: Date.now(),
      }])
      return
    }

    const previewUrl = URL.createObjectURL(file)
    imagePreviewUrlsRef.current.add(previewUrl)
    const turnIndex = turns.length
    setTurns((current) => [...current, {
      kind: 'image',
      question: copy.photoMessage,
      userTime: Date.now(),
      photoUrl: previewUrl,
      photoName: file.name,
      photoFile: file,
      imagePending: true,
    }])
    setIsSubmitting(true)
    try {
      const imageResult = await predictPlantImage(file)
      setTurns((current) => current.map((turn, index) => (
        index === turnIndex
          ? { ...turn, imageResult, imagePending: false, assistantTime: Date.now() }
          : turn
      )))
    } catch (requestError) {
      setTurns((current) => current.map((turn, index) => (
        index === turnIndex
          ? { ...turn, imageError: requestError.message, imagePending: false, assistantTime: Date.now() }
          : turn
      )))
    } finally {
      setIsSubmitting(false)
    }
  }

  async function retryPlantImage(turnIndex) {
    const turn = turns[turnIndex]
    if (!turn?.photoFile || isSubmitting) return
    setIsSubmitting(true)
    setTurns((current) => current.map((item, index) => (
      index === turnIndex ? { ...item, imageError: null, imagePending: true } : item
    )))
    try {
      const imageResult = await predictPlantImage(turn.photoFile)
      setTurns((current) => current.map((item, index) => (
        index === turnIndex
          ? { ...item, imageResult, imagePending: false, assistantTime: Date.now() }
          : item
      )))
    } catch (requestError) {
      setTurns((current) => current.map((item, index) => (
        index === turnIndex
          ? { ...item, imageError: requestError.message, imagePending: false, assistantTime: Date.now() }
          : item
      )))
    } finally {
      setIsSubmitting(false)
    }
  }

  async function sendQuestion(value, retryIndex = null) {
    const question = value.trim()
    if (!question || isSubmitting) return
    const turnIndex = retryIndex === null ? turns.length : retryIndex
    const requestContext = nextContextField
      ? { ...context, [nextContextField]: question }
      : context
    const previousTurns = turns.slice(0, turnIndex)
    const conversationHistory = previousTurns.filter((turn) => turn.kind !== 'image').flatMap((turn) => [
      { role: 'user', content: turn.question },
      {
        role: 'assistant',
        content: turn.response?.answer
          || turn.response?.safety_notice
          || turn.response?.follow_up_questions?.join(' ')
          || 'No answer was provided.',
      },
    ])

    updateQuery('')
    setIsSubmitting(true)
    setStreamedAnswer('')
    if (nextContextField) setContext(requestContext)
    setNextContextField(null)
    setTurns((current) => {
      const next = [...current]
      const turn = {
        kind: 'chat',
        question,
        userTime: retryIndex === null ? Date.now() : next[turnIndex]?.userTime || Date.now(),
        response: null,
        error: null,
      }
      if (retryIndex === null) next.push(turn)
      else next[turnIndex] = turn
      return next
    })

    try {
      const response = await askAgrovanta({
        question,
        original_question: nextContextField
          ? turns[0]?.question || question
          : null,
        answer_language: language,
        ...requestContext,
        conversation_history: conversationHistory.slice(-12),
        onToken: (token) => setStreamedAnswer((current) => current + token),
      })
      setTurns((current) => current.map((turn, index) => (
        index === turnIndex ? { ...turn, response, error: null, assistantTime: Date.now() } : turn
      )))
      setNextContextField(response.next_context_field || null)
    } catch (requestError) {
      setTurns((current) => current.map((turn, index) => (
        index === turnIndex ? { ...turn, error: requestError.message, assistantTime: Date.now() } : turn
      )))
    } finally {
      setIsSubmitting(false)
      setStreamedAnswer('')
    }
  }

  function submitQuestion(event) {
    event.preventDefault()
    void sendQuestion(query)
  }

  const statusText = copy[serviceStatus]

  return (
    <section className="assistant-chat-app" aria-label="AGROVANTA Farmer Assistant">
      <header className="assistant-chat-header">
        <button
          className="assistant-chat-back"
          type="button"
          onClick={returnToPreviousPage}
          aria-label={copy.back}
          title={copy.back}
        >
          <ArrowLeft size={19} />
          <span>{copy.back}</span>
        </button>
        <Link to="/" className="assistant-chat-brand" aria-label="AGROVANTA home">
          <span className="assistant-chat-brand-mark"><BrandLogo className="assistant-chat-logo" /></span>
          <span>
            <strong>AGROVANTA</strong>
            <small>{copy.subtitle}</small>
          </span>
        </Link>
        <div className={`assistant-chat-status is-${serviceStatus}`} role="status">
          <span />
          {statusText}
        </div>
        <button
          className="assistant-chat-new"
          type="button"
          onClick={startNewConversation}
          disabled={isSubmitting}
          aria-label={copy.newChatLabel}
          title="New conversation"
        >
          <Plus size={19} />
          <span>{copy.newChat}</span>
        </button>
      </header>

      <main className="assistant-chat-body">
        <div className="assistant-chat-day"><span>{copy.today}</span></div>

        {turns.length === 0 && (
          <div className="assistant-chat-welcome">
            <span className="assistant-chat-welcome-mark"><Sprout size={24} /></span>
            <h1>{copy.welcome}</h1>
            <p>{copy.welcomeNote}</p>
            <div className="assistant-chat-prompts" aria-label="Suggested questions">
              {copy.prompts.map((question) => (
                <button key={question} type="button" onClick={() => {
                  updateQuery(question)
                  composerRef.current?.focus()
                }}>
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}

        {turns.map((turn, index) => {
          const isImageTurn = turn.kind === 'image'
          const answer = turn.response?.answer?.trim()
          const safetyNotice = turn.response?.safety_notice
          const capacityError = (safetyNotice || turn.error || '').toLowerCase().includes('capacity')
          const isLatestPending = isSubmitting && index === turns.length - 1
          const showStream = isLatestPending && streamedAnswer

          return (
            <article className="assistant-chat-turn" key={`${index}-${turn.userTime}`}>
              <div className="assistant-chat-user-message">
                {turn.photoUrl && (
                  <img className="assistant-chat-photo" src={turn.photoUrl} alt="Uploaded plant for image screening" />
                )}
                <p>{turn.question}</p>
                {turn.photoName && <small className="assistant-chat-photo-name">{turn.photoName}</small>}
                <small>{messageTime(turn.userTime)} <CheckCheck size={14} aria-label="Sent" /></small>
              </div>
              <div className="assistant-chat-answer-row">
                <span className="assistant-chat-avatar"><BrandLogo className="assistant-chat-avatar-logo" /></span>
                <div className="assistant-chat-answer-bubble">
                  {turn.response && (
                    <span className={`assistant-chat-answer-label ${turn.response.answer_source === 'abstained' ? 'is-caution' : ''}`}>
                      {copy[responseLabel(turn.response.answer_source, capacityError)] || responseLabel(turn.response.answer_source, capacityError)}
                    </span>
                  )}
                  {turn.imagePending
                    ? <span className="assistant-chat-typing" aria-label="Analyzing the image"><i /><i /><i /></span>
                    : isImageTurn && turn.imageError
                      ? <p>{turn.imageError}</p>
                      : isImageTurn && turn.imageResult
                        ? <div className="assistant-chat-image-result">
                          <strong>{copy.imageCandidates}</strong>
                          {turn.imageResult.top_k?.length
                            ? <ul>
                              {turn.imageResult.top_k.map((candidate) => (
                                <li key={`${candidate.class_index}-${candidate.label}`}>
                                  <span>{candidate.label}</span>
                                  <small>{Number(candidate.score).toFixed(3)} · {copy.imageScore}</small>
                                </li>
                              ))}
                            </ul>
                            : <p>{copy.imageEmpty}</p>}
                          <p className="assistant-chat-image-disclaimer">{copy.imageDisclaimer}</p>
                          {turn.imageResult.top_k?.[0] && (
                            <button
                              className="assistant-chat-image-ask"
                              type="button"
                              disabled={isSubmitting}
                              onClick={() => askAboutImageCandidate(turn.imageResult.top_k[0])}
                            >
                              {voiceCopy.imageAsk}
                            </button>
                          )}
                        </div>
                        : answer
                          ? <AssistantMarkdown text={answer} />
                          : showStream
                            ? <AssistantMarkdown text={streamedAnswer} />
                            : isLatestPending
                              ? <span className="assistant-chat-typing" aria-label="AGROVANTA is responding">
                                <i /><i /><i />
                              </span>
                              : turn.error
                                ? <p>{turn.error}</p>
                                : safetyNotice
                                  ? <p>{displaySafetyNotice(safetyNotice, copy)}</p>
                                  : turn.response?.follow_up_questions?.[0]
                                    ? <p>{turn.response.follow_up_questions[0]}</p>
                                    : <p>No answer was returned for this question.</p>}

                  {turn.response?.historical_references?.length > 0 && (
                    <p className="assistant-chat-disclaimer">
                      {copy.historical}
                    </p>
                  )}
                  {turn.response?.sources?.length > 0 && (
                    <details className="assistant-chat-sources">
                      <summary>{copy.sources}</summary>
                      {turn.response.sources.map((source, sourceIndex) => {
                        const href = sourceUrl(source.url)
                        const label = source.title || source.source_type || `Source ${sourceIndex + 1}`
                        return (
                          <p key={`${label}-${sourceIndex}`}>
                            {href ? <a href={href} target="_blank" rel="noreferrer">{label}</a> : label}
                            {source.publication_date && <small> · {source.publication_date}</small>}
                          </p>
                        )
                      })}
                    </details>
                  )}
                  {turn.response?.follow_up_questions?.length > 0 && !turn.response.next_context_field && (
                    <div className="assistant-chat-followups">
                      {turn.response.follow_up_questions.map((followUp) => (
                        <button key={followUp} type="button" disabled={isSubmitting} onClick={() => void sendQuestion(followUp)}>
                          {followUp}
                        </button>
                      ))}
                    </div>
                  )}
                  {(turn.error || (turn.response?.answer_source === 'abstained' && capacityError)) && !isSubmitting && (
                    !isImageTurn && <button className="assistant-chat-retry" type="button" onClick={() => void sendQuestion(turn.question, index)}>
                      {copy.retry}
                    </button>
                  )}
                  {turn.imageError && turn.photoFile && !isSubmitting && (
                    <button className="assistant-chat-retry" type="button" onClick={() => void retryPlantImage(index)}>
                      {copy.retry}
                    </button>
                  )}
                  {!isLatestPending && (
                    <small className="assistant-chat-time">{messageTime(turn.assistantTime || turn.userTime)}</small>
                  )}
                </div>
              </div>
            </article>
          )
        })}
        <div ref={transcriptEndRef} />
      </main>

      <form className="assistant-chat-composer" onSubmit={submitQuestion}>
        {nextContextField && (
          <label className="assistant-chat-context-prompt" htmlFor="farmer-question">
            {`Please specify the ${contextFieldLabels[nextContextField] || 'requested detail'}.`}
          </label>
        )}
        {serviceStatus === 'offline' && (
          <p className="assistant-chat-connection-note" role="status">
            {copy.disconnected} <span>({import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8001'})</span>
          </p>
        )}
        {serviceStatus === 'setup' && (
          <p className="assistant-chat-connection-note" role="status">
            {copy.notConfigured}
          </p>
        )}
        <div className="assistant-chat-compose-row">
          <label className="assistant-chat-language" htmlFor="assistant-language" title="Reply language">
            <Languages size={18} />
            <span className="sr-only">{copy.replyLanguage}</span>
            <select
              id="assistant-language"
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
              aria-label={copy.replyLanguage}
            >
              {supportedLanguages.map((item) => (
                <option key={item.code} value={item.code}>{item.nativeName}</option>
              ))}
            </select>
          </label>
          <button
            className="assistant-chat-attach"
            type="button"
            onClick={() => imageInputRef.current?.click()}
            disabled={isSubmitting}
            aria-label={copy.addPhoto}
            title={copy.addPhoto}
          >
            <ImagePlus size={19} />
          </button>
          <input
            ref={imageInputRef}
            className="assistant-chat-file-input"
            type="file"
            accept="image/jpeg,image/png,image/bmp"
            onChange={submitPlantImage}
            aria-label={copy.addPhoto}
          />
          <textarea
            ref={composerRef}
            id="farmer-question"
            value={query}
            maxLength={MAX_QUESTION_LENGTH}
            onChange={(event) => updateQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                event.currentTarget.form?.requestSubmit()
              }
            }}
            disabled={isSubmitting}
            placeholder={nextContextField
              ? `Enter the ${contextFieldLabels[nextContextField] || 'requested detail'}...`
              : copy.placeholder}
            rows={1}
            aria-label="Your message"
          />
          <button
            className="assistant-chat-send"
            type="submit"
            disabled={isSubmitting || !query.trim()}
            aria-label={isSubmitting ? copy.waitingLabel : copy.sendLabel}
          >
            {isSubmitting ? <LoaderCircle className="assistant-chat-send-spinner" size={21} /> : <Send size={20} />}
          </button>
        </div>
        <div className="assistant-chat-tools">
          <label className="assistant-chat-spoken-language" htmlFor="assistant-spoken-language">
            <span>{voiceCopy.speechLanguage}</span>
            <select
              id="assistant-spoken-language"
              value={speechLanguage}
              onChange={(event) => setSpeechLanguage(event.target.value)}
              aria-label={voiceCopy.speechLanguage}
            >
              {supportedLanguages.map((item) => (
                <option key={item.code} value={item.code}>{item.nativeName}</option>
              ))}
            </select>
          </label>
          <button
            className={`assistant-chat-tool-button ${isRecording ? 'is-recording' : ''}`}
            type="button"
            onClick={toggleVoiceInput}
            disabled={isSubmitting || isTranslating}
            aria-label={isRecording ? voiceCopy.stop : voiceCopy.speak}
            title={isRecording ? voiceCopy.stop : voiceCopy.speak}
          >
            {isRecording ? <Square size={15} /> : <Mic size={17} />}
            <span>{isRecording ? voiceCopy.stop : voiceCopy.speak}</span>
          </button>
          <button
            className="assistant-chat-tool-button"
            type="button"
            onClick={() => void translateDraft()}
            disabled={!query.trim() || isSubmitting || isTranslating || speechLanguage === language}
          >
            {isTranslating ? <LoaderCircle className="assistant-chat-send-spinner" size={16} /> : <Languages size={17} />}
            <span>{isTranslating ? voiceCopy.translating : voiceCopy.translate}</span>
          </button>
          {translatedDraft && (
            <>
              <span className="assistant-chat-translation-note" role="status">{voiceCopy.translated}</span>
              <button
                className="assistant-chat-tool-button"
                type="button"
                onClick={restoreOriginalDraft}
              >
                <span>{voiceCopy.restore}</span>
              </button>
            </>
          )}
        </div>
        {voiceError && <p className="assistant-chat-tool-error" role="alert">{voiceError}</p>}
        {translationError && <p className="assistant-chat-tool-error" role="alert">{translationError}</p>}
        <p className="assistant-chat-safety"><AlertTriangle size={13} /> {copy.safety}</p>
      </form>
    </section>
  )
}
