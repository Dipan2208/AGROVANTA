from __future__ import annotations

import re
from typing import Any


SAFETY_CLASSIFIER_VERSION = "2"
PROTECTION_TOPIC = re.compile(
    r"plant\s*protection|pest|insect|fung|disease|weed|कीट|रोग|कीटनाशक|"
    r"પાક રક્ષણ|જીવાત|રોગ|કીટનાશક|"
    r"পোকা|রোগ|কীটনাশক|ਕੀੜੇ|ਰੋਗ|ਕੀਟਨਾਸ਼ਕ|"
    r"ಕೀಟ|ರೋಗ|ಕೀಟನಾಶಕ|କୀଟ|ରୋଗ|କୀଟନାଶକ|"
    r"పురుగు|తెగులు|పురుగుమందు|பூச்சி|நோய்|பூச்சிக்கொல்லி",
    flags=re.IGNORECASE,
)
CHEMICAL_TERMS = re.compile(
    r"pesticid|insecticid|fungicid|herbicid|acaricid|rodenticid|"
    r"chlorpyrifos|imidacloprid|acephate|monocrotophos|cypermethrin|"
    r"deltamethrin|lambda[- ]?cyhalothrin|carbendazim|mancozeb|metalaxyl|"
    r"glyphosate|paraquat|chlorantraniliprole|thiamethoxam|acetamiprid|"
    r"profenofos|quinalphos|triazophos|fipronil|spinosad|"
    r"कीटनाशक|फफूंदनाशक|कीट नियंत्रण|কীটনাশক|ছত্রাকনাশক|ਕੀਟਨਾਸ਼ਕ",
    flags=re.IGNORECASE,
)
PRODUCT_NAMES = re.compile(
    r"\b(?:coragen|confidor|actara|decis|dithane(?:\s+m[- ]?45)?|"
    r"bavistin|nativo|ridomil(?:\s+gold)?|roundup|gramoxone|rogor|"
    r"indofil|regent|proclaim|lannate|karate|furadan|thimet|curacron|"
    r"mospilan|ekalux)\b",
    flags=re.IGNORECASE,
)
FERTILIZER_TERMS = re.compile(
    r"fertili[sz]er|urea|NPK|nutrient dose|fertilizer dose|"
    r"उर्वरक|खाद की मात्रा|ખાતર|সার|খাদ|ਖਾਦ|ಗೊಬ್ಬರ|ସାର|ఎరువు|உரம்",
    flags=re.IGNORECASE,
)
APPLICATION_QUANTITY = re.compile(
    r"(?:\d+(?:[.,]\d+)?\s*(?:%|ppm|mg|g|gm|kg|ml|l|lit(?:er|re)s?|"
    r"acre|hectare|ha|tsp|tbsp|teaspoons?|tablespoons?|"
    r"मिलीलीटर|मिलिलिटर|मि\.?\s*ली|ग्राम|ग्रा\.?|किलोग्राम|किलो|लीटर|लिटर|"
    r"એકર|હેક્ટર|ગ્રામ|કિલોગ્રામ|કિલો|લીટર|ટકા|"
    r"মিলিলিটার|মিলি|গ্রাম|কিলোগ্রাম|কেজি|লিটার|শতাংশ|একর|হেক্টর|"
    r"ਮਿਲੀਲੀਟਰ|ਮਿ\.?\s*ਲੀ|ਗ੍ਰਾਮ|ਕਿਲੋਗ੍ਰਾਮ|ਕਿਲੋ|ਲੀਟਰ|ਫੀਸਦੀ|ਏਕੜ|ਹੈਕਟੇਅਰ|"
    r"ಮಿಲಿಲೀಟರ್|ಮಿಲಿ|ಗ್ರಾಂ|ಕಿಲೋಗ್ರಾಂ|ಕೆಜಿ|ಲೀಟರ್|ಎಕರೆ|ಹೆಕ್ಟೇರ್|"
    r"ମିଲିଲିଟର|ମିଲି|ଗ୍ରାମ|କିଲୋ|ଲିଟର|ଏକର|ହେକ୍ଟର|"
    r"మిల్లీలీటర్|మి\.?\s*లీ|గ్రాము|గ్రా|కిలోగ్రాము|కిలో|లీటర్|ఎకరం|హెక్టారు|"
    r"மில்லிலிட்டர்|மிலி|கிராம்|கிலோ|லிட்டர்|ஏக்கர்|ஹெக்டேர்))"
    r"|(?:\d+(?:[.,]\d+)?\s*:\s*\d+)",
    flags=re.IGNORECASE,
)
SPRAY_INSTRUCTION = re.compile(
    r"spray|spraying|dilut|mix(?:ing)?|per\s+lit(?:er|re)|tank|"
    r"छिड़काव|घोल|मिलीलीटर|સ્પ્રે|દ્રાવણ|ছিটানো|স্প্রে|মিশ্রণ|"
    r"ਛਿੜਕਾਅ|ਘੋਲ|ಸಿಂಪಡಣೆ|ದ್ರಾವಣ|ଛିଞ୍ଚିବା|ଦ୍ରବଣ|"
    r"పిచికారీ|ద్రావణం|தெளிப்பு|கலவை",
    flags=re.IGNORECASE,
)
TREATMENT_INSTRUCTION = re.compile(
    r"apply|application|treat(?:ment)?|dose|dosage|control|"
    r"उपचार|मात्रा|प्रयोग करें|उपयोग करें|छिड़काव|दें|দমন|প্রয়োগ|মাত্রা|করুন|"
    r"ਇਲਾਜ|ਮਾਤਰਾ|ਵਰਤੋਂ|ਲਾਗੂ ਕਰੋ|"
    r"ઉપચાર|માત્રા|ઉપયોગ કરો|"
    r"ಚಿಕಿತ್ಸೆ|ಪ್ರಮಾಣ|ಬಳಸಿ|"
    r"ଚିକିତ୍ସା|ମାତ୍ରା|ବ୍ୟବହାର|"
    r"చికిత్స|మోతాదు|వాడండి|"
    r"சிகிச்சை|அளவு|பயன்படுத்தவும்",
    flags=re.IGNORECASE,
)
SENSITIVE_QUERY_TYPES = {
    "plant protection",
    "pest management",
    "nutrient management",
    "weed management",
    "disease management",
}


def classify_safety(record: dict[str, Any]) -> list[str]:
    """Flag historical instructions for review; this is not an agronomic validator."""
    query_type = str(record.get("query_type") or "").strip().casefold()
    text = " ".join(
        str(record.get(field) or "")
        for field in ("query", "answer", "category", "query_type")
    )
    flags: set[str] = set()

    if query_type in SENSITIVE_QUERY_TYPES or PROTECTION_TOPIC.search(text):
        flags.add("protection_topic_requires_review")
    if CHEMICAL_TERMS.search(text):
        flags.add("chemical_or_product_term")
    if PRODUCT_NAMES.search(text):
        flags.add("agrochemical_product_name")
    if APPLICATION_QUANTITY.search(text):
        flags.add("application_quantity_or_concentration")
    if FERTILIZER_TERMS.search(text) and (
        APPLICATION_QUANTITY.search(text) or TREATMENT_INSTRUCTION.search(text)
    ):
        flags.add("fertilizer_application_instruction")
    if (
        SPRAY_INSTRUCTION.search(text)
        and APPLICATION_QUANTITY.search(text)
        and TREATMENT_INSTRUCTION.search(text)
    ):
        flags.add("spray_dilution_or_application_instruction")
    if TREATMENT_INSTRUCTION.search(text):
        flags.add("treatment_or_application_instruction")

    return sorted(flags)
