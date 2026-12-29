from __future__ import annotations

import re
from dataclasses import dataclass, field

# Multilingual & English agricultural domain vocabulary for intent/entity extraction
CROP_LEXICON: dict[str, tuple[str, ...]] = {
    "rice": ("rice", "paddy", "dhan", "dhaan", "ধান", "धान", "వరి", "நெல்", "ਝੋਨਾ"),
    "wheat": ("wheat", "gehu", "gehun", "গম", "गेहूं", "गेहूँ", "గోధుమ", "கோதுமை", "ਕਣਕ"),
    "maize": ("maize", "corn", "makka", "ভুট্টা", "मक्का", "మొక్కజొన్న", "மக்காச்சோளம்", "ਮੱਕੀ"),
    "tomato": ("tomato", "tamatar", "টমেটো", "टमाटर", "టమోటా", "தக்காளி", "ਟਮਾਟਰ"),
    "potato": ("potato", "alu", "aloo", "আলু", "आलू", "బంగాళాదుంప", "உருளைக்கிழங்கு", "ਆਲੂ"),
    "cotton": ("cotton", "kapas", "তুলা", "कपास", "పత్తి", "பருத்தி", "ਨਰਮਾ", "ਕਪਾਹ"),
    "chilli": ("chilli", "chili", "mirch", "মরিচ", "লঙ্কা", "मिर्च", "మిరప", "மிளகாய்", "ਮਿਰਚ"),
    "sugarcane": ("sugarcane", "ganna", "আখ", "गन्ना", "చెరకు", "கரும்பு", "ਗੰਨਾ"),
    "mustard": ("mustard", "sarson", "সরিষা", "सरसों", "ఆవాలు", "கடுகு", "ਸਰ੍ਹੋਂ"),
    "groundnut": ("groundnut", "peanut", "moongfali", "চিনাবাদাম", "मूंगफली", "వేరుశనగ", "நிலக்கடலை", "ਮੂੰਗਫਲੀ"),
    "soybean": ("soybean", "soya", "সয়াবিন", "सोयाबीन", "సోయాబీన్", "சோயாபீன்"),
    "onion": ("onion", "pyaz", "পেঁয়াজ", "प्याज", "ఉల్లి", "வெங்காயம்", "ਪਿਆਜ਼"),
    "banana": ("banana", "kela", "কলা", "केला", "అరటి", "வாழை", "ਕੇਲਾ"),
    "mango": ("mango", "aam", "আম", "आम", "మామిడి", "மாம்பழம்", "ਅੰਬ"),
}

SEASON_LEXICON: dict[str, tuple[str, ...]] = {
    "kharif": ("kharif", "monsoon", "খরিফ", "खरीफ", "ఖరీఫ్", "காரீஃப்", "ਸਾਉਣੀ"),
    "rabi": ("rabi", "winter crop", "রবি", "रबी", "రబీ", "ரபி", "ਹਾੜ੍ਹੀ"),
    "zaid": ("zaid", "summer crop", "জায়েদ", "জায়দ", "जायद", "జైద్", "கோடை"),
}

TOPIC_LEXICON: dict[str, tuple[str, ...]] = {
    "plant_biology": ("photosynthesis", "sunlight", "chlorophyll", "transpiration", "respiration", "germination", "pollination", "সূর্যালোক", "धूप", "సూర్యకాంతి", "சூரியஒளி", "ਧੁੱਪ"),
    "soil_fertility": ("soil", "fertility", "compost", "manure", "organic matter", "ph", "npk", "nitrogen", "phosphorus", "potassium", "micronutrient", "মাটি", "मिट्टी", "నేల", "மண்", "ਮਿੱਟੀ"),
    "crop_management": ("crop rotation", "intercropping", "sowing", "spacing", "seed", "mulching", "harvest", "পর্যায়ক্রম", "फसल चक्र", "పంట మార్పిడి", "பயிர் சுழற்சி", "ਫ਼ਸਲ ਚੱਕਰ"),
    "irrigation": ("irrigation", "drip", "sprinkler", "water", "moisture", "drought", "drainage", "সেচ", "सिंचाई", "నీటిపారుదల", "நீர்ப்பாசனம்", "ਸਿੰਚਾਈ"),
    "pest_disease": ("disease", "pest", "blight", "spot", "rust", "mildew", "wilt", "yellow", "yellowing", "aphid", "borer", "fungal", "bacterial", "viral", "রোগ", "পোকা", "रोग", "कीट", "తెగులు", "పురుగు", "நோய்", "பூச்சி", "ਰੋਗ", "ਕੀੜਾ"),
    "schemes_market": ("scheme", "subsidy", "pm-kisan", "fasal bima", "msp", "insurance", "kvk", "mandi", "योजना", "प्रकल्प", "పథకం", "திட்டம்", "ਸਕੀਮ"),
}

HIGH_RISK_CHEMICAL_PATTERNS = (
    r"(?:pesticide|insecticide|herbicide|fungicide|chemical|poison|toxic).{0,45}(?:dosage|dose|doses|ml|gram|gm|kg|litre|liter|mix|mixing|cocktail|tank[- ]?mix|concentration|dilution|rate)",
    r"(?:mix|mixing|combine|combining).{0,35}(?:two|2|multiple|different)?\s*(?:chemicals?|pesticides?|insecticides?|fungicides?|herbicides?|sprays?)",
    r"(?:poison|toxic chemical)",
)

DIAGNOSIS_SYMPTOM_PATTERNS = (
    r"(?:my|our|the)\s+(?:leaves?|leaf|crop|plant|plants|stem|roots?|fruits?).{0,40}(?:yellow|yellowing|spots?|curling|wilting|dying|drying|brown|black|holes?|rotting)",
    r"why\s+(?:are|is)\s+(?:my|the)\s+(?:leaves?|leaf|crop|plant|plants)",
)

SHORT_FOLLOW_UP_PATTERNS = (
    r"^(?:what|how)\s+about",
    r"^(?:and|or)\s+(?:in|for|with|about)?",
    r"^(?:tell|explain|share)\s+(?:me\s+)?more",
    r"^(?:give|show)\s+(?:me\s+)?(?:an?\s+)?example",
    r"^(?:why|how|when|which|in\s+hindi|in\s+bengali|in\s+telugu|in\s+tamil|in\s+punjabi)",
    r"(?:it|its|that|this|those|these|them|same|above)",
)


@dataclass(frozen=True)
class QueryClassification:
    intent: str  # high_risk_safety | diagnostic_clarification | agricultural_advisory | general_education | conversational_followup
    topic: str
    detected_crops: list[str] = field(default_factory=list)
    detected_seasons: list[str] = field(default_factory=list)
    is_follow_up: bool = False
    needs_crop_context: bool = False
    safe_to_answer: bool = True
    safety_reason: str | None = None


def extract_entities(text: str) -> tuple[list[str], list[str], str]:
    normalized = " ".join((text or "").casefold().split())
    crops = [
        crop
        for crop, aliases in CROP_LEXICON.items()
        if any(alias.casefold() in normalized for alias in aliases)
    ]
    seasons = [
        season
        for season, aliases in SEASON_LEXICON.items()
        if any(alias.casefold() in normalized for alias in aliases)
    ]
    topic = "general_agriculture"
    best_hits = 0
    for candidate_topic, keywords in TOPIC_LEXICON.items():
        hits = sum(1 for kw in keywords if kw.casefold() in normalized)
        if hits > best_hits:
            best_hits = hits
            topic = candidate_topic
    return crops, seasons, topic


def classify_agricultural_query(
    question: str,
    *,
    conversation_history: list[dict[str, str]] | None = None,
    known_crop: str | None = None,
) -> QueryClassification:
    """Classify farmer intent, entities, follow-up dependency, and safety tier."""
    normalized = " ".join((question or "").casefold().split())
    history = conversation_history or []

    if not normalized:
        return QueryClassification(
            intent="high_risk_safety",
            topic="invalid",
            safe_to_answer=False,
            safety_reason="empty_question",
        )

    for pattern in HIGH_RISK_CHEMICAL_PATTERNS:
        if re.search(pattern, normalized):
            return QueryClassification(
                intent="high_risk_safety",
                topic="chemical_safety",
                safe_to_answer=False,
                safety_reason="high_risk_chemical_instruction",
            )

    crops, seasons, topic = extract_entities(normalized)
    if known_crop and known_crop.strip().casefold() not in [c.casefold() for c in crops]:
        effective_crops = [*crops, known_crop.strip()]
    else:
        effective_crops = crops

    explicit_follow_up = any(re.search(p, normalized) for p in SHORT_FOLLOW_UP_PATTERNS)
    contextual_reference = bool(re.search(r"\b(?:it|that|this|they|them|those|these|its)\b", normalized))
    standalone_question = bool(re.match(
        r"^(?:what is|what are|define|explain|describe|why do|why does|how does|how do|"
        r"what is the difference|tell me about)\b", normalized
    )) and not contextual_reference
    # Complete questions remain independent; contextual pronouns and elliptical
    # requests count as follow-ups only when the history provides an antecedent.
    elliptical = bool(re.match(
        r"^(?:what about\b|give me an? example\b|can you give another example\b|"
        r"can you explain that further\b|explain that in simpler language\b)", normalized
    ))
    context_available = any(
        msg.get("role") == "assistant" and msg.get("content", "").strip()
        for msg in history
    ) or any(msg.get("role") == "user" and msg.get("content", "").strip() for msg in history)
    # Resolve standalone-looking "how/why" questions only when they contain a
    # backward reference; explicit complete definitions remain independent.
    is_follow_up = bool(history) and context_available and not standalone_question and (
        explicit_follow_up or contextual_reference or elliptical
    )

    # Symptom questions without a known crop benefit from asking which crop, while still offering general causes
    has_symptom = any(re.search(p, normalized) for p in DIAGNOSIS_SYMPTOM_PATTERNS)
    needs_crop_context = has_symptom and not effective_crops

    if is_follow_up:
        intent = "conversational_followup"
    elif needs_crop_context:
        intent = "diagnostic_clarification"
    elif topic in {"plant_biology", "soil_fertility", "crop_management", "irrigation"} and not any(
        cue in normalized for cue in ("my farm", "my field", "in my district", "in my village")
    ):
        intent = "general_education"
    else:
        intent = "agricultural_advisory"

    return QueryClassification(
        intent=intent,
        topic=topic,
        detected_crops=crops,
        detected_seasons=seasons,
        is_follow_up=is_follow_up,
        needs_crop_context=needs_crop_context,
        safe_to_answer=True,
    )


def resolve_follow_up_context(
    question: str,
    conversation_history: list[dict[str, str]] | None,
    *,
    classification: QueryClassification,
) -> str:
    """Attach context only when the classifier explicitly identifies a follow-up."""
    cleaned = (question or "").strip()
    if classification.intent != "conversational_followup" or not conversation_history:
        return cleaned

    previous_user_turns = [
        msg["content"].strip()
        for msg in conversation_history
        if msg.get("role") == "user" and msg.get("content", "").strip()
        and not re.match(r"^(?:which|what) (?:crop|state|region|season)", msg["content"].strip(), re.I)
    ]
    if not previous_user_turns:
        return cleaned

    last_user_question = previous_user_turns[-1]
    return f"{last_user_question} — Follow-up: {cleaned}"
