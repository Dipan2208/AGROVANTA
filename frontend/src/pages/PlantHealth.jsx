import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  Camera,
  CheckCheck,
  Download,
  ImagePlus,
  Languages,
  Leaf,
  LoaderCircle,
  Menu,
  Mic,
  Plus,
  Search,
  Send,
  Settings,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react'
import BrandLogo from '../components/common/BrandLogo'
import { supportedLanguages, useLanguage } from '../context/LanguageContext'
import { analyzeCropDoctor, checkHealth, getInferenceStats, predictPlantImage } from '../services/api'
import { CROP_DOCTOR_KNOWLEDGE } from '../data/agriculture/cropDoctorKnowledge'

const MAX_SIZE = 10 * 1024 * 1024
const SUPPORTED_TYPES = ['image/jpeg', 'image/png', 'image/bmp']
const UNCERTAINTY_SCORE_CEILING = 0.55

const cropDoctorCopy = {
  en: {
    title: 'Crop Doctor',
    subtitle: 'Plant health image screening',
    new: 'New consultation',
    search: 'Search consultations',
    placeholder: 'Describe the plant symptom...',
    online: 'Image model ready • add a photo or description',
    welcome: 'How can I help with this plant?',
    welcomeNote: 'Add a clear photo of the leaf, stem, root or fruit. The current model returns candidate labels—not a confirmed diagnosis.',
    part: 'Which plant part is affected?',
    stage: 'What growth stage is the crop in?',
    spread: 'How is the issue spread?',
    weather: 'What are the local field conditions?',
    upload: 'Upload photo',
    camera: 'Take photo',
    remove: 'Remove photo',
    analyse: 'Screen plant image',
    candidates: 'Model candidate labels',
    disclaimer: 'Not a diagnosis or treatment recommendation. Scores are uncalibrated and field conditions may differ.',
    lowConfidenceNote: 'Uncalibrated model signal: softmax percentages are uncalibrated and may reflect background or look-alike lesions rather than a confirmed diagnosis or out-of-distribution check. Confirm symptoms in the field with a local KVK or agricultural specialist.',
    qualityDark: 'Image appears dark/low-light; retake in bright daylight for clearer lesion detail.',
    qualitySoft: 'Image appears soft or low-resolution; capture a sharper close-up of the affected leaf.',
    noFile: 'Add a plant image before screening.',
    unsupported: 'Choose a JPG, JPEG, PNG or BMP image.',
    tooLarge: 'Choose an image smaller than 10 MB.',
    modelReady: 'Model ready',
    modelUnavailable: 'Model unavailable',
    export: 'Export consultation',
    exported: 'Consultation exported',
    voice: 'Voice input',
    stopVoice: 'Stop voice input',
    listen: 'Listen',
    stopListen: 'Stop listening',
    typing: 'Analysing image...',
    noPhoto: 'No photo',
    attached: 'Plant photo attached',
    engine: 'Screening engine',
    engineNote: 'Uses the existing AGROVANTA backend. Image analysis calls the verified 38-class plant model. Gemini credentials remain configured on the server.',
    localMode: 'Backend image engine',
    close: 'Close',
  },
  bn: {
    title: 'ক্রপ ডক্টর',
    subtitle: 'উদ্ভিদের স্বাস্থ্য ছবি পরীক্ষা',
    new: 'নতুন পরামর্শ',
    search: 'পরামর্শ খুঁজুন',
    placeholder: 'উদ্ভিদের লক্ষণ লিখুন...',
    online: 'মডেল প্রস্তুত • ছবি বা বিবরণ দিন',
    welcome: 'এই উদ্ভিদের কীভাবে সাহায্য করতে পারি?',
    welcomeNote: 'পাতা, কান্ড, শিকড় বা ফলের পরিষ্কার ছবি দিন। মডেল নিশ্চিত রোগনির্ণয় নয়, সম্ভাব্য লেবেল দেয়।',
    part: 'কোন অংশ আক্রান্ত?',
    stage: 'ফসল কোন বৃদ্ধির পর্যায়ে?',
    spread: 'সমস্যাটি কীভাবে ছড়িয়েছে?',
    weather: 'ক্ষেতের স্থানীয় পরিস্থিতি কেমন?',
    upload: 'ছবি আপলোড',
    camera: 'ছবি তুলুন',
    remove: 'ছবি সরান',
    analyse: 'উদ্ভিদ ছবি পরীক্ষা',
    candidates: 'মডেলের সম্ভাব্য লেবেল',
    disclaimer: 'রোগনির্ণয় বা চিকিৎসার পরামর্শ নয়। স্কোর ক্যালিব্রেটেড নয় এবং মাঠের অবস্থায় ভিন্নতা হতে পারে।',
    lowConfidenceNote: 'অ-ক্যালিব্রেটেড মডেল সংকেত: শতকরা স্কোর ক্যালিব্রেটেড নয়; পটভূমি বা কাছাকাছি লক্ষণের কারণে ভুল লেবেল আসতে পারে। সিদ্ধান্তের আগে স্থানীয় KVK বা বিশেষজ্ঞের পরামর্শ নিন।',
    qualityDark: 'ছবিটি অন্ধকার মনে হচ্ছে; স্পষ্ট লক্ষণের জন্য দিনের আলোয় ছবি তুলুন।',
    qualitySoft: 'ছবিটি ঝাপসা বা কম রেজোলিউশনের মনে হচ্ছে; পাতার আরও স্পষ্ট ছবি নিন।',
    noFile: 'পরীক্ষার আগে উদ্ভিদের ছবি দিন।',
    unsupported: 'JPG, JPEG, PNG বা BMP ছবি বেছে নিন।',
    tooLarge: '১০ MB-এর ছোট ছবি বেছে নিন।',
    modelReady: 'মডেল প্রস্তুত',
    modelUnavailable: 'মডেল অনুপলভ্য',
    export: 'পরামর্শ রপ্তানি',
    exported: 'পরামর্শ রপ্তানি হয়েছে',
    voice: 'কণ্ঠ ইনপুট',
    stopVoice: 'কণ্ঠ ইনপুট বন্ধ',
    listen: 'শুনুন',
    stopListen: 'শোনা বন্ধ',
    typing: 'ছবি বিশ্লেষণ হচ্ছে...',
    noPhoto: 'ছবি নেই',
    attached: 'উদ্ভিদের ছবি সংযুক্ত',
  },
  hi: {
    title: 'क्रॉप डॉक्टर',
    subtitle: 'पौध स्वास्थ्य तस्वीर स्क्रीनिंग',
    new: 'नई सलाह',
    search: 'सलाह खोजें',
    placeholder: 'पौधे के लक्षण लिखें...',
    online: 'मॉडल तैयार • फोटो या विवरण दें',
    welcome: 'इस पौधे में मैं कैसे मदद करूँ?',
    welcomeNote: 'पत्ती, तना, जड़ या फल की स्पष्ट फोटो दें। मॉडल पुष्टि निदान नहीं, संभावित लेबल देता है।',
    part: 'कौन सा हिस्सा प्रभावित है?',
    stage: 'फसल किस वृद्धि अवस्था में है?',
    spread: 'समस्या कैसे फैली है?',
    weather: 'खेत की स्थानीय स्थिति कैसी है?',
    upload: 'फोटो अपलोड करें',
    camera: 'फोटो लें',
    remove: 'फोटो हटाएँ',
    analyse: 'पौधे की तस्वीर जाँचें',
    candidates: 'मॉडल के संभावित लेबल',
    disclaimer: 'निदान या उपचार सलाह नहीं। स्कोर अप्रमाणित हैं और खेत की स्थिति भिन्न हो सकती है।',
    lowConfidenceNote: 'अ-कैलिब्रेटेड मॉडल संकेत: प्रतिशत स्कोर अप्रमाणित हैं; बैकग्राउंड या मिलते-जुलते लक्षणों के कारण यह पुष्टि निदान नहीं है। कार्रवाई से पहले स्थानीय KVK या विशेषज्ञ से सलाह लें।',
    qualityDark: 'तस्वीर कम रोशनी में ली गई लगती है; स्पष्ट विवरण के लिए तेज़ रोशनी में फोटो लें।',
    qualitySoft: 'तस्वीर धुंधली या कम रिज़ॉल्यूशन की लगती है; प्रभावित पत्ती की साफ़ फोटो लें।',
    noFile: 'जाँच से पहले पौधे की फोटो दें।',
    unsupported: 'JPG, JPEG, PNG या BMP तस्वीर चुनें।',
    tooLarge: '10 MB से छोटी तस्वीर चुनें।',
    modelReady: 'मॉडल तैयार',
    modelUnavailable: 'मॉडल अनुपलब्ध',
    export: 'सलाह निर्यात करें',
    exported: 'सलाह निर्यात हुई',
    voice: 'वॉइस इनपुट',
    stopVoice: 'वॉइस रोकें',
    listen: 'सुनें',
    stopListen: 'सुनना रोकें',
    typing: 'तस्वीर का विश्लेषण…',
    noPhoto: 'फोटो नहीं',
    attached: 'पौधे की फोटो जुड़ी',
  },
  te: {
    title: 'క్రాప్ డాక్టర్',
    subtitle: 'మొక్క ఆరోగ్య చిత్ర పరీక్ష',
    new: 'కొత్త సంప్రదింపు',
    search: 'సంప్రదింపులు వెతకండి',
    placeholder: 'మొక్క లక్షణం టైప్ చేయండి...',
    online: 'మోడల్ సిద్ధం • ఫోటో లేదా వివరాలు ఇవ్వండి',
    welcome: 'ఈ మొక్కలో ఏంలో సహాయం కావాలి?',
    welcomeNote: 'ఆకు, కాండం, వేర్లు లేదా పండు స్పష్టమైన ఫోటో ఇవ్వండి. ఇది నిర్ధారణ కాదు; మోడల్ సూచించిన లేబుళ్లు మాత్రమే.',
    part: 'ఏ భాగం ప్రభావితమైంది?',
    stage: 'పంట ఏ ఎదుగుదల దశలో ఉంది?',
    spread: 'సమస్య ఎలా వ్యాపించింది?',
    weather: 'క్షేత్ర పరిస్థితులు ఏంటి?',
    upload: 'ఫోటో అప్‌లోడ్',
    camera: 'ఫోటో తీయండి',
    remove: 'ఫోటో తొలగించండి',
    analyse: 'మొక్క చిత్రాన్ని పరీక్షించండి',
    candidates: 'మోడల్ సూచించిన లేబుళ్లు',
    disclaimer: 'నిర్ధారణ లేదా చికిత్స సలహా కాదు. స్కోర్లు క్రమాంకితమైనవి కాదు.',
    lowConfidenceNote: 'క్రమాంకితం కాని మోడల్ సంకేతం: శాతం స్కోర్లు క్రమాంకితమైనవి కావు; నేపథ్యం లేదా పోలిక ఉన్న లక్షణాల వల్ల ఇది నిర్ధారణ కాదు. నిర్ధారణ కోసం స్థానిక KVK లేదా నిపుణులను సంప్రదించండి.',
    qualityDark: 'ఫోటో తక్కువ వెలుతురులో ఉన్నట్లుంది; స్పష్టమైన ఫోటో కోసం పగటి వెలుతురులో తీయండి.',
    qualitySoft: 'ఫోటో కొంత అస్పష్టంగా ఉంది; ఆకు మచ్చలు స్పష్టంగా కనిపించేలా ఫోటో తీయండి.',
    noFile: 'పరీక్షకు ముందు మొక్క ఫోటో ఇవ్వండి.',
    unsupported: 'JPG, JPEG, PNG లేదా BMP చిత్రాన్ని ఎంచుకోండి.',
    tooLarge: '10 MB కంటే చిన్న చిత్రాన్ని ఎంచుకోండి.',
    modelReady: 'మోడల్ సిద్ధం',
    modelUnavailable: 'మోడల్ అందుబాటులో లేదు',
    export: 'సంప్రదింపు ఎగుమతి',
    exported: 'సంప్రదింపు ఎగుమతి అయింది',
    voice: 'వాయిస్ ఇన్‌పుట్',
    stopVoice: 'వాయిస్ ఆపు',
    listen: 'వినండి',
    stopListen: 'వినడం ఆపు',
    typing: 'చిత్రాన్ని విశ్లేషిస్తోంది...',
    noPhoto: 'ఫోటో లేదు',
    attached: 'మొక్క ఫోటో జోడించబడింది',
  },
  ta: {
    title: 'பயிர் மருத்துவர்',
    subtitle: 'தாவர சுகாதார படம் ஆய்வு',
    new: 'புதிய ஆலோசனை',
    search: 'ஆலோசனையைத் தேடு',
    placeholder: 'தாவர அறிகுறியை உள்ளிடவும்...',
    online: 'மாதிரி தயார் • புகைப்படம் அல்லது விவரம் அளிக்கவும்',
    welcome: 'இந்தத் தாவரத்தில் எப்படி உதவலாம்?',
    welcomeNote: 'இலை, தண்டு, வேர் அல்லது கனி பற்றிய தெளிவான படம் தரவும். இது உறுதியான நோயறிதல் அல்ல.',
    part: 'எந்த பகுதி பாதிக்கப்பட்டது?',
    stage: 'பயிர் எந்த வளர்ச்சி நிலையில் உள்ளது?',
    spread: 'சிக்கல் எவ்வாறு பரவியுள்ளது?',
    weather: 'வயல் சூழ்நிலை என்ன?',
    upload: 'புகைப்படம் ஏற்று',
    camera: 'புகைப்படம் எடு',
    remove: 'புகைப்படத்தை நீக்கு',
    analyse: 'தாவரப் படம் ஆய்வு',
    candidates: 'மாதிரி சாத்தியமான குறிச்சொற்கள்',
    disclaimer: 'நோயறிதலோ சிகிச்சை ஆலோசனையோ அல்ல. மதிப்பெண்கள் உறுதிப்படுத்தப்படவில்லை.',
    lowConfidenceNote: 'அளவீடு செய்யப்படாத மாதிரி குறிப்பு: சதவீத மதிப்பெண்கள் உறுதிப்படுத்தப்படவில்லை; பின்னணி அல்லது ஒத்த அறிகுறிகளால் இது உறுதியான நோயறிதல் அல்ல. உள்ளூர் KVK நிபுணரை அணுகவும்.',
    qualityDark: 'படம் குறைந்த வெளிச்சத்தில் உள்ளது; தெளிவான படத்திற்கு பகல் வெளிச்சத்தில் எடுக்கவும்.',
    qualitySoft: 'படம் சற்று மங்கலாக உள்ளது; இலையின் தெளிவான படத்தை எடுக்கவும்.',
    noFile: 'ஆய்வுக்கு முன் தாவரப் படம் தரவும்.',
    unsupported: 'JPG, JPEG, PNG அல்லது BMP படத்தைத் தேர்வுசெய்க.',
    tooLarge: '10 MB-க்கும் குறைவான படத்தைத் தேர்வுசெய்க.',
    modelReady: 'மாதிரி தயார்',
    modelUnavailable: 'மாதிரி இல்லை',
    export: 'ஆலோசனையை ஏற்று',
    exported: 'ஆலோசனை ஏற்றப்பட்டது',
    voice: 'குரல் உள்ளீடு',
    stopVoice: 'குரல் உள்ளீட்டை நிறுத்து',
    listen: 'கேளுங்கள்',
    stopListen: 'கேட்பதை நிறுத்து',
    typing: 'படத்தை ஆய்வு செய்கிறது...',
    noPhoto: 'புகைப்படம் இல்லை',
    attached: 'தாவர புகைப்படம் இணைக்கப்பட்டது',
  },
  pa: {
    title: 'ਫ਼ਸਲ ਡਾਕਟਰ',
    subtitle: 'ਪੌਦੇ ਦੀ ਸਿਹਤ ਤਸਵੀਰ ਜਾਂਚ',
    new: 'ਨਵੀਂ ਸਲਾਹ',
    search: 'ਸਲਾਹ ਖੋਜੋ',
    placeholder: 'ਪੌਦੇ ਦਾ ਲੱਛਣ ਲਿਖੋ...',
    online: 'ਮਾਡਲ ਤਿਆਰ • ਫ਼ੋਟੋ ਜਾਂ ਵੇਰਵਾ ਦਿਓ',
    welcome: 'ਇਸ ਪੌਦੇ ਵਿੱਚ ਕਿਵੇਂ ਮਦਦ ਕਰਾਂ?',
    welcomeNote: 'ਪੱਤੇ, ਤਨਾ, ਜੜ੍ਹ ਜਾਂ ਫਲ ਦੀ ਸਾਫ਼ ਤਸਵੀਰ ਦਿਓ। ਇਹ ਪੱਕਾ ਨਿਦਾਨ ਨਹੀਂ, ਸਿਰਫ਼ ਸੰਭਾਵੀ ਲੇਬਲ ਹੈ।',
    part: 'ਕਿਹੜਾ ਹਿੱਸਾ ਪ੍ਰਭਾਵਿਤ ਹੈ?',
    stage: 'ਫ਼ਸਲ ਕਿਸ ਵਿਕਾਸ ਪੜਾਅ ਵਿੱਚ ਹੈ?',
    spread: 'ਸਮੱਸਿਆ ਕਿਵੇਂ ਫੈਲੀ?',
    weather: 'ਖੇਤ ਦੀ ਸਥਾਨਕ ਹਾਲਤ ਕਿਵੇਂ ਹੈ?',
    upload: 'ਤਸਵੀਰ ਅੱਪਲੋਡ',
    camera: 'ਤਸਵੀਰ ਲਵੋ',
    remove: 'ਤਸਵੀਰ ਹਟਾਓ',
    analyse: 'ਪੌਦੇ ਦੀ ਤਸਵੀਰ ਜਾਂਚੋ',
    candidates: 'ਮਾਡਲ ਦੇ ਸੰਭਾਵੀ ਲੇਬਲ',
    disclaimer: 'ਨਿਦਾਨ ਜਾਂ ਇਲਾਜ ਦੀ ਸਲਾਹ ਨਹੀਂ। ਸਕੋਰ ਅਣਪ੍ਰਮਾਣਿਤ ਹਨ।',
    lowConfidenceNote: 'ਅਣ-ਕੈਲੀਬ੍ਰੇਟਿਡ ਮਾਡਲ ਸੰਕੇਤ: ਪ੍ਰਤੀਸ਼ਤ ਸਕੋਰ ਅਣਪ੍ਰਮਾਣਿਤ ਹਨ; ਪਿਛੋਕੜ ਜਾਂ ਮਿਲਦੇ-ਜੁਲਦੇ ਲੱਛਣਾਂ ਕਰਕੇ ਇਹ ਪੱਕਾ ਨਿਦਾਨ ਨਹੀਂ ਹੈ। ਫ਼ੈਸਲੇ ਤੋਂ ਪਹਿਲਾਂ KVK ਜਾਂ ਮਾਹਿਰ ਨਾਲ ਸਲਾਹ ਕਰੋ।',
    qualityDark: 'ਤਸਵੀਰ ਘੱਟ ਰੋਸ਼ਨੀ ਵਿੱਚ ਲੱਗਦੀ ਹੈ; ਸਪਸ਼ਟ ਵੇਰਵੇ ਲਈ ਦਿਨ ਦੀ ਰੋਸ਼ਨੀ ਵਿੱਚ ਫ਼ੋਟੋ ਲਵੋ।',
    qualitySoft: 'ਤਸਵੀਰ ਧੁੰਦਲੀ ਲੱਗਦੀ ਹੈ; ਪੱਤੇ ਦੀ ਸਾਫ਼ ਫ਼ੋਟੋ ਲਵੋ।',
    noFile: 'ਜਾਂਚ ਤੋਂ ਪਹਿਲਾਂ ਪੌਦੇ ਦੀ ਫ਼ੋਟੋ ਦਿਓ।',
    unsupported: 'JPG, JPEG, PNG ਜਾਂ BMP ਤਸਵੀਰ ਚੁਣੋ।',
    tooLarge: '10 MB ਤੋਂ ਛੋਟੀ ਤਸਵੀਰ ਚੁਣੋ।',
    modelReady: 'ਮਾਡਲ ਤਿਆਰ',
    modelUnavailable: 'ਮਾਡਲ ਉਪਲਬਧ ਨਹੀਂ',
    export: 'ਸਲਾਹ ਬਾਹਰ ਲਵੋ',
    exported: 'ਸਲਾਹ ਬਾਹਰ ਨਿਕਲੀ',
    voice: 'ਆਵਾਜ਼ ਇਨਪੁੱਟ',
    stopVoice: 'ਆਵਾਜ਼ ਰੋਕੋ',
    listen: 'ਸੁਣੋ',
    stopListen: 'ਸੁਣਨਾ ਰੋਕੋ',
    typing: 'ਤਸਵੀਰ ਦਾ ਵਿਸ਼ਲੇਸ਼ਣ…',
    noPhoto: 'ਫ਼ੋਟੋ ਨਹੀਂ',
    attached: 'ਪੌਦੇ ਦੀ ਫ਼ੋਟੋ ਲੱਗੀ',
  },
}

const SEPTORIA_REFERENCE = {
  disease: 'Septoria Leaf Spot (Septoria lycopersici) — Unconfirmed Candidate',
  organic: 'Remove lower infected leaves carefully without shaking spores onto upper foliage; maintain spacing for airflow and avoid overhead watering late in the day.',
  chemical: 'If confirmed as Septoria leaf spot locally, follow current label recommendations for protectant fungicides (such as mancozeb or copper-based options where approved) and rotate modes of action.',
  prevention: 'Use clean transplants, rotate nightshade crops (tomato, potato, brinjal, pepper) out of the plot for 2–3 years, and clear crop debris after harvest.',
}

function formatLabel(label) {
  return label
    .replaceAll('___', ' — ')
    .replaceAll('_', ' ')
    .replaceAll('( ', '(')
    .replaceAll(' )', ')')
}

function messageTime(timestamp) {
  return new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' }).format(new Date(timestamp))
}

function inspectImageClarity(imgElement) {
  const warnings = []
  const width = imgElement.naturalWidth || 0
  const height = imgElement.naturalHeight || 0
  if (width < 120 || height < 120) {
    warnings.push('soft')
  }
  try {
    const canvas = document.createElement('canvas')
    const sampleSize = 64
    canvas.width = sampleSize
    canvas.height = sampleSize
    const ctx = canvas.getContext('2d')
    if (ctx) {
      ctx.drawImage(imgElement, 0, 0, sampleSize, sampleSize)
      const { data } = ctx.getImageData(0, 0, sampleSize, sampleSize)
      let lumSum = 0
      const pixels = data.length / 4
      for (let i = 0; i < data.length; i += 4) {
        lumSum += 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]
      }
      if (pixels > 0 && lumSum / pixels < 42) {
        warnings.push('dark')
      }
    }
  } catch {
    // Ignore canvas inspection errors on restricted images
  }
  return warnings
}

function matchCropDoctorKnowledge(labels, question) {
  const topLabel = (labels[0] || '').toLowerCase()
  const combined = `${labels.join(' ')} ${question}`.toLowerCase()

  if (topLabel.includes('septoria') || combined.includes('septoria')) {
    return SEPTORIA_REFERENCE
  }

  const withCrop = CROP_DOCTOR_KNOWLEDGE.find((entry) => (
    entry.crops.length > 0
    && entry.crops.some((crop) => combined.includes(crop.toLowerCase()))
  ))
  if (withCrop) return withCrop
  const byLesion = CROP_DOCTOR_KNOWLEDGE.find((entry) => (
    entry.lesions.length > 0
    && entry.lesions.some((lesion) => combined.includes(lesion))
  ))
  return byLesion || CROP_DOCTOR_KNOWLEDGE[CROP_DOCTOR_KNOWLEDGE.length - 1]
}

function localCropDoctorFallback(labels, question) {
  const match = matchCropDoctorKnowledge(labels, question)
  return [
    `**Possible issue:** ${match.disease}`,
    `**Visual and field observations:** Candidate labels are ${labels.join(', ') || 'not available'}. This is not a confirmed diagnosis.`,
    `**Reference organic/bio-control:** ${match.organic}`,
    `**Reference chemical/IPM information:** ${match.chemical}`,
    `**Prevention:** ${match.prevention}`,
    '**Safety:** Verify the current product label and consult a local ICAR/KVK or state agricultural expert before applying any pesticide, fungicide or fertilizer dose.',
  ].join('\n\n')
}

export default function PlantHealth() {
  const { language, setLanguage } = useLanguage()
  const copy = cropDoctorCopy[language] || cropDoctorCopy.en
  const galleryRef = useRef(null)
  const cameraRef = useRef(null)
  const transcriptEndRef = useRef(null)
  const recognitionRef = useRef(null)
  const previewUrlRef = useRef(new Set())
  const [health, setHealth] = useState(null)
  const [inferenceStats, setInferenceStats] = useState(null)
  const [statsError, setStatsError] = useState('')
  const [threads, setThreads] = useState([])
  const [activeThreadId, setActiveThreadId] = useState(null)
  const [threadSearch, setThreadSearch] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [qualityWarnings, setQualityWarnings] = useState([])
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const [speakingId, setSpeakingId] = useState(null)
  const [enginePanelOpen, setEnginePanelOpen] = useState(false)
  const initializedRef = useRef(false)

  const activeThread = useMemo(
    () => threads.find((thread) => thread.id === activeThreadId) || threads[0] || null,
    [threads, activeThreadId],
  )

  useEffect(() => {
    checkHealth().then(setHealth).catch((healthError) => setHealth({ model_ready: false, message: healthError.message }))
    getInferenceStats().then(setInferenceStats).catch((statsError) => setStatsError(statsError.message))
  }, [])

  useEffect(() => {
    if (!initializedRef.current) {
      initializedRef.current = true
      const thread = {
        id: `consultation-${Date.now()}`,
        title: cropDoctorCopy.en.new,
        updatedAt: Date.now(),
        messages: [{
          id: `welcome-${Date.now()}`,
          role: 'assistant',
          text: `${cropDoctorCopy.en.welcome}\n\n${cropDoctorCopy.en.welcomeNote}`,
          chips: ['Leaf', 'Stem', 'Root', 'Fruit'],
          time: Date.now(),
        }],
      }
      setThreads([thread])
      setActiveThreadId(thread.id)
    }
  }, [])

  useEffect(() => () => {
    previewUrlRef.current.forEach((url) => URL.revokeObjectURL(url))
    previewUrlRef.current.clear()
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
    recognitionRef.current?.abort()
  }, [])

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [activeThread?.messages, loading])

  function createThread() {
    const thread = {
      id: `consultation-${Date.now()}`,
      title: copy.new,
      updatedAt: Date.now(),
      messages: [{
        id: `welcome-${Date.now()}`,
        role: 'assistant',
        text: `${copy.welcome}\n\n${copy.welcomeNote}`,
        chips: ['Leaf', 'Stem', 'Root', 'Fruit'],
        time: Date.now(),
      }],
    }
    setThreads((current) => [thread, ...current])
    setActiveThreadId(thread.id)
    setSidebarOpen(false)
  }

  function selectThread(id) {
    setActiveThreadId(id)
    setSidebarOpen(false)
  }

  function selectFile(nextFile) {
    setError('')
    setQualityWarnings([])
    if (!nextFile) return
    if (!SUPPORTED_TYPES.includes(nextFile.type)) {
      setFile(null)
      setPreview('')
      setError(copy.unsupported)
      return
    }
    if (nextFile.size > MAX_SIZE) {
      setFile(null)
      setPreview('')
      setError(copy.tooLarge)
      return
    }
    const nextPreview = URL.createObjectURL(nextFile)
    previewUrlRef.current.add(nextPreview)
    setFile(nextFile)
    setPreview(nextPreview)
  }

  function handlePreviewLoad(event) {
    const detected = inspectImageClarity(event.currentTarget)
    setQualityWarnings(detected)
  }

  function removeFile() {
    if (preview) {
      URL.revokeObjectURL(preview)
      previewUrlRef.current.delete(preview)
    }
    setFile(null)
    setPreview('')
    setQualityWarnings([])
    setError('')
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    selectFile(event.dataTransfer.files?.[0])
  }

  async function screenImage(textOverride = null) {
    const sentText = (textOverride ?? query).trim()
    if (!file && !sentText) {
      setError(copy.noFile)
      return
    }
    if (!file) {
      appendQuestion(sentText)
      setQuery('')
      setError('')
      return
    }
    if (loading) return

    const threadId = activeThread?.id
    const userMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      text: sentText || copy.attached,
      photoUrl: preview,
      photoName: file.name,
      qualityWarnings,
      time: Date.now(),
    }
    setThreads((current) => current.map((thread) => (
      thread.id === threadId
        ? { ...thread, title: sentText ? sentText.slice(0, 34) : copy.attached, updatedAt: Date.now(), messages: [...thread.messages, userMessage] }
        : thread
    )))
    setQuery('')
    setLoading(true)
    setError('')

    try {
      const result = await predictPlantImage(file)
      const labels = result.top_k?.map((candidate) => formatLabel(candidate.label)) || []
      let advisoryText = localCropDoctorFallback(labels, sentText)
      try {
        const advisory = await analyzeCropDoctor({
          file,
          question: sentText,
          answerLanguage: language,
          candidateLabels: labels.join(', '),
          fieldContext: sentText,
        })
        if (advisory.answer) advisoryText = advisory.answer
      } catch (advisoryError) {
        advisoryText = `${localCropDoctorFallback(labels, sentText)}\n\n**Live assistant status:** ${advisoryError.message}`
      }
      const assistantMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        result,
        text: advisoryText,
        time: Date.now(),
        kind: 'prediction',
      }
      setThreads((current) => current.map((thread) => (
        thread.id === threadId
          ? { ...thread, updatedAt: Date.now(), messages: [...thread.messages, assistantMessage] }
          : thread
      )))
      setFile(null)
      setPreview('')
      setQualityWarnings([])
    } catch (requestError) {
      setError(requestError.message)
      const assistantMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        text: requestError.message,
        time: Date.now(),
        kind: 'error',
      }
      setThreads((current) => current.map((thread) => (
        thread.id === threadId
          ? { ...thread, updatedAt: Date.now(), messages: [...thread.messages, assistantMessage] }
          : thread
      )))
    } finally {
      setLoading(false)
    }
  }

  async function appendQuestion(text) {
    if (!text.trim() || !activeThread) return
    const userMessage = { id: `user-${Date.now()}`, role: 'user', text: text.trim(), time: Date.now() }
    let assistantText = `${copy.welcomeNote}\n\n**${copy.part}**`
    const previousMessages = activeThread.messages
    const latestPrediction = [...previousMessages].reverse().find((message) => message.kind === 'prediction')
    const candidateLabels = latestPrediction?.result?.top_k?.map((candidate) => formatLabel(candidate.label)) || []
    try {
      const advisory = await analyzeCropDoctor({
        file: null,
        question: text.trim(),
        answerLanguage: language,
        candidateLabels: candidateLabels.join(', '),
        fieldContext: text.trim(),
      })
      assistantText = advisory.answer
    } catch {
      if (candidateLabels.length) {
        assistantText = localCropDoctorFallback(candidateLabels, text.trim())
      }
    }
    const assistantMessage = {
      id: `assistant-${Date.now()}`,
      role: 'assistant',
      text: assistantText,
      time: Date.now(),
    }
    setThreads((current) => current.map((thread) => (
      thread.id === activeThread.id
        ? { ...thread, title: text.trim().slice(0, 34), updatedAt: Date.now(), messages: [...thread.messages, userMessage, assistantMessage] }
        : thread
    )))
  }

  function submitQuestion(event) {
    event.preventDefault()
    void screenImage()
  }

  function toggleVoice() {
    if (isRecording) {
      recognitionRef.current?.stop()
      return
    }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setError(`${copy.voice}: this browser does not support voice input.`)
      return
    }
    try {
      const recognition = new SpeechRecognition()
      const locales = { en: 'en-IN', bn: 'bn-IN', hi: 'hi-IN', te: 'te-IN', ta: 'ta-IN', pa: 'pa-IN' }
      recognition.lang = locales[language] || 'en-IN'
      recognition.interimResults = false
      recognition.onresult = (event) => {
        const transcript = Array.from(event.results).map((result) => result[0]?.transcript || '').join(' ').trim()
        if (transcript) setQuery((current) => `${current}${current ? ' ' : ''}${transcript}`)
      }
      recognition.onerror = () => setIsRecording(false)
      recognition.onend = () => setIsRecording(false)
      recognitionRef.current = recognition
      setIsRecording(true)
      recognition.start()
    } catch {
      setIsRecording(false)
      setError(`${copy.voice}: microphone permission was not granted.`)
    }
  }

  function toggleSpeak(message) {
    if (!('speechSynthesis' in window)) return
    if (speakingId === message.id) {
      window.speechSynthesis.cancel()
      setSpeakingId(null)
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(message.text || '')
    utterance.lang = { en: 'en-IN', bn: 'bn-IN', hi: 'hi-IN', te: 'te-IN', ta: 'ta-IN', pa: 'pa-IN' }[language] || 'en-IN'
    utterance.onend = () => setSpeakingId(null)
    utterance.onerror = () => setSpeakingId(null)
    setSpeakingId(message.id)
    window.speechSynthesis.speak(utterance)
  }

  function exportThread() {
    if (!activeThread) return
    const payload = {
      platform: 'AGROVANTA Crop Doctor',
      exportedAt: new Date().toISOString(),
      language,
      verificationStatus: 'experimental-image-screening',
      transcript: activeThread.messages,
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `agrovanta_plant_consultation_${Date.now()}.json`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(url)
  }

  const filteredThreads = threads.filter((thread) => {
    const needle = threadSearch.trim().toLowerCase()
    if (!needle) return true
    return thread.title.toLowerCase().includes(needle)
  })

  return (
    <section
      className="crop-doctor-app"
      aria-label="AGROVANTA Crop Doctor"
      onDragEnter={(event) => { event.preventDefault(); setDragging(true) }}
      onDragOver={(event) => event.preventDefault()}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false)
      }}
      onDrop={handleDrop}
    >
      {sidebarOpen && <button className="crop-doctor-backdrop" type="button" aria-label="Close consultations" onClick={() => setSidebarOpen(false)} />}

      <aside className={`crop-doctor-sidebar ${sidebarOpen ? 'is-open' : ''}`}>
        <header className="crop-doctor-sidebar-header">
          <div className="crop-doctor-brand">
            <span><BrandLogo /></span>
            <div><strong>{copy.title}</strong><small>{copy.subtitle}</small></div>
          </div>
          <button type="button" onClick={() => setSidebarOpen(false)} aria-label="Close"><X size={18} /></button>
        </header>
        <label className="crop-doctor-search">
          <Search size={16} />
          <input value={threadSearch} onChange={(event) => setThreadSearch(event.target.value)} placeholder={copy.search} />
        </label>
        <button type="button" className="crop-doctor-new" onClick={createThread}><Plus size={16} /> {copy.new}</button>
        <div className="crop-doctor-thread-list">
          {filteredThreads.map((thread) => (
            <button type="button" key={thread.id} className={thread.id === activeThread?.id ? 'active' : ''} onClick={() => selectThread(thread.id)}>
              <span><Leaf size={16} /></span>
              <div><strong>{thread.title}</strong><small>{messageTime(thread.updatedAt)}</small></div>
              <CheckCheck size={14} />
            </button>
          ))}
        </div>
      </aside>

      <main className="crop-doctor-main">
        <header className="crop-doctor-header">
          <button className="crop-doctor-menu" type="button" onClick={() => setSidebarOpen(true)} aria-label="Open consultations"><Menu size={19} /></button>
          <button className="crop-doctor-back" type="button" onClick={() => window.history.length > 1 ? window.history.back() : window.location.assign('/')} aria-label="Back">
            <ArrowLeft size={18} />
          </button>
          <span className="crop-doctor-header-mark"><BrandLogo /></span>
          <div className="crop-doctor-header-title">
            <strong>{copy.title}</strong>
            <small><span />{health?.model_ready ? copy.modelReady : copy.modelUnavailable}</small>
          </div>
          <label className="crop-doctor-language" title="Language">
            <Languages size={16} />
            <span className="sr-only">Language</span>
            <select value={language} onChange={(event) => setLanguage(event.target.value)}>
              {supportedLanguages.map((item) => (
                <option key={item.code} value={item.code}>{item.nativeName}</option>
              ))}
            </select>
          </label>
          <button type="button" className="crop-doctor-export" onClick={exportThread} aria-label={copy.export} title={copy.export}>
            <Download size={17} />
          </button>
          <button type="button" className="crop-doctor-engine" onClick={() => setEnginePanelOpen(true)} aria-label={copy.engine || 'Screening engine'} title={copy.engine || 'Screening engine'}>
            <Settings size={17} />
          </button>
        </header>

        <div className="crop-doctor-stream">
          {activeThread?.messages.map((message) => {
            const topScore = Number(message.result?.top_k?.[0]?.score ?? 0)
            const isUncertainCandidate = Boolean(
              message.kind === 'prediction'
              && message.result
              && (message.result.abstained || topScore < UNCERTAINTY_SCORE_CEILING),
            )

            return (
              <article key={message.id} className={`crop-doctor-message ${message.role}`}>
                {message.role === 'assistant' && <span className="crop-doctor-avatar"><BrandLogo /></span>}
                <div className="crop-doctor-bubble">
                  {message.photoUrl && <img src={message.photoUrl} alt="Uploaded plant" className="crop-doctor-photo" />}
                  {message.text && <p>{message.text}</p>}
                  {message.qualityWarnings?.length > 0 && (
                    <p className="crop-doctor-abstained">
                      <AlertTriangle size={15} />
                      {message.qualityWarnings.includes('dark') && copy.qualityDark ? `${copy.qualityDark} ` : ''}
                      {message.qualityWarnings.includes('soft') && copy.qualitySoft ? copy.qualitySoft : ''}
                    </p>
                  )}
                  {message.kind === 'prediction' && message.result && (
                    <div className="crop-doctor-candidates">
                      <b>{copy.candidates}</b>
                      {message.result.abstained && (
                        <p className="crop-doctor-abstained"><AlertTriangle size={15} /> Automated diagnosis is not confirmed.</p>
                      )}
                      {message.result.top_k?.length ? (
                        <ul>
                          {message.result.top_k.map((candidate) => (
                            <li key={`${candidate.class_index}-${candidate.label}`}>
                              <span>{formatLabel(candidate.label)}</span>
                              <strong>{(candidate.score * 100).toFixed(2)}%</strong>
                            </li>
                          ))}
                        </ul>
                      ) : <p>{copy.noPhoto}</p>}
                      <section className="crop-doctor-observations" aria-label="Inference observations">
                        <b>Image observations &amp; inference</b>
                        <span>Image quality flags: {message.result.quality_warnings?.length ? message.result.quality_warnings.join(', ').replaceAll('_', ' ') : 'none detected'}</span>
                        <span>Out-of-distribution signal: {message.result.ood_suspected ? 'suspected; verify in the field' : 'not flagged'}</span>
                        <span>Top score: {typeof message.result.max_score === 'number' ? `${(message.result.max_score * 100).toFixed(2)}% (uncalibrated)` : 'not available'} · Entropy: {typeof message.result.entropy === 'number' ? message.result.entropy.toFixed(3) : 'not available'} · Inference: {typeof message.result.inference_ms === 'number' ? `${message.result.inference_ms.toFixed(1)} ms` : 'not available'}</span>
                      </section>
                      {isUncertainCandidate && copy.lowConfidenceNote && (
                        <p className="crop-doctor-abstained"><AlertTriangle size={15} /> {copy.lowConfidenceNote}</p>
                      )}
                      <small>{copy.disclaimer}</small>
                    </div>
                  )}
                  {message.chips?.length > 0 && (
                    <div className="crop-doctor-chips">
                      {message.chips.map((chip) => (
                        <button type="button" key={chip} onClick={() => appendQuestion(chip)}>{chip}</button>
                      ))}
                    </div>
                  )}
                  {message.role === 'assistant' && message.text && (
                    <button type="button" className="crop-doctor-speak" onClick={() => toggleSpeak(message)} aria-label={speakingId === message.id ? copy.stopListen : copy.listen}>
                      {speakingId === message.id ? <VolumeX size={14} /> : <Volume2 size={14} />}
                    </button>
                  )}
                  <time>{messageTime(message.time)} {message.role === 'user' && <CheckCheck size={13} />}</time>
                </div>
              </article>
            )
          })}
          {loading && (
            <article className="crop-doctor-message assistant">
              <span className="crop-doctor-avatar"><BrandLogo /></span>
              <div className="crop-doctor-bubble crop-doctor-loading"><LoaderCircle size={18} /> {copy.typing}</div>
            </article>
          )}
          <div ref={transcriptEndRef} />
        </div>

        {preview && (
          <div className="crop-doctor-preview">
            <img src={preview} alt="Plant to screen" onLoad={handlePreviewLoad} />
            <div>
              <strong>{copy.attached}</strong>
              <small>{file?.name}</small>
              {qualityWarnings.includes('dark') && copy.qualityDark && <small>{copy.qualityDark}</small>}
              {qualityWarnings.includes('soft') && copy.qualitySoft && <small>{copy.qualitySoft}</small>}
            </div>
            <button type="button" onClick={removeFile} aria-label={copy.remove}><X size={17} /></button>
          </div>
        )}

        {error && <div className="crop-doctor-error" role="alert"><AlertTriangle size={15} /> {error}</div>}

        <form className="crop-doctor-composer" onSubmit={submitQuestion}>
          <input
            ref={galleryRef}
            type="file"
            accept=".jpg,.jpeg,.png,.bmp,image/jpeg,image/png,image/bmp"
            onChange={(event) => selectFile(event.target.files?.[0])}
            hidden
          />
          <input
            ref={cameraRef}
            type="file"
            accept="image/jpeg,image/png,image/bmp"
            capture="environment"
            onChange={(event) => selectFile(event.target.files?.[0])}
            hidden
          />
          <button type="button" onClick={() => galleryRef.current?.click()} disabled={loading} aria-label={copy.upload} title={copy.upload}><ImagePlus size={19} /></button>
          <button type="button" onClick={() => cameraRef.current?.click()} disabled={loading} aria-label={copy.camera} title={copy.camera}><Camera size={19} /></button>
          <textarea
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                event.currentTarget.form?.requestSubmit()
              }
            }}
            disabled={loading}
            placeholder={copy.placeholder}
            rows={1}
          />
          <button type="button" className={isRecording ? 'is-recording' : ''} onClick={toggleVoice} disabled={loading} aria-label={isRecording ? copy.stopVoice : copy.voice} title={isRecording ? copy.stopVoice : copy.voice}>
            <Mic size={19} />
          </button>
          <button type="submit" className="crop-doctor-send" disabled={loading || (!query.trim() && !file)} aria-label={copy.analyse} title={copy.analyse}>
            {loading ? <LoaderCircle className="spin" size={19} /> : <Send size={19} />}
          </button>
        </form>
      </main>
      {enginePanelOpen && (
        <div className="crop-doctor-engine-panel" role="dialog" aria-modal="true" aria-label={copy.engine || 'Screening engine'}>
          <div className="crop-doctor-engine-card">
            <div className="crop-doctor-engine-heading">
              <strong>{copy.engine || 'Screening engine'}</strong>
              <button type="button" onClick={() => setEnginePanelOpen(false)} aria-label={copy.close || 'Close'}><X size={18} /></button>
            </div>
            <div className="crop-doctor-engine-status">
              <span />
              <div>
                <strong>{health?.model_ready ? copy.modelReady : copy.modelUnavailable}</strong>
                <small>{copy.localMode || 'Backend image engine'}</small>
              </div>
            </div>
            <p>{copy.engineNote || 'Uses the existing AGROVANTA backend. Image analysis calls the verified 38-class plant model. Gemini credentials remain configured on the server.'}</p>
            <section className="crop-doctor-metrics" aria-label="Held-out evaluation metrics">
              <strong>Held-out model evaluation</strong>
              {inferenceStats ? <>
                <small>{inferenceStats.model_name} · {inferenceStats.dataset} · {Number(inferenceStats.metrics.test_images).toLocaleString()} images / {inferenceStats.metrics.number_of_classes} classes</small>
                <div>{[['Accuracy', 'accuracy'], ['Macro precision', 'macro_precision'], ['Macro recall', 'macro_recall'], ['Macro F1', 'macro_f1'], ['Weighted F1', 'weighted_f1']].map(([label, key]) => <span key={key}>{label}<b>{(inferenceStats.metrics[key] * 100).toFixed(2)}%</b></span>)}</div>
                <small>{inferenceStats.limitations}</small>
              </> : <small>{statsError || 'Loading evaluation metrics…'}</small>}
            </section>
            <button type="button" onClick={() => setEnginePanelOpen(false)}>{copy.close || 'Close'}</button>
          </div>
        </div>
      )}
    </section>
  )
}
