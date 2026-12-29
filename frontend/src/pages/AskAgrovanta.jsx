import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  BookOpen,
  Check,
  Copy,
  ImagePlus,
  Languages,
  Leaf,
  LoaderCircle,
  MapPin,
  Mic,
  Plus,
  Send,
  SlidersHorizontal,
  Sparkles,
  Square,
  StopCircle,
  X,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { supportedLanguages, useLanguage } from '../context/LanguageContext'
import BrandLogo from '../components/common/BrandLogo'
import { askAgrovanta, checkChatStatus, predictPlantImage, translateAgrovanta } from '../services/api'

const MAX_QUESTION_LENGTH = 800

const topicPromptsByLanguage = {
  en: [
    { category: 'Plant Science', text: 'Why do plants need sunlight, and how does photosynthesis work?' },
    { category: 'Cropping Seasons', text: 'What is the difference between Kharif, Rabi, and Zaid crops?' },
    { category: 'Soil Health', text: 'How can I improve soil fertility and organic matter naturally?' },
    { category: 'Crop Protection', text: 'Why are my crop leaves turning yellow, and what should I check?' },
  ],
  bn: [
    { category: 'উদ্ভিদ বিজ্ঞান', text: 'গাছের সূর্যালোক কেন প্রয়োজন এবং সালোকসংশ্লেষ কীভাবে কাজ করে?' },
    { category: 'ফসলের ঋতু', text: 'খরিফ ও রবি ফসলের প্রধান পার্থক্য কী?' },
    { category: 'মাটির স্বাস্থ্য', text: 'প্রাকৃতিকভাবে মাটির উর্বরতা কীভাবে বাড়ানো যায়?' },
    { category: 'ফসল সুরক্ষা', text: 'গাছের পাতা হলুদ হয়ে যাওয়ার প্রধান কারণগুলি কী কী?' },
  ],
  hi: [
    { category: 'पादप विज्ञान', text: 'पौधों को धूप क्यों चाहिए और प्रकाश संश्लेषण कैसे होता है?' },
    { category: 'फसल ऋतुएँ', text: 'खरीफ और रबी फसलों में क्या अंतर है?' },
    { category: 'मृदा स्वास्थ्य', text: 'मिट्टी की उर्वरता और जैविक कार्बन कैसे बढ़ाएँ?' },
    { category: 'फसल सुरक्षा', text: 'पौधों की पत्तियाँ पीली क्यों पड़ने लगती हैं?' },
  ],
  te: [
    { category: 'వృక్ష శాస్త్రం', text: 'మొక్కలకు సూర్యకాంతి ఎందుకు అవసరం మరియు కిరణజన్య సంయోగక్రియ ఎలా జరుగుతుంది?' },
    { category: 'పంట కాలాలు', text: 'ఖరీఫ్ మరియు రబీ పంటల మధ్య తేడా ఏమిటి?' },
    { category: 'నేల ఆరోగ్యం', text: 'సహజంగా నేల సారాన్ని ఎలా పెంచుకోవచ్చు?' },
    { category: 'పంట రక్షణ', text: 'పంట ఆకులు పసుపు రంగులోకి మారడానికి కారణాలు ఏమిటి?' },
  ],
  ta: [
    { category: 'தாவர அறிவியல்', text: 'தாவரங்களுக்கு சூரியஒளி ஏன் தேவை, ஒளிச்சேர்க்கை எவ்வாறு நடைபெறுகிறது?' },
    { category: 'பயிர் பருவங்கள்', text: 'காரீஃப் மற்றும் ரபி பயிர்களுக்கு இடையே உள்ள வேறுபாடு என்ன?' },
    { category: 'மண் வளம்', text: 'மண்ணின் வளத்தை இயற்கையாக எவ்வாறு மேம்படுத்துவது?' },
    { category: 'பயிர் பாதுகாப்பு', text: 'பயிர் இலைகள் மஞ்சள் நிறமாக மாறுவதற்கு என்ன காரணங்கள்?' },
  ],
  pa: [
    { category: 'ਪੌਦਾ ਵਿਗਿਆਨ', text: 'ਪੌਦਿਆਂ ਨੂੰ ਧੁੱਪ ਦੀ ਲੋੜ ਕਿਉਂ ਹੈ ਅਤੇ ਪ੍ਰਕਾਸ਼ ਸੰਸ਼ਲੇਸ਼ਣ ਕਿਵੇਂ ਹੁੰਦਾ ਹੈ?' },
    { category: 'ਫ਼ਸਲੀ ਰੁੱਤਾਂ', text: 'ਖਰੀਫ਼ ਅਤੇ ਹਾੜ੍ਹੀ ਦੀਆਂ ਫ਼ਸਲਾਂ ਵਿੱਚ ਕੀ ਅੰਤਰ ਹੈ?' },
    { category: 'ਮਿੱਟੀ ਦੀ ਸਿਹਤ', text: 'ਕੁਦਰਤੀ ਤਰੀਕੇ ਨਾਲ ਮਿੱਟੀ ਦੀ ਉਪਜਾਊ ਸ਼ਕਤੀ ਕਿਵੇਂ ਵਧਾਈਏ?' },
    { category: 'ਫ਼ਸਲ ਸੁਰੱਖਿਆ', text: 'ਫ਼ਸਲ ਦੇ ਪੱਤੇ ਪੀਲੇ ਪੈਣ ਦੇ ਮੁੱਖ ਕਾਰਨ ਕੀ ਹਨ?' },
  ],
}

const contextFieldLabels = {
  crop: 'crop',
  state: 'state',
  district: 'district',
  season: 'season or month',
}

const localizedChat = {
  en: {
    subtitle: 'Multilingual Agricultural NLP Desk',
    newChat: 'New session',
    connecting: 'Connecting',
    ready: 'NLP Engine Ready',
    setup: 'Setup required',
    offline: 'Offline',
    welcomeBadge: 'Conversational Agronomy & Plant Science',
    welcome: 'Ask anything about crops, soil, seasons, or plant health.',
    welcomeNote: 'Powered by multilingual agricultural NLP across English, Hindi, Bengali, Telugu, Tamil, and Punjabi. Supports follow-up questions, crop context, and leaf photo screening.',
    replyLanguage: 'Reply language',
    placeholder: 'Ask a farming or plant science question… (e.g., "What about rice?")',
    safety: 'Educational & screening guidance · Always verify chemical doses and local field actions with your KVK',
    retry: 'Retry',
    stop: 'Stop',
    copy: 'Copy',
    copied: 'Copied',
    sources: 'References & Sources',
    safetyNotice: 'Safety boundary',
    serviceNotice: 'Service notice',
    historical: 'Includes historical KCC record context (unverified)',
    newChatLabel: 'Start a new conversation session',
    sendLabel: 'Send question',
    waitingLabel: 'Generating response',
    contextToggle: 'Field Context',
    cropLabel: 'Crop',
    cropPlaceholder: 'e.g., Rice, Wheat, Tomato',
    stateLabel: 'State',
    statePlaceholder: 'e.g., Andhra Pradesh, Punjab',
    seasonLabel: 'Season',
    seasonPlaceholder: 'e.g., Kharif, Rabi, Zaid',
    clearContext: 'Clear',
    capacity: 'The AI service is temporarily at capacity. Your question is saved—please retry shortly.',
    timeout: 'The AI service took too long to respond. Please try again.',
    disconnected: 'Cannot reach the AGROVANTA backend. Start the FastAPI server and reload.',
    notConfigured: 'Backend is running, but GEMINI_API_KEY / GEMINI_MODEL is not configured.',
    back: 'Back',
    addPhoto: 'Screen a leaf photo',
    photoMessage: 'Leaf photo uploaded for visual screening',
    imageCandidates: 'Top visual classifier candidates',
    imageScore: 'uncalibrated score',
    imageDisclaimer: 'Screening candidates are uncalibrated and not a confirmed diagnosis. Click below to discuss this candidate with AGROVANTA NLP.',
    imageEmpty: 'No candidate labels were returned.',
    imageFileType: 'Please upload a JPEG, PNG, or BMP image.',
    imageTooLarge: 'Please choose an image smaller than 10 MB.',
  },
  bn: {
    subtitle: 'বহুভাষিক কৃষি NLP সহায়ক',
    newChat: 'নতুন সেশন',
    connecting: 'সংযোগ হচ্ছে',
    ready: 'NLP ইঞ্জিন প্রস্তুত',
    setup: 'সেটআপ প্রয়োজন',
    offline: 'অফলাইন',
    welcomeBadge: 'কথোপকথনমূলক কৃষি ও উদ্ভিদ বিজ্ঞান',
    welcome: 'ফসল, মাটি, ঋতু বা উদ্ভিদের স্বাস্থ্য সম্পর্কে যেকোনো প্রশ্ন করুন।',
    welcomeNote: 'বাংলা, ইংরেজি, হিন্দি, তেলুগু, তামিল ও পাঞ্জাবি ভাষায় ফলো-আপ প্রশ্ন ও পাতার ছবি পরীক্ষা সমর্থিত।',
    replyLanguage: 'উত্তরের ভাষা',
    placeholder: 'কৃষি বা উদ্ভিদ বিজ্ঞান নিয়ে প্রশ্ন লিখুন…',
    safety: 'শিক্ষামূলক ও প্রাথমিক তথ্য · রাসায়নিক মাত্রার জন্য স্থানীয় KVK বিশেষজ্ঞের পরামর্শ নিন',
    retry: 'আবার চেষ্টা করুন',
    stop: 'থামান',
    copy: 'কপি',
    copied: 'কপি হয়েছে',
    sources: 'তথ্যসূত্র',
    safetyNotice: 'নিরাপত্তা সীমা',
    serviceNotice: 'পরিষেবা বিজ্ঞপ্তি',
    historical: 'ঐতিহাসিক KCC রেকর্ড অন্তর্ভুক্ত (যাচাইকৃত নয়)',
    newChatLabel: 'নতুন কথোপকথন শুরু করুন',
    sendLabel: 'প্রশ্ন পাঠান',
    waitingLabel: 'উত্তর তৈরি হচ্ছে',
    contextToggle: 'ক্ষেতের তথ্য',
    cropLabel: 'ফসল',
    cropPlaceholder: 'যেমন: ধান, গম, টমেটো',
    stateLabel: 'রাজ্য',
    statePlaceholder: 'যেমন: পশ্চিমবঙ্গ, অন্ধ্রপ্রদেশ',
    seasonLabel: 'ঋতু',
    seasonPlaceholder: 'যেমন: খরিফ, রবি',
    clearContext: 'মুছুন',
    capacity: 'AI পরিষেবা এখন ব্যস্ত। কিছুক্ষণ পর আবার চেষ্টা করুন।',
    timeout: 'AI পরিষেবা থেকে উত্তর আসতে বেশি সময় লেগেছে। অনুগ্রহ করে আবার চেষ্টা করুন।',
    disconnected: 'ব্যাকএন্ডে সংযোগ করা যায়নি। সার্ভার চালু আছে কি না দেখুন।',
    notConfigured: 'ব্যাকএন্ড সংযুক্ত, কিন্তু AI কী সেটআপ করা নেই।',
    back: 'ফিরে যান',
    addPhoto: 'পাতার ছবি পরীক্ষা করুন',
    photoMessage: 'প্রাথমিক পরীক্ষার জন্য পাতার ছবি পাঠানো হয়েছে',
    imageCandidates: 'সম্ভাব্য শ্রেণিবিন্যাস লেবেল',
    imageScore: 'অযাচাইকৃত স্কোর',
    imageDisclaimer: 'এগুলি নিশ্চিত রোগনির্ণয় নয়। নিচে ক্লিক করে AGROVANTA-এর সাথে আলোচনা করুন।',
    imageEmpty: 'কোনও সম্ভাব্য লেবেল পাওয়া যায়নি।',
    imageFileType: 'JPEG, PNG বা BMP ছবি নির্বাচন করুন।',
    imageTooLarge: '১০ MB-এর কম আকারের ছবি দিন।',
  },
  hi: {
    subtitle: 'बहुभाषी कृषि NLP सहायक',
    newChat: 'नया सत्र',
    connecting: 'कनेक्ट हो रहा है',
    ready: 'NLP इंजन तैयार',
    setup: 'सेटअप आवश्यक',
    offline: 'ऑफ़लाइन',
    welcomeBadge: 'संवादात्मक कृषि एवं पादप विज्ञान',
    welcome: 'फसल, मिट्टी, मौसम या पौधों की सेहत से जुड़ा कोई भी सवाल पूछें।',
    welcomeNote: 'हिन्दी, अंग्रेज़ी, बांग्ला, तेलुगु, तमिल और पंजाबी में फॉलो-अप सवालों और पत्ती की फोटो जाँच के साथ।',
    replyLanguage: 'जवाब की भाषा',
    placeholder: 'खेती या पौधों से जुड़ा सवाल लिखें…',
    safety: 'शैक्षिक मार्गदर्शन · रासायनिक मात्रा और स्थानीय उपचार के लिए KVK विशेषज्ञ से सलाह लें',
    retry: 'पुनः प्रयास करें',
    stop: 'रोकें',
    copy: 'कॉपी',
    copied: 'कॉपी हो गया',
    sources: 'संदर्भ और स्रोत',
    safetyNotice: 'सुरक्षा सीमा',
    serviceNotice: 'सेवा सूचना',
    historical: 'ऐतिहासिक KCC रिकॉर्ड शामिल (असत्यापित)',
    newChatLabel: 'नई बातचीत शुरू करें',
    sendLabel: 'सवाल भेजें',
    waitingLabel: 'जवाब तैयार हो रहा है',
    contextToggle: 'खेत का संदर्भ',
    cropLabel: 'फसल',
    cropPlaceholder: 'जैसे: धान, गेहूँ, टमाटर',
    stateLabel: 'राज्य',
    statePlaceholder: 'जैसे: पंजाब, उत्तर प्रदेश',
    seasonLabel: 'ऋतु',
    seasonPlaceholder: 'जैसे: खरीफ, रबी',
    clearContext: 'साफ़ करें',
    capacity: 'AI सेवा अभी व्यस्त है। कृपया थोड़ी देर बाद पुनः प्रयास करें।',
    timeout: 'AI सेवा को जवाब देने में अधिक समय लगा। कृपया पुनः प्रयास करें।',
    disconnected: 'बैकएंड से कनेक्ट नहीं हो पा रहा है।',
    notConfigured: 'बैकएंड जुड़ा है, लेकिन AI कॉन्फ़िगर नहीं है।',
    back: 'वापस',
    addPhoto: 'पत्ती की फोटो जाँचें',
    photoMessage: 'जाँच के लिए पत्ती की फोटो भेजी गई',
    imageCandidates: 'संभावित मॉडल लेबल',
    imageScore: 'अप्रमाणित स्कोर',
    imageDisclaimer: 'यह अंतिम निदान नहीं है। इस परिणाम पर चर्चा करने के लिए नीचे क्लिक करें।',
    imageEmpty: 'कोई संभावित लेबल नहीं मिला।',
    imageFileType: 'JPEG, PNG या BMP छवि चुनें।',
    imageTooLarge: '10 MB से छोटी छवि चुनें।',
  },
  te: {
    subtitle: 'బహుభాషా వ్యవసాయ NLP సహాయకుడు',
    newChat: 'కొత్త సెషన్',
    connecting: 'కనెక్ట్ అవుతోంది',
    ready: 'NLP సిద్ధంగా ఉంది',
    setup: 'సెటప్ అవసరం',
    offline: 'ఆఫ్‌లైన్',
    welcomeBadge: 'సంభాషణాత్మక వ్యవసాయ & వృక్ష శాస్త్రం',
    welcome: 'పంటలు, నేల, రుతువులు లేదా మొక్కల ఆరోగ్యం గురించి ఏదైనా అడగండి.',
    welcomeNote: 'తెలుగు, ఇంగ్లీష్, హిందీ, బెంగాలీ, తమిళం మరియు పంజాబీ భాషలలో అనుబంధ ప్రశ్నలు మరియు ఆకు ఫోటో పరిశీలనతో.',
    replyLanguage: 'సమాధాన భాష',
    placeholder: 'వ్యవసాయ ప్రశ్నను టైప్ చేయండి…',
    safety: 'విద్యాపరమైన సమాచారం · రసాయన మోతాదుల కోసం స్థానిక KVK నిపుణులను సంప్రదించండి',
    retry: 'మళ్లీ ప్రయత్నించండి',
    stop: 'ఆపండి',
    copy: 'కాపీ',
    copied: 'కాపీ అయింది',
    sources: 'ఆధారాలు',
    safetyNotice: 'భద్రతా పరిమితి',
    serviceNotice: 'సేవా సమాచారం',
    historical: 'చారిత్రక KCC రికార్డులు ఉన్నాయి (ధృవీకరించబడలేదు)',
    newChatLabel: 'కొత్త సంభాషణ ప్రారంభించండి',
    sendLabel: 'పంపండి',
    waitingLabel: 'సమాధానం సిద్ధమవుతోంది',
    contextToggle: 'పంట వివరాలు',
    cropLabel: 'పంట',
    cropPlaceholder: 'ఉదా: వరి, పత్తి, టమోటా',
    stateLabel: 'రాష్ట్రం',
    statePlaceholder: 'ఉదా: ఆంధ్రప్రదేశ్, తెలంగాణ',
    seasonLabel: 'రుతువు',
    seasonPlaceholder: 'ఉదా: ఖరీఫ్, రబీ',
    clearContext: 'క్లియర్',
    capacity: 'AI సేవ ప్రస్తుతం బిజీగా ఉంది. కాసేపటి తర్వాత మళ్లీ ప్రయత్నించండి.',
    timeout: 'AI సేవ స్పందించడానికి ఎక్కువ సమయం పట్టింది. దయచేసి మళ్లీ ప్రయత్నించండి.',
    disconnected: 'బ్యాకెండ్‌కు కనెక్ట్ కాలేదు.',
    notConfigured: 'బ్యాకెండ్ కనెక్ట్ అయింది, కానీ AI కాన్ఫిగర్ కాలేదు.',
    back: 'వెనక్కి',
    addPhoto: 'ఆకు ఫోటో పరిశీలించండి',
    photoMessage: 'పరిశీలన కోసం ఆకు ఫోటో పంపబడింది',
    imageCandidates: 'సంభావ్య లేబుళ్లు',
    imageScore: 'ధృవీకరించని స్కోరు',
    imageDisclaimer: 'ఇది నిర్ధారణ కాదు. దీని గురించి AGROVANTAను అడగడానికి క్రింద క్లిక్ చేయండి.',
    imageEmpty: 'లేబుళ్లు అందలేదు.',
    imageFileType: 'JPEG, PNG లేదా BMP చిత్రాన్ని ఎంచుకోండి.',
    imageTooLarge: '10 MB కంటే చిన్న చిత్రాన్ని ఎంచుకోండి.',
  },
  ta: {
    subtitle: 'பன்மொழி வேளாண் NLP உதவியாளர்',
    newChat: 'புதிய அமர்வு',
    connecting: 'இணைக்கிறது',
    ready: 'NLP தயார்',
    setup: 'அமைப்பு தேவை',
    offline: 'இணைப்பு இல்லை',
    welcomeBadge: 'உரையாடல் வேளாண்மை & தாவர அறிவியல்',
    welcome: 'பயிர்கள், மண், பருவங்கள் அல்லது தாவர ஆரோக்கியம் பற்றி எதையும் கேளுங்கள்.',
    welcomeNote: 'தமிழ், ஆங்கிலம், இந்தி, வங்காளம், தெலுங்கு மற்றும் பஞ்சாபி மொழிகளில் தொடர் கேள்விகள் மற்றும் இலைப் பட ஆய்வுடன்.',
    replyLanguage: 'பதில் மொழி',
    placeholder: 'வேளாண் கேள்வியை உள்ளிடவும்…',
    safety: 'கல்வித் தகவல் · இரசாயன அளவுகளுக்கு உள்ளூர் KVK நிபுணரை அணுகவும்',
    retry: 'மீண்டும் முயற்சிக்கவும்',
    stop: 'நிறுத்து',
    copy: 'நகலெடு',
    copied: 'நகலெடுக்கப்பட்டது',
    sources: 'ஆதாரங்கள்',
    safetyNotice: 'பாதுகாப்பு வரம்பு',
    serviceNotice: 'சேவை அறிவிப்பு',
    historical: 'வரலாற்று KCC பதிவுகள் உள்ளன (உறுதிப்படுத்தப்படவில்லை)',
    newChatLabel: 'புதிய உரையாடலைத் தொடங்கவும்',
    sendLabel: 'அனுப்பு',
    waitingLabel: 'பதில் தயாராகிறது',
    contextToggle: 'பயிர் விவரம்',
    cropLabel: 'பயிர்',
    cropPlaceholder: 'எ.கா: நெல், தக்காளி',
    stateLabel: 'மாநிலம்',
    statePlaceholder: 'எ.கா: தமிழ்நாடு',
    seasonLabel: 'பருவம்',
    seasonPlaceholder: 'எ.கா: காரீஃப், ரபி',
    clearContext: 'அழி',
    capacity: 'AI சேவை இப்போது பிஸியாக உள்ளது. சிறிது நேரம் கழித்து முயற்சிக்கவும்.',
    timeout: 'AI சேவை பதிலளிக்க அதிக நேரம் எடுத்தது. மீண்டும் முயற்சிக்கவும்.',
    disconnected: 'பின்புற சேவையகத்துடன் இணைக்க முடியவில்லை.',
    notConfigured: 'பின்புற சேவையகம் இணைக்கப்பட்டுள்ளது, ஆனால் AI அமைக்கப்படவில்லை.',
    back: 'பின்னால்',
    addPhoto: 'இலைப் படத்தை ஆய்வு செய்',
    photoMessage: 'ஆய்வுக்காக இலைப் படம் அனுப்பப்பட்டது',
    imageCandidates: 'சாத்தியமான குறிச்சொற்கள்',
    imageScore: 'உறுதிப்படுத்தப்படாத மதிப்பெண்',
    imageDisclaimer: 'இது உறுதிப்படுத்தப்பட்ட நோயறிதல் அல்ல. கீழே கிளிக் செய்து AGROVANTA-விடம் கேளுங்கள்.',
    imageEmpty: 'குறிச்சொற்கள் எதுவும் வரவில்லை.',
    imageFileType: 'JPEG, PNG அல்லது BMP படத்தைத் தேர்ந்தெடுக்கவும்.',
    imageTooLarge: '10 MB-க்கு குறைவான படத்தைத் தேர்ந்தெடுக்கவும்.',
  },
  pa: {
    subtitle: 'ਬਹੁ-ਭਾਸ਼ਾਈ ਖੇਤੀਬਾੜੀ NLP ਸਹਾਇਕ',
    newChat: 'ਨਵਾਂ ਸੈਸ਼ਨ',
    connecting: 'ਜੁੜ ਰਿਹਾ ਹੈ',
    ready: 'NLP ਇੰਜਣ ਤਿਆਰ',
    setup: 'ਸੈੱਟਅੱਪ ਲੋੜੀਂਦਾ',
    offline: 'ਆਫ਼ਲਾਈਨ',
    welcomeBadge: 'ਗੱਲਬਾਤ ਰਾਹੀਂ ਖੇਤੀਬਾੜੀ ਅਤੇ ਪੌਦਾ ਵਿਗਿਆਨ',
    welcome: 'ਫ਼ਸਲਾਂ, ਮਿੱਟੀ, ਰੁੱਤਾਂ ਜਾਂ ਪੌਦਿਆਂ ਦੀ ਸਿਹਤ ਬਾਰੇ ਕੁਝ ਵੀ ਪੁੱਛੋ।',
    welcomeNote: 'ਪੰਜਾਬੀ, ਅੰਗਰੇਜ਼ੀ, ਹਿੰਦੀ, ਬੰਗਾਲੀ, ਤੇਲਗੂ ਅਤੇ ਤਾਮਿਲ ਵਿੱਚ ਅਗਲੇ ਸਵਾਲਾਂ ਅਤੇ ਪੱਤੇ ਦੀ ਫੋਟੋ ਜਾਂਚ ਸਮੇਤ।',
    replyLanguage: 'ਜਵਾਬ ਦੀ ਭਾਸ਼ਾ',
    placeholder: 'ਖੇਤੀਬਾੜੀ ਸਵਾਲ ਲਿਖੋ…',
    safety: 'ਸਿੱਖਿਆ ਲਈ ਜਾਣਕਾਰੀ · ਰਸਾਇਣਕ ਮਾਤਰਾ ਲਈ ਸਥਾਨਕ KVK ਮਾਹਿਰ ਨਾਲ ਸਲਾਹ ਕਰੋ',
    retry: 'ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ',
    stop: 'ਰੋਕੋ',
    copy: 'ਕਾਪੀ',
    copied: 'ਕਾਪੀ ਹੋ ਗਿਆ',
    sources: 'ਹਵਾਲੇ ਅਤੇ ਸਰੋਤ',
    safetyNotice: 'ਸੁਰੱਖਿਆ ਸੀਮਾ',
    serviceNotice: 'ਸੇਵਾ ਸੂਚਨਾ',
    historical: 'ਇਤਿਹਾਸਕ KCC ਰਿਕਾਰਡ ਸ਼ਾਮਲ (ਤਸਦੀਕਸ਼ੁਦਾ ਨਹੀਂ)',
    newChatLabel: 'ਨਵੀਂ ਗੱਲਬਾਤ ਸ਼ੁਰੂ ਕਰੋ',
    sendLabel: 'ਭੇਜੋ',
    waitingLabel: 'ਜਵਾਬ ਤਿਆਰ ਹੋ ਰਿਹਾ ਹੈ',
    contextToggle: 'ਖੇਤ ਦਾ ਵੇਰਵਾ',
    cropLabel: 'ਫ਼ਸਲ',
    cropPlaceholder: 'ਜਿਵੇਂ: ਝੋਨਾ, ਕਣਕ, ਟਮਾਟਰ',
    stateLabel: 'ਰਾਜ',
    statePlaceholder: 'ਜਿਵੇਂ: ਪੰਜਾਬ, ਹਰਿਆਣਾ',
    seasonLabel: 'ਰੁੱਤ',
    seasonPlaceholder: 'ਜਿਵੇਂ: ਸਾਉਣੀ, ਹਾੜ੍ਹੀ',
    clearContext: 'ਸਾਫ਼ ਕਰੋ',
    capacity: 'AI ਸੇਵਾ ਇਸ ਵੇਲੇ ਵਿਅਸਤ ਹੈ। ਥੋੜ੍ਹੀ ਦੇਰ ਬਾਅਦ ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ।',
    disconnected: 'ਬੈਕਐਂਡ ਨਾਲ ਜੁੜ ਨਹੀਂ ਸਕੇ।',
    notConfigured: 'ਬੈਕਐਂਡ ਜੁੜਿਆ ਹੈ, ਪਰ AI ਕੌਂਫਿਗਰ ਨਹੀਂ ਹੈ।',
    back: 'ਵਾਪਸ',
    addPhoto: 'ਪੱਤੇ ਦੀ ਫੋਟੋ ਜਾਂਚੋ',
    photoMessage: 'ਜਾਂਚ ਲਈ ਪੱਤੇ ਦੀ ਫੋਟੋ ਭੇਜੀ ਗਈ',
    imageCandidates: 'ਸੰਭਾਵੀ ਮਾਡਲ ਲੇਬਲ',
    imageScore: 'ਅਣਪ੍ਰਮਾਣਿਤ ਸਕੋਰ',
    imageDisclaimer: 'ਇਹ ਪੱਕਾ ਨਿਦਾਨ ਨਹੀਂ ਹੈ। ਇਸ ਬਾਰੇ AGROVANTA ਨੂੰ ਪੁੱਛਣ ਲਈ ਹੇਠਾਂ ਕਲਿੱਕ ਕਰੋ।',
    imageEmpty: 'ਕੋਈ ਲੇਬਲ ਨਹੀਂ ਮਿਲਿਆ।',
    imageFileType: 'JPEG, PNG ਜਾਂ BMP ਤਸਵੀਰ ਚੁਣੋ।',
    imageTooLarge: '10 MB ਤੋਂ ਛੋਟੀ ਤਸਵੀਰ ਚੁਣੋ।',
  },
}

const localizedVoice = {
  en: {
    speak: 'Voice',
    stop: 'Stop mic',
    speechLanguage: 'Spoken',
    translate: 'Translate draft',
    translating: 'Translating…',
    translated: 'Translated draft · review before sending',
    restore: 'Original',
    imageAsk: 'Ask AGROVANTA NLP about this candidate',
    transcriptTooLong: 'Voice transcript exceeds the message limit.',
    translationTooLong: 'Translated draft exceeds the message limit.',
    unsupported: 'Voice input is not supported in this browser.',
    error: 'Could not start voice input. Check microphone permissions.',
  },
  bn: {
    speak: 'ভয়েস',
    stop: 'মাইক বন্ধ',
    speechLanguage: 'কথার ভাষা',
    translate: 'খসড়া অনুবাদ',
    translating: 'অনুবাদ হচ্ছে…',
    translated: 'অনূদিত খসড়া',
    restore: 'মূল লেখা',
    imageAsk: 'এই লেবেল সম্পর্কে AGROVANTA-কে জিজ্ঞাসা করুন',
    transcriptTooLong: 'ভয়েস লেখা সীমা ছাড়িয়েছে।',
    translationTooLong: 'অনূদিত খসড়া সীমা ছাড়িয়েছে।',
    unsupported: 'এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়।',
    error: 'মাইক্রোফোন শুরু করা যায়নি।',
  },
  hi: {
    speak: 'आवाज़',
    stop: 'माइक रोकें',
    speechLanguage: 'बोलने की भाषा',
    translate: 'अनुवाद करें',
    translating: 'अनुवाद हो रहा है…',
    translated: 'अनुवादित ड्राफ़्ट',
    restore: 'मूल पाठ',
    imageAsk: 'इस परिणाम के बारे में AGROVANTA से पूछें',
    transcriptTooLong: 'वॉइस संदेश सीमा से बड़ा है।',
    translationTooLong: 'अनुवादित संदेश सीमा से बड़ा है।',
    unsupported: 'इस ब्राउज़र में वॉइस इनपुट उपलब्ध नहीं है।',
    error: 'माइक्रोफ़ोन शुरू नहीं हो सका।',
  },
  te: {
    speak: 'వాయిస్',
    stop: 'మైక్ ఆపు',
    speechLanguage: 'మాట్లాడే భాష',
    translate: 'అనువదించు',
    translating: 'అనువదిస్తోంది…',
    translated: 'అనువదించిన డ్రాఫ్ట్',
    restore: 'అసలు వచనం',
    imageAsk: 'దీని గురించి AGROVANTAను అడగండి',
    transcriptTooLong: 'వాయిస్ వచనం పరిమితిని మించింది.',
    translationTooLong: 'అనువదించిన డ్రాఫ్ట్ పరిమితిని మించింది.',
    unsupported: 'ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్ లేదు.',
    error: 'మైక్రోఫోన్ ప్రారంభం కాలేదు.',
  },
  ta: {
    speak: 'குரல்',
    stop: 'நிறுத்து',
    speechLanguage: 'பேசும் மொழி',
    translate: 'மொழிபெயர்',
    translating: 'மொழிபெயர்க்கிறது…',
    translated: 'மொழிபெயர்க்கப்பட்ட வரைவு',
    restore: 'அசல் உரை',
    imageAsk: 'இதைப் பற்றி AGROVANTA-விடம் கேளுங்கள்',
    transcriptTooLong: 'குரல் உரை வரம்பை மீறுகிறது.',
    translationTooLong: 'மொழிபெயர்ப்பு வரம்பை மீறுகிறது.',
    unsupported: 'இந்த உலாவியில் குரல் உள்ளீடு இல்லை.',
    error: 'மைக்ரோஃபோனைத் தொடங்க முடியவில்லை.',
  },
  pa: {
    speak: 'ਆਵਾਜ਼',
    stop: 'ਮਾਈਕ ਰੋਕੋ',
    speechLanguage: 'ਬੋਲਣ ਦੀ ਭਾਸ਼ਾ',
    translate: 'ਅਨੁਵਾਦ ਕਰੋ',
    translating: 'ਅਨੁਵਾਦ ਹੋ ਰਿਹਾ ਹੈ…',
    translated: 'ਅਨੁਵਾਦਿਤ ਡਰਾਫ਼ਟ',
    restore: 'ਅਸਲ ਲਿਖਤ',
    imageAsk: 'ਇਸ ਬਾਰੇ AGROVANTA ਨੂੰ ਪੁੱਛੋ',
    transcriptTooLong: 'ਆਵਾਜ਼ ਲਿਖਤ ਹੱਦ ਤੋਂ ਵੱਧ ਹੈ।',
    translationTooLong: 'ਅਨੁਵਾਦਿਤ ਡਰਾਫ਼ਟ ਹੱਦ ਤੋਂ ਵੱਧ ਹੈ।',
    unsupported: 'ਇਸ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਆਵਾਜ਼ ਇਨਪੁੱਟ ਨਹੀਂ ਹੈ।',
    error: 'ਮਾਈਕ੍ਰੋਫ਼ੋਨ ਸ਼ੁਰੂ ਨਹੀਂ ਹੋਇਆ।',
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

function sourceUrl(value) {
  if (!value) return null
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null
  } catch {
    return null
  }
}

function isServiceNoticeMessage(text = '') {
  const lower = text.toLowerCase()
  return (
    lower.includes('capacity') ||
    lower.includes('took too long') ||
    lower.includes('timed out') ||
    lower.includes('temporarily unavailable') ||
    lower.includes('not configured') ||
    lower.includes('could not connect')
  )
}

function displaySafetyNotice(notice, copy) {
  if (!notice) return notice
  const lower = notice.toLowerCase()
  if (lower.includes('temporarily at capacity')) {
    return copy.capacity
  }
  if (lower.includes('took too long') || lower.includes('timed out')) {
    return copy.timeout
  }
  return notice
}

function formatIntentBadge(nlpMeta) {
  if (!nlpMeta) return null
  const parts = []
  if (nlpMeta.topic && nlpMeta.topic !== 'general_agriculture') {
    parts.push(nlpMeta.topic.replace(/_/g, ' '))
  }
  if (nlpMeta.detected_crops?.length) {
    parts.push(nlpMeta.detected_crops.join(', '))
  }
  if (nlpMeta.is_follow_up) {
    parts.push('follow-up')
  }
  return parts.length ? parts.join(' · ') : null
}

export default function AskAgrovanta() {
  const navigate = useNavigate()
  const { language, setLanguage } = useLanguage()
  const copy = localizedChat[language] || localizedChat.en
  const voiceCopy = localizedVoice[language] || localizedVoice.en
  const starterPrompts = topicPromptsByLanguage[language] || topicPromptsByLanguage.en

  const [query, setQuery] = useState('')
  const [speechLanguage, setSpeechLanguage] = useState(language)
  const [turns, setTurns] = useState([])
  const [context, setContext] = useState({ crop: '', state: '', district: '', season: '' })
  const [showContextBar, setShowContextBar] = useState(false)
  const [nextContextField, setNextContextField] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isTranslating, setIsTranslating] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [voiceError, setVoiceError] = useState('')
  const [translationError, setTranslationError] = useState('')
  const [translatedDraft, setTranslatedDraft] = useState(null)
  const [streamedAnswer, setStreamedAnswer] = useState('')
  const [serviceStatus, setServiceStatus] = useState('connecting')
  const [copiedTurnIndex, setCopiedTurnIndex] = useState(null)

  const composerRef = useRef(null)
  const imageInputRef = useRef(null)
  const imagePreviewUrlsRef = useRef(new Set())
  const recognitionRef = useRef(null)
  const abortControllerRef = useRef(null)
  const queryRef = useRef('')
  const transcriptEndRef = useRef(null)

  const activeContextCount = useMemo(
    () => [context.crop, context.state, context.season].filter((v) => v.trim()).length,
    [context],
  )

  useEffect(() => {
    setSpeechLanguage(language)
  }, [language])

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
    abortControllerRef.current?.abort()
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
    setTranslatedDraft(null)
    composerRef.current?.focus()
  }

  function stopGeneration() {
    abortControllerRef.current?.abort()
  }

  function returnToPreviousPage() {
    navigate(window.history.state?.idx > 0 ? -1 : '/')
  }

  function copyAnswerText(text, index) {
    if (!text) return
    navigator.clipboard?.writeText(text).then(() => {
      setCopiedTurnIndex(index)
      setTimeout(() => setCopiedTurnIndex((current) => (current === index ? null : current)), 1800)
    }).catch(() => {})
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
      `Can you explain this condition in general terms and what field symptoms I should verify?${cropNote}`,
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
    setTranslatedDraft(null)
    setIsSubmitting(true)
    setStreamedAnswer('')
    if (nextContextField) setContext(requestContext)
    setNextContextField(null)

    const controller = new AbortController()
    abortControllerRef.current = controller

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
        signal: controller.signal,
      })

      if (response.nlp_metadata) {
        setContext((prev) => ({
          ...prev,
          crop: prev.crop || response.nlp_metadata.detected_crops?.[0] || '',
          season: prev.season || response.nlp_metadata.detected_seasons?.[0] || '',
        }))
      }

      setTurns((current) => current.map((turn, index) => (
        index === turnIndex ? { ...turn, response, error: null, assistantTime: Date.now() } : turn
      )))
      setNextContextField(response.next_context_field || null)
    } catch (requestError) {
      if (requestError?.name === 'AbortError') {
        setTurns((current) => current.map((turn, index) => (
          index === turnIndex
            ? {
                ...turn,
                response: streamedAnswer
                  ? { answer: streamedAnswer, answer_source: 'ai_general', answer_language: language }
                  : null,
                error: streamedAnswer ? null : 'Generation stopped.',
                assistantTime: Date.now(),
              }
            : turn
        )))
      } else {
        setTurns((current) => current.map((turn, index) => (
          index === turnIndex ? { ...turn, error: requestError.message, assistantTime: Date.now() } : turn
        )))
      }
    } finally {
      abortControllerRef.current = null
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
    <section className="agro-desk-shell" aria-label="AGROVANTA Farmer NLP Assistant">
      <header className="agro-desk-topbar">
        <div className="agro-desk-topbar-left">
          <button
            className="agro-desk-icon-btn"
            type="button"
            onClick={returnToPreviousPage}
            aria-label={copy.back}
            title={copy.back}
          >
            <ArrowLeft size={18} />
            <span>{copy.back}</span>
          </button>

          <Link to="/" className="agro-desk-identity" aria-label="AGROVANTA home">
            <span className="agro-desk-logo-wrap"><BrandLogo className="agro-desk-logo" /></span>
            <div>
              <strong>AGROVANTA</strong>
              <small>{copy.subtitle}</small>
            </div>
          </Link>
        </div>

        <div className="agro-desk-topbar-right">
          <div className={`agro-desk-status is-${serviceStatus}`} role="status">
            <span className="agro-desk-status-dot" />
            <span>{statusText}</span>
          </div>

          <button
            className={`agro-desk-context-btn ${showContextBar || activeContextCount > 0 ? 'is-active' : ''}`}
            type="button"
            onClick={() => setShowContextBar((v) => !v)}
          >
            <SlidersHorizontal size={15} />
            <span>{copy.contextToggle}</span>
            {activeContextCount > 0 && <em>{activeContextCount}</em>}
          </button>

          <button
            className="agro-desk-new-btn"
            type="button"
            onClick={startNewConversation}
            disabled={isSubmitting}
            aria-label={copy.newChatLabel}
          >
            <Plus size={16} />
            <span>{copy.newChat}</span>
          </button>
        </div>
      </header>

      {(showContextBar || activeContextCount > 0) && (
        <div className="agro-desk-context-strip">
          <div className="agro-desk-context-inner">
            <label>
              <Leaf size={14} />
              <span>{copy.cropLabel}</span>
              <input
                type="text"
                value={context.crop}
                placeholder={copy.cropPlaceholder}
                onChange={(e) => setContext((prev) => ({ ...prev, crop: e.target.value }))}
              />
            </label>
            <label>
              <MapPin size={14} />
              <span>{copy.stateLabel}</span>
              <input
                type="text"
                value={context.state}
                placeholder={copy.statePlaceholder}
                onChange={(e) => setContext((prev) => ({ ...prev, state: e.target.value }))}
              />
            </label>
            <label>
              <Sparkles size={14} />
              <span>{copy.seasonLabel}</span>
              <input
                type="text"
                value={context.season}
                placeholder={copy.seasonPlaceholder}
                onChange={(e) => setContext((prev) => ({ ...prev, season: e.target.value }))}
              />
            </label>
            {activeContextCount > 0 && (
              <button
                type="button"
                className="agro-desk-context-clear"
                onClick={() => setContext({ crop: '', state: '', district: '', season: '' })}
              >
                <X size={13} /> {copy.clearContext}
              </button>
            )}
          </div>
        </div>
      )}

      <main className="agro-desk-stream">
        <div className="agro-desk-stream-inner">
          {turns.length === 0 && (
            <div className="agro-desk-hero">
              <span className="agro-desk-hero-pill">
                <Sparkles size={14} /> {copy.welcomeBadge}
              </span>
              <h1>{copy.welcome}</h1>
              <p>{copy.welcomeNote}</p>

              <div className="agro-desk-prompt-grid" aria-label="Suggested agricultural questions">
                {starterPrompts.map((item) => (
                  <button
                    key={item.text}
                    type="button"
                    className="agro-desk-prompt-card"
                    onClick={() => void sendQuestion(item.text)}
                  >
                    <span className="agro-desk-prompt-cat">{item.category}</span>
                    <strong>{item.text}</strong>
                  </button>
                ))}
              </div>
            </div>
          )}

          {turns.map((turn, index) => {
            const isImageTurn = turn.kind === 'image'
            const answer = turn.response?.answer?.trim()
            const safetyNotice = turn.response?.safety_notice
            const serviceNotice = isServiceNoticeMessage(safetyNotice || turn.error || '')
            const isLatestPending = isSubmitting && index === turns.length - 1
            const showStream = isLatestPending && streamedAnswer
            const intentTag = formatIntentBadge(turn.response?.nlp_metadata)
            const renderedText = answer || (showStream ? streamedAnswer : '')

            return (
              <article className="agro-desk-turn" key={`${index}-${turn.userTime}`}>
                <div className="agro-desk-query-row">
                  <div className="agro-desk-query-card">
                    {turn.photoUrl && (
                      <img className="agro-desk-query-photo" src={turn.photoUrl} alt="Uploaded leaf for screening" />
                    )}
                    <p>{turn.question}</p>
                    <div className="agro-desk-query-meta">
                      {turn.photoName && <span>{turn.photoName}</span>}
                      <time>{messageTime(turn.userTime)}</time>
                    </div>
                  </div>
                </div>

                <div className="agro-desk-response-row">
                  <div className="agro-desk-response-avatar" aria-hidden="true">
                    <BrandLogo className="agro-desk-response-logo" />
                  </div>

                  <div className="agro-desk-response-card">
                    <div className="agro-desk-response-head">
                      <span className="agro-desk-response-author">AGROVANTA</span>
                      {intentTag && <span className="agro-desk-nlp-tag">{intentTag}</span>}
                      {(turn.response?.answer_source === 'abstained' || (!answer && turn.error)) && (
                        <span className="agro-desk-caution-tag">
                          {serviceNotice ? copy.serviceNotice : copy.safetyNotice}
                        </span>
                      )}
                      {renderedText && !isLatestPending && (
                        <button
                          type="button"
                          className="agro-desk-copy-btn"
                          onClick={() => copyAnswerText(renderedText, index)}
                          title={copy.copy}
                        >
                          {copiedTurnIndex === index ? <Check size={14} /> : <Copy size={14} />}
                          <span>{copiedTurnIndex === index ? copy.copied : copy.copy}</span>
                        </button>
                      )}
                    </div>

                    <div className="agro-desk-response-body">
                      {turn.imagePending ? (
                        <span className="assistant-chat-typing" aria-label="Analyzing the image"><i /><i /><i /></span>
                      ) : isImageTurn && turn.imageError ? (
                        <p className="agro-desk-error-text">{turn.imageError}</p>
                      ) : isImageTurn && turn.imageResult ? (
                        <div className="assistant-chat-image-result">
                          <strong>{copy.imageCandidates}</strong>
                          {turn.imageResult.top_k?.length ? (
                            <ul>
                              {turn.imageResult.top_k.map((candidate) => (
                                <li key={`${candidate.class_index}-${candidate.label}`}>
                                  <span>{candidate.label}</span>
                                  <small>{Number(candidate.score).toFixed(3)} · {copy.imageScore}</small>
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <p>{copy.imageEmpty}</p>
                          )}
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
                      ) : renderedText ? (
                        <AssistantMarkdown text={renderedText} />
                      ) : isLatestPending ? (
                        <span className="assistant-chat-typing" aria-label="AGROVANTA is responding">
                          <i /><i /><i />
                        </span>
                      ) : turn.error ? (
                        <p className="agro-desk-error-text">{displaySafetyNotice(turn.error, copy)}</p>
                      ) : safetyNotice ? (
                        <p>{displaySafetyNotice(safetyNotice, copy)}</p>
                      ) : turn.response?.follow_up_questions?.[0] ? (
                        <p>{turn.response.follow_up_questions[0]}</p>
                      ) : (
                        <p>No answer was returned for this question.</p>
                      )}
                    </div>

                    {turn.response?.historical_references?.length > 0 && (
                      <p className="agro-desk-historical-note">
                        <BookOpen size={13} /> {copy.historical}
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
                      <div className="agro-desk-followups">
                        {turn.response.follow_up_questions.map((followUp) => (
                          <button
                            key={followUp}
                            type="button"
                            disabled={isSubmitting}
                            onClick={() => void sendQuestion(followUp)}
                          >
                            {followUp}
                          </button>
                        ))}
                      </div>
                    )}

                    <div className="agro-desk-response-foot">
                      {(turn.error || (turn.response?.answer_source === 'abstained' && serviceNotice)) && !isSubmitting && !isImageTurn && (
                        <button className="assistant-chat-retry" type="button" onClick={() => void sendQuestion(turn.question, index)}>
                          {copy.retry}
                        </button>
                      )}
                      {turn.imageError && turn.photoFile && !isSubmitting && (
                        <button className="assistant-chat-retry" type="button" onClick={() => void retryPlantImage(index)}>
                          {copy.retry}
                        </button>
                      )}
                      {!isLatestPending && (
                        <time className="agro-desk-time">{messageTime(turn.assistantTime || turn.userTime)}</time>
                      )}
                    </div>
                  </div>
                </div>
              </article>
            )
          })}
          <div ref={transcriptEndRef} />
        </div>
      </main>

      <footer className="agro-desk-dock">
        <form className="agro-desk-composer-card" onSubmit={submitQuestion}>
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

          <div className="agro-desk-input-wrap">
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
              rows={2}
              aria-label="Your message"
            />
          </div>

          <div className="agro-desk-toolbar">
            <div className="agro-desk-toolbar-left">
              <label className="assistant-chat-language" htmlFor="assistant-language" title={copy.replyLanguage}>
                <Languages size={15} />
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
                className="assistant-chat-tool-button"
                type="button"
                onClick={() => imageInputRef.current?.click()}
                disabled={isSubmitting}
                aria-label={copy.addPhoto}
                title={copy.addPhoto}
              >
                <ImagePlus size={15} />
                <span>Photo</span>
              </button>
              <input
                ref={imageInputRef}
                className="assistant-chat-file-input"
                type="file"
                accept="image/jpeg,image/png,image/bmp"
                onChange={submitPlantImage}
                aria-label={copy.addPhoto}
              />

              <button
                className={`assistant-chat-tool-button ${isRecording ? 'is-recording' : ''}`}
                type="button"
                onClick={toggleVoiceInput}
                disabled={isSubmitting || isTranslating}
                aria-label={isRecording ? voiceCopy.stop : voiceCopy.speak}
              >
                {isRecording ? <Square size={14} /> : <Mic size={15} />}
                <span>{isRecording ? voiceCopy.stop : voiceCopy.speak}</span>
              </button>

              {speechLanguage !== language && (
                <button
                  className="assistant-chat-tool-button"
                  type="button"
                  onClick={() => void translateDraft()}
                  disabled={!query.trim() || isSubmitting || isTranslating}
                >
                  {isTranslating ? <LoaderCircle className="assistant-chat-send-spinner" size={14} /> : <Languages size={15} />}
                  <span>{isTranslating ? voiceCopy.translating : voiceCopy.translate}</span>
                </button>
              )}

              {translatedDraft && (
                <>
                  <span className="assistant-chat-translation-note" role="status">{voiceCopy.translated}</span>
                  <button className="assistant-chat-tool-button" type="button" onClick={restoreOriginalDraft}>
                    <span>{voiceCopy.restore}</span>
                  </button>
                </>
              )}
            </div>

            <div className="agro-desk-toolbar-right">
              <span className="agro-desk-char-count">{query.length}/{MAX_QUESTION_LENGTH}</span>
              {isSubmitting ? (
                <button
                  className="agro-desk-stop-btn"
                  type="button"
                  onClick={stopGeneration}
                  aria-label={copy.stop}
                >
                  <StopCircle size={17} />
                  <span>{copy.stop}</span>
                </button>
              ) : (
                <button
                  className="agro-desk-send-btn"
                  type="submit"
                  disabled={!query.trim()}
                  aria-label={copy.sendLabel}
                >
                  <span>{copy.sendLabel}</span>
                  <Send size={16} />
                </button>
              )}
            </div>
          </div>

          {voiceError && <p className="assistant-chat-tool-error" role="alert">{voiceError}</p>}
          {translationError && <p className="assistant-chat-tool-error" role="alert">{translationError}</p>}
        </form>
        <p className="assistant-chat-safety"><AlertTriangle size={13} /> {copy.safety}</p>
      </footer>
    </section>
  )
}