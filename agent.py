from __future__ import annotations

import math
import os
import re
import urllib.error
import urllib.request
import json
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

# 12 central Istanbul parks with checked accessibility. Used, with data/shelters_istanbul.json if it exists,
# when BigQuery is not configured or fails.
_CHECKED_PARKS: list[dict[str, Any]] = [
    {
        "shelter_id": "SH-IST-001",
        "name": "Taksim Gezi Parkı Toplanma Alanı",
        "district": "Beyoğlu",
        "side": "europe",
        "lat": 41.0383,
        "lng": 28.9870,
        "capacity": 3500,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-002",
        "name": "Kadıköy Yoğurtçu Parkı Toplanma Alanı",
        "district": "Kadıköy",
        "side": "anatolia",
        "lat": 40.9855,
        "lng": 29.0372,
        "capacity": 2800,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-003",
        "name": "Beşiktaş Abbasağa Parkı Toplanma Alanı",
        "district": "Beşiktaş",
        "side": "europe",
        "lat": 41.0468,
        "lng": 29.0079,
        "capacity": 1900,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-004",
        "name": "Maçka Demokrasi Parkı Toplanma Alanı",
        "district": "Şişli",
        "side": "europe",
        "lat": 41.0445,
        "lng": 28.9942,
        "capacity": 4200,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-005",
        "name": "Üsküdar Meydanı Açık Alan",
        "district": "Üsküdar",
        "side": "anatolia",
        "lat": 41.0260,
        "lng": 29.0155,
        "capacity": 2200,
        "accessible": False,
    },
    {
        "shelter_id": "SH-IST-006",
        "name": "Üsküdar Fethi Paşa Korusu Toplanma Alanı",
        "district": "Üsküdar",
        "side": "anatolia",
        "lat": 41.0312,
        "lng": 29.0248,
        "capacity": 2400,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-007",
        "name": "Gülhane Parkı Toplanma Alanı",
        "district": "Fatih",
        "side": "europe",
        "lat": 41.0128,
        "lng": 28.9815,
        "capacity": 5200,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-008",
        "name": "Yıldız Parkı Toplanma Alanı",
        "district": "Beşiktaş",
        "side": "europe",
        "lat": 41.0489,
        "lng": 29.0150,
        "capacity": 6500,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-009",
        "name": "Bebek Parkı Toplanma Alanı",
        "district": "Beşiktaş",
        "side": "europe",
        "lat": 41.0764,
        "lng": 29.0439,
        "capacity": 1600,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-010",
        "name": "Göztepe 60. Yıl Parkı Toplanma Alanı",
        "district": "Kadıköy",
        "side": "anatolia",
        "lat": 40.9682,
        "lng": 29.0598,
        "capacity": 4800,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-011",
        "name": "Fenerbahçe Parkı Toplanma Alanı",
        "district": "Kadıköy",
        "side": "anatolia",
        "lat": 40.9680,
        "lng": 29.0358,
        "capacity": 4100,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-012",
        "name": "Nakkaştepe Millet Bahçesi Toplanma Alanı",
        "district": "Üsküdar",
        "side": "anatolia",
        "lat": 41.0332,
        "lng": 29.0422,
        "capacity": 3600,
        "accessible": True,
    },
]

OFFLINE_CATALOG_PATH = Path(__file__).resolve().parent / "data" / "shelters_istanbul.json"


def load_offline_shelters(path: Path = OFFLINE_CATALOG_PATH) -> list[dict[str, Any]]:
    """Return the 12 parks plus the rows build_shelter_catalog.py wrote, if any."""
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))["shelters"]
    except (OSError, ValueError, KeyError):
        rows = []
    return _CHECKED_PARKS + rows


SAMPLE_SHELTERS = load_offline_shelters()

# Approximate centre of each of Istanbul's 39 districts, plus well-known neighbourhoods.
# Keys are ASCII-folded (see _fold), so "Kadıköy", "KADIKÖY" and "Kadikoy" all match "kadikoy".
DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "taksim": (41.0369, 28.9850),
    "istiklal": (41.0339, 28.9784),
    "galata": (41.0256, 28.9741),
    "macka": (41.0445, 28.9942),
    "adalar": (40.8745, 29.1290),
    "arnavutkoy": (41.1850, 28.7400),
    "atasehir": (40.9923, 29.1244),
    "avcilar": (40.9792, 28.7214),
    "bagcilar": (41.0390, 28.8567),
    "bahcelievler": (40.9975, 28.8506),
    "bakirkoy": (40.9819, 28.8772),
    "basaksehir": (41.0930, 28.8020),
    "bayrampasa": (41.0460, 28.9110),
    "besiktas": (41.0422, 29.0077),
    "beykoz": (41.1325, 29.0922),
    "beylikduzu": (41.0010, 28.6410),
    "beyoglu": (41.0369, 28.9850),
    "buyukcekmece": (41.0200, 28.5850),
    "catalca": (41.1430, 28.4610),
    "cekmekoy": (41.0330, 29.1780),
    "esenler": (41.0435, 28.8760),
    "esenyurt": (41.0340, 28.6800),
    "eyupsultan": (41.0478, 28.9336),
    "fatih": (41.0186, 28.9497),
    "gaziosmanpasa": (41.0580, 28.9120),
    "gungoren": (41.0220, 28.8760),
    "kadikoy": (40.9901, 29.0292),
    "kagithane": (41.0810, 28.9730),
    "kartal": (40.8889, 29.1856),
    "kucukcekmece": (41.0005, 28.7805),
    "maltepe": (40.9357, 29.1551),
    "pendik": (40.8794, 29.2581),
    "sancaktepe": (41.0020, 29.2310),
    "sariyer": (41.1669, 29.0574),
    "silivri": (41.0740, 28.2480),
    "sile": (41.1760, 29.6130),
    "sisli": (41.0602, 28.9877),
    "sultanbeyli": (40.9610, 29.2700),
    "sultangazi": (41.1060, 28.8680),
    "tuzla": (40.8160, 29.3030),
    "umraniye": (41.0164, 29.1248),
    "uskudar": (41.0265, 29.0152),
    "zeytinburnu": (40.9944, 28.9044),
}

# Neighbourhoods in DISTRICT_COORDS that lie inside a listed district, so "Beyoğlu, Taksim" is one place, not two.
_PARENT_DISTRICT = {"taksim": "beyoglu", "istiklal": "beyoglu", "galata": "beyoglu", "macka": "sisli"}

_FOLD_TABLE = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛI’", "cgiosuaiucgiosuaiui'")


def _fold(text: str) -> str:
    """Lowercase and strip Turkish diacritics so one ASCII pattern covers every spelling."""
    return text.translate(_FOLD_TABLE).lower()


# A district name may carry a Turkish case ending ("Kartal'da", "Tuzladaki"), but must not match
# inside an unrelated word ("silecek" is not Şile).
_DISTRICT_RE = re.compile(
    r"\b(" + "|".join(DISTRICT_COORDS) + r")"
    r"(?:'?(?:n?[dt][ae](?:n|ki(?:ler)?|y[iu]m|y[iu]z)?|y?[aeiu]|n?[iu]n|l[iu](?:y[iu]m|y[iu]z)?))?\b"
)

# All patterns below run on _fold()ed text. Turkish nouns keep their stem and take suffixes
# ("enkaz" -> "enkazin", "yarali" -> "yaralilar"), so stems are matched with \w*.
P1_KEYWORDS = re.compile(
    r"\b(?:enkaz\w*|gocu[kg]\w*|yarali\w*|yaralan\w*|kanama\w*|kaniyor|nefes\w*|mahsur\w*|yangin\w*|"
    r"ambulans\w*|hayati|kaza(?:da|dan|si|sinda|sindan|lar|larda|ya|yi|zede\w*)?|kalp|kalb\w*|yikil\w*|"
    r"(?:bina|ev|apartman|duvar|cati|tavan|kopru)\w*\s+(?:\w+\s+)?coktu\w*|cokme|coken|cokmus|"
    r"trapped|collaps\w*|bleeding|unconscious|injur\w*|wounded|fires?|burning|rubble|debris|buried|crushed|"
    r"heart attack|life[- ]?threat\w*|critical|"
    # Consciousness and breathing
    r"bilin[cs]\w*|bayg[iu]n\w*|bayil\w*|(?:cevap|tepki) vermiyor\w*|k[iy]p[iy]rdam\w*|uyanm[iu]yo\w*|bogul\w*|"
    r"unresponsive|faint(?:s|ed|ing)?|pass(?:ed|es|ing) out|choking|seizures?|"
    r"(?:not|isn'?t|aren'?t|stopped|can'?t|cannot|can not|trouble|difficulty|barely) breath(?:e|ing)|"
    r"(?:not|isn'?t|aren'?t) moving|(?:won'?t|can'?t|doesn'?t) wake\w*|"
    # Injury and chest pain
    r"hurt|chest pains?|kan (?:geliyor|ak[iu]yor|kaybed\w*|kaybi\w*)|gog[su]\w* (?:agri\w*|sik[iu]s\w*|tut\w*)|"
    r"(?:bacag|kol|ayag|kaburga|kafa)\w* (?:\w+ )?kiril\w*|"
    r"broken (?:leg|arm|rib|hip|neck|back|ankle|bone)s?|(?:leg|arm|rib|hip|neck|ankle)s? (?:is |are )?broken|"
    # Smoke and gas
    r"duman\w*|zehirlen\w*|gaz (?:kac\w*|koku\w*|sizint\w*)|smoke|gas leak\w*|smell(?:s|ing)?(?: of)? gas|"
    # Trapped, crushed or calling for rescue
    r"imda+t\w*|kurtar[iu]n\w*|cikam[iu]yo\w*|(?:iceri\w*|icerde|altinda) kal\w*|"
    r"(?:ust|uzer)\w* (?:\w+ )?(?:dustu|yikil\w*|devril\w*)|stuck|(?:can'?t|cannot|can not) (?:get|come) out|"
    r"(?:roof|wall|ceiling|building|balcony)s? (?:\w+ )?(?:fell|fallen|gave way))\b"
)
# Signs of danger by kind, for reports that never say "trapped", "injured" or "fire".
_THREAT_SIGNS = {
    "fire": (
        r"alev(?:ler)?\w*|cayir cayir|itfaiye (?:cagir|gonder|lazim|gelsin)\w*|yaniyoz|tutus(?:tu|uyor|mus)\w*|on fire|flames?|blaz(?:e|ing)|burn(?:t|s|ed)|yanik(?:lar\w*|lari)?|yaniyoruz|"
        r"(?<!isik )(?<!isiklar )(?<!isiklari )(?<!lamba )(?<!lambalar )(?<!elektrik )(?<!elektrikler )(?<!hala )yaniyor(?:lar)?"
    ),
    "heart_and_brain": (
        r"felc\s+(?:\w+\s+)?(?:gec\w*|ol(?:du|uyor))|inme\s+(?:indi|gecir\w*)|nobet(?:i|ler)?\s+gecir\w*|havale gecir\w*|"
        r"kriz(?:i|e)?\s+(?:gecir\w*|gir\w*|gel\w*)|nabz?[iu]?\w* (?:yok|al[iu]nm\w*|at[mi]\w*|dur\w*|zayif\w*)|sekeri (?:cok )?dustu|"
        r"koma(?:da|ya|si\w*)|konusam[iu]yor|agzi (?:yamul\w*|kay\w*)|yuzu\w* (?:kay\w*|yamul\w*)|"
        r"(?:having|had|has|like|think\w*) (?:it'?s )?(?:a |an )?(?:\w+ )?stroke|slurr\w*|face (?:is |has )?(?:\w+ )?droop\w*|droopy|"
        r"foam\w* (?:at|from)|shaking all over|(?:sol|sag) (?:taraf|kol|yan)\w* (?:tutm\w*|uyus\w*|agri\w*)|(?:konusma|dil)\w* (?:bozul\w*|dolan\w*|peltek\w*)|"
        r"(?:left|right) (?:side|arm) (?:is |feels |went |has gone )?(?:numb|weak|limp)|(?:stopped|can'?t|cannot) (?:talk|speak)\w*|"
        r"cardiac|heart (?:has |have )?(?:just )?(?:stopped|failure)|(?:no|weak|find (?:a|his|her|the)) pulse|convuls\w*|"
        r"having (?:a )?fits?|chest (?:is |feels |really |so )*(?:tight\w*|hurt\w*|crushing)|in a coma|diabetic shock"
    ),
    "breathing": (
        r"(?:hava|soluk) (?:alam\w*|yok)|soluyam\w*|solunum\w*|morar\w*|astim (?:krizi|atag\w*)|alerjik sok|anafila\w*|"
        r"(?:bogaz|nefes boru)\w* (?:\w+ ){0,3}(?:kac(?:ti|mis)|takil\w*|sis\w*|tikan\w*)|"
        r"(?:turn(?:ed|ing|s)?|went|going) (?:blue|purple|grey|gray)|(?:lips|face) (?:are |is )?blue|gasp\w*|wheez\w*|suffocat\w*|"
        r"oksijen\w* (?:\w+ ){0,3}(?:bit\w*|elektrik\w* (?:yok|kesi\w*))|(?:out of|no|low on) oxygen|ventilator|"
        r"(?:can'?t|cannot) (?:cough|swallow)|(?:dizzy|headaches?|sick) (?:\w+ ){0,6}(?:stove|heater|generator|boiler)|"
        r"asthma attack|anaphyla\w*|throat (?:is |has )?(?:clos\w*|swell\w*|swollen)|"
        r"(?:can'?t|cannot|can not) (?:\w+ )?(?:breath|breathe|get (?:any )?air)|out of breath|cpr"
    ),
    "wounds_and_falls": (
        r"kan(?:lar)? (?:revan )?icinde|kan durm\w*|kan[ia]?\s+(?:cok|fiskir\w*|bosal\w*)|kanam\w*|yarildi|yarilmis|"
        r"(?:parma[gk]|kol|baca[gk]|el|aya[gk])\w* kop(?:tu|mus|uyor)|kirik (?:var|kemik)|kemig\w*|"
        r"(?:kafa|bas)(?:si|sini|ini|imi|ina|i|ima)? (?:\w+ )?(?:carp\w*|yaril\w*|vur\w*|patla\w*)|(?:araba|arac|kamyon|motor|tren)\w* (?:carpti|ezdi)|"
        r"ezil(?:di|mis|iyor)\w*|bicakla(?:n|d)\w*|vuruldu\w*|silah\w*|saplan\w*|"
        r"(?:merdiven|balkon|cati|pencere|kat|agac|duvar|iskele|cukur|kuyu|ucurum)\w*(?:den|dan|ten|tan|ye|ya|a|e) (?:asagi(?:ya)? )?(?:dustu|dusmus|atladi)\w*|"
        r"(?:pencere|balkon|cati|kat)\w*(?:den|dan|tan) (?:asagi )?atl[ia]y\w*|"
        r"blood(?:y)?(?! (?:pressure|sugar|type|test|donation|donor))|bleeds?|split open|cracked (?:his|her|my|their)? ?(?:head|skull)|"
        r"(?:head|skull|spine|spinal|neck|eye|crush) (?:wound|injury|trauma)|hit (?:his|her|my|their) head|deep (?:cut|wound|gash)|gash\w*|"
        r"amputat\w*|cut off (?:his|her|my) \w+|impaled|stabb\w*|gunshot\w*|gunm[ae]n|(?:been|was|got|is|were) shot|"
        r"(?:fell|fallen|falling|jumped|jump|jumping) (?:\w+ )?(?:off|from|out of|down|through)|fractur\w*|(?:run over|hit) by (?:a |the )?(?:car|truck|bus|van|train|motorbike)|"
        r"haslan\w*|scald\w*|cut (?:his|her|my|their) (?:wrist|throat|neck|artery)|(?:won'?t|will not|doesn'?t) stop bleeding|"
        r"bone (?:is )?(?:\w+ )?(?:out|showing|visible)|severe(?:ly)? (?:pain|hurt|burn\w*)|unbearable pain"
    ),
    "water": (
        r"(?:su|sular|suyu) (?:\w+ )?(?:yukseli\w*|boyum\w*|bel\w*|bogaz\w*)|sel(?:e| sular\w*| suyu\w*) (?:kapil\w*|gotur\w*|al\w*|sur\w*)|"
        r"(?:suya|akinti\w*|dalga\w*|denize|nehre|dereye) (?:kapil\w*|dustu|dusmus|gotur\w*)|suruklen\w*|"
        r"(?:arac|araba|arabanin|aracin|ev|evin|otobusun|minibusun)\w* (?:ust|cati|tepe)(?:un|sin)\w*|(?:catida|catinin ustunde) (?:kald\w*|mahsur|bekl\w*)|"
        r"(?:dere|nehir|irmak|baraj) (?:tas|pat)\w*|(?:ev|oda|bodrum|her yer|arac)\w* su (?:icinde|doldu|altinda)|yuzme bilm\w*|(?:can'?t|cannot) swim|"
        r"(?:gol|havuz|kanal|baraj)(?:e|a|une|una) (?:dustu|dusmus|kapil\w*)|"
        r"(?:water|flood\w*|river) (?:\w+ ){0,2}(?:rising|rises|up to|coming in|getting higher)|drown\w*|swept (?:away|off|into|out)|"
        r"(?:on|onto) (?:the |our |my |a )?(?:\w+ )?(?:roof|top of (?:the |our |my |a )?(?:car|van|bus|truck))|carried away by|tsunami"
    ),
    "electricity_and_blast": (
        r"(?:elektrik|elektrige|ceryan|cereyan)\w* (?:carp(?!inti)\w*|kapil\w*|tutul\w*)|electrocut\w*|electric(?:al)? shock|live wires?|"
        r"(?<!lastik )(?<!lastigi )(?<!lastigimiz )(?<!boru )(?<!borusu )patla(?:di|mis|yacak|ma|mada|dan|madan|malar)\w*|"
        r"explo(?:sion|sions|ded|des|de|ding)|blew up|blown up|blast|chemical (?:spill|leak)"
    ),
    "caught_inside": (
        r"(?:asansor|tunel|metro|bodrum|vagon|oda|banyo|arac|enkaz|bina|arabanin ic)\w*(?:de|da|te|ta) (?:kaldi|kilitli|kapali|sikis)\w*|"
        r"(?<!trafik )(?<!yol )(?<!yollar )sikis(?:ti|mis|tik|tim|ip|iyor)\w*|kapi\w* (?:\w+ )?(?:acilm[iu]\w*|acam\w*|kilitlen\w*)|"
        r"(?:beton|kolon|kiris|duvar|moloz|tas|bina|toprak|cati|dolap|merdiven)\w* altin(?:da|dan|dayiz|dayim|dalar)|altindan (?:\w+ ){0,2}ses\w*|"
        r"(?:komsu|insan|kisi|anne|baba|kardes|cocu[kg]|arkadas|ogl|kiz|es|dede|biri)\w* (?:\w+ )?altin(?:da|dalar|da kaldi)|"
        r"ses(?:ler|leri|i|ini)? (?:\w+ )?(?:geliyor|duy\w*)|(?:bagir|ciglik|inli|inil)\w*|(?:cikar|kurtar)(?:in|tin) (?:bizi|beni|onu|onlari)|"
        r"scream\w*|(?:cries|crying|calling|shouting|yelling|voices?|knocking|banging) (?:\w+ ){0,3}(?:under|below|beneath|inside|from|for help)|"
        r"(?:under|below|beneath|underneath) (?:\w+ ){0,2}(?:concrete|slab|building|wall|bricks?|beam|stairs|ceiling|roof|wreck\w*|ruins|house|column)|"
        r"(?:dolap|dolab|buzdolab|araba|arac|kamyon|vinc|agac|direk)\w* altinda (?:kal\w*|sikis\w*)|(?:bacag|kol|ayag|el)\w* (?:\w+ )?altinda|cikaram\w*|(?:ust|uzer)\w* (?:in(?:di|mis)|cok\w*)|"
        r"(?:building|house|block|wall|ceiling|roof|bridge)s? (?:\w+ )?(?:is |are |has |just )*(?:c(?:o|a)m(?:e|ing) down|falling|fell|fel|gone)|(?:c[oa]me|fell|falling|landed) (?:down )?on (?:my|his|her|our|the|us|me|him)|"
        r"(?:people|someone|somebody|kids?|children|man|woman) (?:\w+ )?(?:inside|under)|(?:tapping|knocking|banging) on|(?:iceri|icerde|iceride)\w* (?:insan|biri|cocuk|kisi)\w*|"
        r"pinned|wedged|jammed|trap(?:s|ping)|locked (?:in|inside)|(?:door|exit|window)s? (?:\w+ )?(?:won'?t|will not|doesn'?t|don'?t|can'?t|blocked)|"
        r"(?:get|pull|dig) (?:us|me|him|her|them) out|rescue (?:us|me|him|her|them)|(?:can'?t|cannot) (?:move|feel) (?:\w+ )?(?:legs?|arms?|body|feet)|mud ?slide|landslide|heyelan\w*"
    ),
    "birth": (
        r"dogur(?!gan)\w*|dogum\w* (?:\w+ )?(?:basl\w*|yap\w*|sanci\w*|gel\w*)|sanci(?:si|lari|lar|lan\w*)\w*|suyu geldi|"
        r"(?:in|into|going into|having) (?:active )?labou?r|labou?r (?:has )?started|contractions?|waters? (?:just |has |have )?(?:broke|broken)|giving birth|gave birth|"
        r"baby is (?:\w+ )?(?:coming|crowning)|miscarr\w*|dusuk yap\w*"
    ),
    "poison_and_cold": (
        r"(?:ilac|hap|camasir suyu|deterjan|zehir|asit)\w* (?:\w+ )?(?:ict[iu]|icmis|yuttu|yutmus|al(?:di|mis))|overdos\w*|poison\w*|carbon monoxide|"
        r"(?:took|taken|swallowed) (?:\w+ ){0,2}(?:pills?|tablets?|bleach|medicine|chemicals?|batter(?:y|ies))|"
        r"(?:snake|scorpion) bit\w*|yilan (?:sok|isir)\w*|akrep sok\w*|hipotermi\w*|donarak|donmak uzere\w*|hypotherm\w*|fr(?:ozen|eezing) to death|heat ?stroke"
    ),
    "not_responding": (
        r"hareketsiz\w*|hareket etm\w*|kendin(?:de|e|den) (?:degil|gelm\w*|gec(?:ti|mis)\w*)|(?:ses|yanit|karsilik) verm\w*|(?:goz\w*) acm\w*|"
        r"uyandiram\w*|yig[iu]l\w*|yerde yat\w*|can cekis\w*|olmek uzere\w*|cansiz\w*|ceset\w*|"
        r"(?:not|isn'?t|aren'?t|stopped|won'?t|doesn'?t|barely) (?:respon\w*|react\w*)|no response from|motionless|lifeless|out cold|unconcious|"
        r"(?:lying|laying|lies) (?:\w+ )?(?:on|in) (?:the )?(?:ground|floor|street|road|pavement)|"
        r"(?<!phone )(?<!phone is )(?<!battery )(?<!battery is )(?:dying|(?:going to|gonna|will) die)|(?:is|are|looks?|found|he'?s|she'?s) dead|dead (?:body|bodies|people|person)"
    ),
    "asking_for_medics": (
        r"ambulances?|paramedics?|medical emergency|(?:save|help) (?:his|her|my \w+'?s?) life|save (?:us|him|her|them|me)|"
        r"(?:acil|hemen) (?:doktor|saglikci)|saglik ekib\w*|kurtarma ekib\w*"
    ),
}
THREAT_SIGNS_RE = re.compile(r"\b(?:" + "|".join(_THREAT_SIGNS.values()) + r")\b")
# "ölüyor" (dying) and "oluyor" (happening), "donuyor" (freezing) and "dönüyor" (turning back) fold alike.
_DYING_TR_RE = re.compile(r"\böl(?:üyor|dü|müş|ecek)\w*|\bdonuyor(?:uz|um|lar)\b", re.IGNORECASE)
# "çöktü" (collapsed) and "çoktu" (there were many) fold to the same ASCII, so check the original spelling.
_COLLAPSE_TR_RE = re.compile(r"\bçök\w*", re.IGNORECASE)
# Only a threat word that is itself negated is dropped. Missing help ("no ambulance", "no fire truck")
# is not a negated threat, and any other threat in the report still makes it P1.
_NEGATED_THREAT_RE = re.compile(
    r"\b(?:no|not|without)\s+(?:any\s+|a\s+|one\s+(?:is\s+|was\s+)?)?"
    r"(?:fires?(?!\s*(?:truck|engine|brigade|fighter|department|crew|service|team|escape|exit|extinguisher))|"
    r"injur(?:y|ies|ed)|wounded|bleeding|trapped)\b"
    r"|\b(?:yarali|yaralanan|yangin|kanama|enkaz|gocuk|duman)(?:miz|imiz)?\s+(?:da\s+|de\s+)?yok\b(?!\s+mu)"
    r"|\bkimse\s+(?:\w+\s+)?yaralanmadi\b"
    r"|\byangin\s+(?:\w+\s+)?sondu(?:ruldu)?\b"
    r"|\b(?:no\s*one|nobody|none\s+of\s+us)\s+(?:is\s+|was\s+|got\s+)?(?:hurt|injured|wounded|trapped)\b"
    r"|\b(?:no|not)\s+(?:any\s+)?(?:smoke|hurt)\b"
    r"|\b(?:no|not|without|zero)\s+(?:any\s+|more\s+)?(?:flames?|blood|burns?|explosions?|flood\w*|screaming)\b"
    r"|\b(?:alev(?:ler)?|patlama|kan|yanik|kirik|ses|kaza|yarali|sel)\s+(?:da\s+|de\s+|falan\s+|filan\s+)?(?:yok|olmadi)\b(?!\s+mu)"
    r"|\b(?:kimse|hickimse|hic kimse)\s+(?:\w+\s+)?(?:yaralanmadi|olmedi|mahsur\s+degil|altinda\s+(?:degil|kalmadi)|yarali\s+degil)"
    # Help that is declined
    r"|\bambulans\w*\s+(?:\w+\s+)?(?:(?:gerek|luzum|ihtiyac\w*)\s+(?:yok|kalmadi)|(?:lazim|gerekli)\s+degil|istemiyor\w*|gerekm\w*)"
    r"|\b(?:don'?t|do\s+not|doesn'?t|didn'?t)\s+(?:\w+\s+)?(?:need|want|require|send)\s+(?:\w+\s+){0,2}(?:ambulances?|paramedics?|rescue)"
    r"|\bno\s+need\s+(?:for|to\s+send)\s+(?:\w+\s+){0,2}(?:ambulances?|paramedics?|rescue)"
    r"|\b(?:fires?|flames?|blaze)\s+(?:is|are|was|were)\s+(?:\w+\s+)?(?:out|put\s+out|extinguished)\b"
    # Harmless sayings, and equipment rather than fire
    r"|\bdying\s+(?:for|to)\b|\byangin\s+(?:tup|sondurucu|dolab|alarm|egitim|tatbikat|sigorta)\w*|\bfire\s+(?:alarm\s+test|drill|department)s?\b"
    r"|\b(?:telefon|anahtar|canta|gozluk|kulaklik|sapka)\w*\s+(?:\w+\s+)?(?:suya|denize|gole)\s+dustu\b"
    # The place, not a fire
    r"|\byangin\s+merdiven\w*|\bfire\s+(?:escape|exit|station)s?\b"
)
P2_KEYWORDS = re.compile(
    r"\b(?:engelli\w*|yasli\w*|tekerlekli|hamile\w*|bebek\w*|cocu[kg]\w*|kronik|hasta(?!ne)\w*|"
    r"yuruyem\w*|yatalak\w*|insulin\w*|diyaliz\w*|dialysis|bedridden|(?:can'?t|cannot|can not|unable to) walk|"
    r"elderly|disabled|wheelchairs?|pregnant|infants?|child(?:ren)?|vulnerable|mobility|"
    r"(?:[1-9]|1[0-9]) aylik|ikizler\w*|(?:8|9)\d yasind\w*|(?:8|9)\d years? old|\w*inem[ie]yor\w*|duym(?:uyor|az)\w*|isaret dili|sign language|"
    r"yenidogan\w*|lohusa\w*|gebe\w*|bebe\w*|mama(?:si|ya)?|alzheimer\w*|demans\w*|bunama\w*|otizm\w*|otisti\w*|"
    r"felcli\w*|gorme engel\w*|gozleri gorm\w*|isitm[ie]yor\w*|sagir\w*|protez\w*|baston\w*|koltuk degnek\w*|"
    r"kemoterapi\w*|kanser\w*|ameliyat\w*|(?:dede|babaanne|anneanne|nine)(?:m|miz|si)?\w*|"
    r"bab(?:y|ies)|newborns?|toddlers?|kids?|diapers?|expecting|months? along|due (?:any day|next week|soon)|breastfeed\w*|"
    r"blind|deaf|dementia|alzheimer'?s?|autis\w*|down syndrome|paraly[sz]ed|diabetic|cancer|chemo\w*|crutches|walking stick|"
    r"(?:a|her|his|my) (?:walker|cane)|frail|grand(?:ma|pa|mother|father|parents?)|nan|nana|seniors?|"
    r"(?:recovering|recent|had|after) (?:\w+ )?surgery)\b"
)
# Silence about danger is not an all-clear. A report counts as calm only when it says that people are
# fine, or only asks for an open area, supplies or directions. Everything else goes to a person first.
_ALL_WELL_RE = re.compile(
    r"\b(?:iyiyi[zm]|guvendeyi[zm]|(?:hepimiz|herkes|hepsi|durumumuz|cocuklar) (?:\w+ )?(?:iyi|guvende|saglam)|(?:bir ?sey(?:imiz|im)|sorun(?:umuz)?|sikinti(?:miz)?) yok|"
    r"(?:yarali|yaralanan)(?:miz|imiz)?\s+(?:da |de )?yok(?! mu)|kimse(?:ye)? (?:\w+ )?(?:yaralanmadi|bir ?sey olmadi)|"
    r"(?:nobody|no one|none of us) (?:is |was |got |has been )?(?:hurt|injured|trapped)|no injuries|"
    r"(?:we|i|all|everyone|everybody|both)(?:'re|'m| are| am| is|)(?: \w+){0,4} (?:fine|ok|okay|safe|unhurt|all right|alright|safely)|all good|feeling fine)\b"
)
_ONLY_ASKING_RE = re.compile(
    r"\b(?:(?:toplanma|acik|guvenli) (?:alan|yer)\w*|assembly (?:area|point)s?|open (?:area|space)|cadir (?:alan|kent)\w*|directions|"
    r"(?:nerede|nerde|nereye|where|which way|is there|how (?:do|can) (?:i|we)|(?:var|acik|uygun|serbest) mi)\b)"
)
_BUT_RE = re.compile(r"\b(?:ama|fakat|ancak|yalniz|lakin|but|however|except|although|though)\b")


def _sounds_calm(folded: str) -> bool:
    return bool(_ALL_WELL_RE.search(folded) or _ONLY_ASKING_RE.search(folded)) and not _BUT_RE.search(folded)


_NEGATED_NEED_RE = re.compile(r"\bhasta(?:miz)?\s+yok\b(?!\s+mu)")
COORD_PAIR_RE = re.compile(r"\b(-?\d{1,2}\.\d{3,8})\s*[,;\s]\s*(-?\d{1,3}\.\d{3,8})\b")
_TR_NUMBER_WORDS = {
    "bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
    "on": 10, "yirmi": 20, "otuz": 30, "kirk": 40, "elli": 50, "altmis": 60, "yetmis": 70, "seksen": 80,
    "doksan": 90, "yuz": 100,
}
_EN_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
}
_NUMBER_WORDS = {**_TR_NUMBER_WORDS, **_EN_NUMBER_WORDS}


def _number_phrase(words: dict[str, int], joiner: str) -> str:
    word = "(?:" + "|".join(words) + ")"
    return rf"{word}(?:{joiner}{word}){{0,5}}"


# One describing word may stand between the number and the noun ("3 old people", "3 agir yarali").
_TR_PEOPLE = (
    r"(?:(?:agir|hafif|kucuk)\s+)?"
    r"(?:kisi|vatandas|yarali|aile|engelli|yasli|hamile|bebek|cocu[kg]|hasta(?!ne)|kadin|erkek|yetiskin|ogrenci)\w*"
)
_EN_PEOPLE = (
    r"(?:(?:more|other|old|young|small|little|family)\s+)?"
    r"(?:people|persons?|adults?|child(?:ren)?|kids?|bab(?:y|ies)|infants?|m[ae]n|wom[ae]n|"
    r"elderly|seniors?|disabled|pregnant|wheelchair\s+users?|injured|wounded|trapped|"
    r"victims?|patients?|members?|residents?|students?)"
)
_TR_NUMBER = _number_phrase(_TR_NUMBER_WORDS, r"[ -]+")
_EN_NUMBER = _number_phrase(_EN_NUMBER_WORDS, r"(?: +(?:and|or) +|[ -]+)")
# Number words only pair with nouns of their own language: "on" is ten in Turkish, a preposition in English.
PEOPLE_COUNT_RE = re.compile(
    rf"\b(?:(?P<digits>\d{{1,3}})\s*(?:{_TR_PEOPLE}|{_EN_PEOPLE})"
    rf"|(?P<tr>{_TR_NUMBER})\s+{_TR_PEOPLE}|(?P<en>{_EN_NUMBER})\s+{_EN_PEOPLE})\b"
)
# "we are 7, at the park" and "there are 4 of us", but not "we are 5 minutes away".
_GROUP_SIZE_RE = re.compile(
    rf"\bwe(?:'re| are) (?:(?P<digits>\d{{1,3}})|(?P<en>{_EN_NUMBER}))(?=\s*(?:[,;!?]|\.(?!\d)|$))"
    rf"|\b(?:(?P<digits2>\d{{1,3}})|(?P<en2>{_EN_NUMBER})) of us\b"
)
# "3 people trapped, no, 5": a bare number counts only right after a correction word and before a pause.
# "no" needs its comma, because "No 5" is a street number.
_CORRECTION_RE = re.compile(
    r"(?:\s+[a-z']+){0,4}[\s,.;:-]*\b"
    r"(?:no\s*,|(?:no\s*,?\s*)?(?:sorry|wait|correction|actually|i mean|make that|hayir|pardon)\b[\s,:]*)\s*"
    rf"(?:(?P<digits>\d{{1,3}})|(?P<tr>{_TR_NUMBER})|(?P<en>{_EN_NUMBER}))(?=\s*(?:[,;!?]|\.(?!\d)|$))"
)
# Groups that can be added up when a report joins them with "and"/"ve". Words such as "people" or
# "injured" are left out, because they can include the other group.
_GROUPS = (
    ("adult", re.compile(r"\b(?:adults?|yetiskin\w*)$")),
    ("man", re.compile(r"\b(?:m[ae]n|erkek\w*)$")),
    ("woman", re.compile(r"\b(?:wom[ae]n|kadin\w*)$")),
    ("child", re.compile(r"\b(?:child(?:ren)?|kids?|cocu[kg]\w*)$")),
    ("baby", re.compile(r"\b(?:bab(?:y|ies)|infants?|bebek\w*)$")),
    ("elderly", re.compile(r"\b(?:elderly|seniors?|yasli\w*)$")),
)
_GROUP_LINK_RE = re.compile(r"\s*(?:,|,?\s*(?P<and>and|ve))\s*")

# Words worth reading through a one-letter typo. Only a missing, doubled, extra or swapped letter
# counts; a replaced letter counts in long words only, because it often makes another real word.
_TYPO_WORDS = (
    "enkaz", "enkazda", "altinda", "yarali", "yaralandi", "yaralilar", "yangin", "yanginda", "kanama", "kaniyor",
    "yikildi", "coktu", "mahsur", "bayildi", "baygin", "bilinci", "duman", "imdat", "nefes",
    "apartman", "alevler", "ambulans", "patlama", "sikisti",
    "tekerlekli", "engelli", "hamile", "yuruyemiyor",
    "trapped", "collapsed", "bleeding", "injured", "wounded", "burning", "buried", "rubble", "unconscious",
    "breathing", "smoke", "fire", "flames", "heart", "attack", "ambulance", "stroke", "explosion", "building", "wheelchair", "pregnant", "elderly", "disabled", "people", "children",
)
_NOT_TYPOS = frozenset({"yararli", "nefis", "tapped", "breeding", "coktur", "damad", "dumani", "fired", "fibre", "heat", "hear", "hearth"})
_DISTRICT_ENDINGS = ("", "da", "de", "ta", "te", "dan", "den", "nda", "nde", "dayiz", "deyiz", "ndayiz", "ndeyiz")
_TYPO_TARGETS: dict[str, list[tuple[str, int]]] = {}
for _word, _stem_length in [(w, len(w)) for w in _TYPO_WORDS] + [
    (name + ending, len(name)) for name in DISTRICT_COORDS if len(name) >= 5 for ending in _DISTRICT_ENDINGS
]:
    _TYPO_TARGETS.setdefault(_word[0], []).append((_word, _stem_length))
_WORD_RE = re.compile(r"[a-z]{4,20}")


def _one_typo_apart(typed: str, word: str, allow_replaced: bool) -> bool:
    start = 0
    while start < min(len(typed), len(word)) and typed[start] == word[start]:
        start += 1
    a, b = typed[start:], word[start:]
    if len(a) == len(b):
        swapped = len(a) >= 2 and a[0] == b[1] and a[1] == b[0] and a[2:] == b[2:]
        return swapped or (allow_replaced and a[1:] == b[1:])
    return a[1:] == b if len(a) == len(b) + 1 else a == b[1:]


@lru_cache(maxsize=4096)
def _corrected_word(typed: str) -> str:
    if typed in _NOT_TYPOS or _DISTRICT_RE.fullmatch(typed) or P1_KEYWORDS.fullmatch(typed) or P2_KEYWORDS.fullmatch(typed):
        return typed
    targets = _TYPO_TARGETS.get(typed[0], [])
    if any(typed == word for word, _ in targets):
        return typed
    for word, stem_length in targets:
        if abs(len(word) - len(typed)) <= 1 and _one_typo_apart(typed, word, allow_replaced=stem_length >= 9):
            return word
    return typed


def _read_report(text: str) -> tuple[str, list[str]]:
    """Fold the report and undo one-letter typos in the words that matter. Return it with the changes made."""
    fixes: dict[str, str] = {}

    def fix(match: re.Match[str]) -> str:
        word = _corrected_word(match[0])
        if word != match[0]:
            fixes[match[0]] = word
        return word

    return _WORD_RE.sub(fix, _fold(text)), [f"{typed} -> {word}" for typed, word in fixes.items()]


DEFAULT_STATION_COORDS = (41.0369, 28.9850)


@dataclass(frozen=True)
class TriageResult:
    priority: str
    people_count: int
    people_counts_mentioned: list[int]
    requires_accessible_shelter: bool
    district: str
    lat: float
    lng: float
    coords_estimated: bool
    location_recognized: bool
    places_mentioned: list[str]
    spelling_fixes: list[str]
    confirm_no_danger: bool
    raw_report: str
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 3)


def _extract_location(
    report_text: str, lat: float | None = None, lng: float | None = None
) -> tuple[float, float, str, bool, bool]:
    """Return (lat, lng, district, coords_estimated, location_recognized)."""
    places = _detect_places(report_text)
    # Two different districts in one report: do not guess which one the caller is in.
    district = places[0] if len(places) == 1 else ""
    if lat is not None and lng is not None:
        return round(float(lat), 6), round(float(lng), 6), district, False, True

    match = COORD_PAIR_RE.search(report_text)
    if match:
        parsed_lat = float(match.group(1))
        parsed_lng = float(match.group(2))
        if -90.0 <= parsed_lat <= 90.0 and -180.0 <= parsed_lng <= 180.0:
            return round(parsed_lat, 6), round(parsed_lng, 6), district, False, True

    if district:
        d_lat, d_lng = DISTRICT_COORDS[district]
        return d_lat, d_lng, district, True, True

    # No usable location: keep a city-centre placeholder so the pipeline can answer, but flag it.
    return DEFAULT_STATION_COORDS[0], DEFAULT_STATION_COORDS[1], "", True, False


# "Kartal'dan Pendik'e yuruduk", "walked from Fatih to Sisli": the caller has arrived at the second place.
_ARRIVED_TR_RE = re.compile(r"\s*[a-z]+'?(?:ya|ye|a|e)\s+(?:\w+\s+)?(?:yuruduk|yurudum|geldi[km]|geldim|vardi[km]|ulasti[km]|kacti[km]|gecti[km])\b")
_LEFT_EN_RE = re.compile(r"\b(?:walked|came|moved|got|arrived|escaped|ran|drove) (?:\w+ )?from $|\bfrom $")


def _left_behind(folded: str, match: re.Match[str]) -> bool:
    if _LEFT_EN_RE.search(folded, 0, match.start()):
        return bool(re.match(r" (?:to|(?:we|i) (?:have |just )?(?:reached|got to|arrived (?:at|in)))\b", folded[match.end():]))
    return bool(re.search(r"[dt][ae]n$", match[0]) and _ARRIVED_TR_RE.match(folded, match.end()))


def _detect_places(text: str) -> list[str]:
    """Return the places named in the report, one per district, in the order they appear."""
    by_district: dict[str, str] = {}
    folded = _read_report(text)[0]
    for match in _DISTRICT_RE.finditer(folded):
        if _left_behind(folded, match):
            continue
        place = match.group(1)
        by_district.setdefault(_PARENT_DISTRICT.get(place, place), place)
    return list(by_district.values())


def _number_from_words(phrase: str) -> int:
    """Read "yirmi bes" as 25 and "iki yuz" as 200. A range ("iki uc", "two or three") gives its upper end."""
    numbers: list[int] = []
    previous = 0
    for value in (_NUMBER_WORDS[w] for w in re.findall(r"[a-z]+", phrase) if w in _NUMBER_WORDS):
        if value == 100 and 0 < previous < 10:
            numbers[-1] *= 100
        elif value < 10 <= previous or 10 <= value < 100 == previous:
            numbers[-1] += value
        else:
            numbers.append(value)
        previous = value
    return max(numbers)


def _matched_number(match: re.Match[str]) -> int:
    if match["digits"]:
        return max(1, int(match["digits"]))
    return _number_from_words(match["tr"] or match["en"])


def _sum_of_groups(folded: str, matches: list[re.Match[str]]) -> tuple[int, set[int]]:
    """Add up groups like "2 men, 1 woman and 3 children". Return the largest sum and the matches in it."""
    best, members = 0, set()
    chain: list[int] = []
    names: set[str] = set()
    joined = False
    for i, match in enumerate(matches):
        name = next((n for n, pattern in _GROUPS if pattern.search(match[0])), "")
        link = _GROUP_LINK_RE.fullmatch(folded, matches[i - 1].end(), match.start()) if chain else None
        if not name or not link or name in names:
            chain, names, joined = [], set(), False
        if name:
            chain.append(i)
            names.add(name)
            joined = joined or bool(link and link["and"] and len(chain) > 1)
        # Adults already include men and women.
        overlap = "adult" in names and names & {"man", "woman"}
        total = sum(_matched_number(matches[k]) for k in chain)
        if joined and not overlap and total > best:
            best, members = total, set(chain)
    return best, members


def _detect_people(text: str) -> tuple[int, list[int]]:
    """Return the number of people to plan for and the different numbers named in the report, in order."""
    folded, _ = _read_report(text)
    matches = list(PEOPLE_COUNT_RE.finditer(folded))
    group_total, members = _sum_of_groups(folded, matches)
    counts: list[int] = []
    for i, match in enumerate(matches):
        number = _matched_number(match)
        # "bir" and "one" are mostly articles ("bir kadin", "no one injured"), and 1 is the default anyway.
        if match["digits"] or number > 1 or i in members:
            counts.append(number)
        correction = _CORRECTION_RE.match(folded, match.end())
        if correction:
            counts.append(_matched_number(correction))
    for match in _GROUP_SIZE_RE.finditer(folded):
        phrase = match["digits"] or match["digits2"]
        number = int(phrase) if phrase else _number_from_words(match["en"] or match["en2"])
        if number > 1:
            counts.append(number)
    # The highest number is the safe one, because it sets the shelter capacity.
    return max([1, group_total, *counts]), list(dict.fromkeys(counts))


def _is_life_threat(report_text: str) -> bool:
    remaining = _NEGATED_THREAT_RE.sub(" ", _read_report(report_text)[0])
    return bool(
        P1_KEYWORDS.search(remaining)
        or THREAT_SIGNS_RE.search(remaining)
        or _COLLAPSE_TR_RE.search(report_text)
        or _DYING_TR_RE.search(report_text)
    )


def triage_emergency_report(report_text: str, lat: float | None = None, lng: float | None = None) -> dict[str, Any]:
    """Classify an evacuation/emergency report into P1, P2, or P3 priority."""
    cleaned = str(report_text or "").strip()
    if not cleaned:
        raise ValueError("report_text must not be empty")

    folded, spelling_fixes = _read_report(cleaned)
    people_count, people_counts = _detect_people(cleaned)

    is_p1 = _is_life_threat(cleaned)
    is_p2 = bool(P2_KEYWORDS.search(_NEGATED_NEED_RE.sub(" ", folded)))

    if is_p1:
        priority = "P1_LIFE_THREAT"
        summary = "Immediate life-safety hazard detected; needs a rescue team. In a real emergency call 112."
    elif is_p2:
        priority = "P2_VULNERABLE_EVAC"
        summary = "Vulnerable passenger group detected; prefer accessible shelter and nearest vehicle."
    else:
        priority = "P3_GENERAL_EVAC"
        summary = "Standard evacuation request; route to nearest shelter with sufficient capacity."

    confirm_no_danger = not is_p1 and not _sounds_calm(folded)
    if confirm_no_danger:
        summary += " No danger word was found. Ask whether anyone is hurt or trapped before treating it as safe."

    resolved_lat, resolved_lng, district, estimated, recognized = _extract_location(cleaned, lat=lat, lng=lng)
    places = _detect_places(cleaned)
    if not recognized and len(places) > 1:
        summary += (
            f" More than one place mentioned ({', '.join(places)}): the coordinates and shelters are a Taksim "
            "placeholder. Ask which one the caller is in before routing anyone."
        )
    elif not recognized:
        summary += (
            " Location not recognised: the coordinates and shelters are a Taksim placeholder. "
            "Ask for the district or coordinates before routing anyone."
        )
    if people_count > max(people_counts, default=1):
        summary += (
            f" Several groups of people mentioned: added up to {people_count}. Confirm the total with the caller."
        )
    elif len(people_counts) > 1:
        summary += (
            f" More than one number of people mentioned ({', '.join(map(str, people_counts))}): the highest, "
            f"{people_count}, is used. Confirm the total with the caller."
        )
    if spelling_fixes:
        summary += f" Spelling read as: {', '.join(spelling_fixes)}. Check it against the report."
    result = TriageResult(
        priority=priority,
        people_count=people_count,
        people_counts_mentioned=people_counts,
        requires_accessible_shelter=is_p2,
        district=district or "unknown",
        lat=resolved_lat,
        lng=resolved_lng,
        coords_estimated=estimated,
        location_recognized=recognized,
        places_mentioned=places,
        spelling_fixes=spelling_fixes,
        confirm_no_danger=confirm_no_danger,
        raw_report=cleaned[:500],
        summary=summary,
    )
    return result.to_dict()


_BQ_CLIENT_CACHE: dict[str, Any] = {"project_id": None, "client": None}
_BQ_COUNT_CACHE: dict[str, int] = {}


def get_shelter_catalog_count(bq_client: Any = None, dataset_fqn: str | None = None) -> int:
    """Return total shelter row count in BigQuery (cached per dataset FQN) or offline catalog size."""
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    if bq_client is None or not project_id:
        return len(SAMPLE_SHELTERS)
    fqn = dataset_fqn or f"{project_id}.evac_dispatch.evac_shelters"
    if fqn in _BQ_COUNT_CACHE:
        return _BQ_COUNT_CACHE[fqn]
    try:
        rows = list(bq_client.query(f"SELECT COUNT(*) AS cnt FROM `{fqn}`").result())
        cnt = int(dict(rows[0])["cnt"]) if rows else len(SAMPLE_SHELTERS)
        if cnt > 0:
            _BQ_COUNT_CACHE[fqn] = cnt
            return cnt
    except Exception:
        pass
    return len(SAMPLE_SHELTERS)


def get_bigquery_client() -> Any:
    """Return a lazily cached BigQuery client when BQ_PROJECT_ID is configured, else None."""
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    if not project_id:
        return None
    if _BQ_CLIENT_CACHE["project_id"] == project_id and _BQ_CLIENT_CACHE["client"] is not None:
        return _BQ_CLIENT_CACHE["client"]
    try:
        from google.cloud import bigquery  # type: ignore

        client = bigquery.Client(project=project_id, location="EU")
        _BQ_CLIENT_CACHE["project_id"] = project_id
        _BQ_CLIENT_CACHE["client"] = client
        return client
    except Exception:
        return None


def build_bigquery_shelter_query(dataset_fqn: str = "evac_dispatch.evac_shelters") -> str:
    """Build a parameterized BigQuery GIS query using ST_DISTANCE, ST_GEOGPOINT, and Bosphorus-side ordering."""
    return (
        "SELECT\n"
        "  shelter_id,\n"
        "  name,\n"
        "  district,\n"
        "  side,\n"
        "  (side = @incident_side) AS same_side,\n"
        "  ST_Y(location) AS lat,\n"
        "  ST_X(location) AS lng,\n"
        "  capacity,\n"
        "  accessible,\n"
        "  ROUND(ST_DISTANCE(ST_GEOGPOINT(ST_X(location), ST_Y(location)), ST_GEOGPOINT(@lng, @lat)) / 1000.0, 3) AS distance_km\n"
        f"FROM `{dataset_fqn}`\n"
        "WHERE capacity >= @min_capacity\n"
        "  AND (@require_accessible = FALSE OR accessible = TRUE)\n"
        "ORDER BY CASE WHEN side = @incident_side THEN 0 ELSE 1 END, distance_km ASC, capacity DESC\n"
        "LIMIT @limit"
    )


def query_nearest_shelters(
    lat: float,
    lng: float,
    min_capacity: int = 1,
    require_accessible: bool = False,
    limit: int = 3,
    bq_client: Any = None,
    dataset_fqn: str | None = None,
) -> dict[str, Any]:
    """Find nearest assembly shelters via BigQuery (when configured) or offline Haversine fallback."""
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    fqn = dataset_fqn or (f"{project_id}.evac_dispatch.evac_shelters" if project_id else "evac_dispatch.evac_shelters")
    sql = build_bigquery_shelter_query(fqn)
    incident_side = _bosphorus_side(float(lat), float(lng))

    if bq_client is not None and project_id:
        try:
            from google.cloud import bigquery  # type: ignore

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("lat", "FLOAT64", float(lat)),
                    bigquery.ScalarQueryParameter("lng", "FLOAT64", float(lng)),
                    bigquery.ScalarQueryParameter("incident_side", "STRING", incident_side),
                    bigquery.ScalarQueryParameter("min_capacity", "INT64", int(min_capacity)),
                    bigquery.ScalarQueryParameter("require_accessible", "BOOL", bool(require_accessible)),
                    bigquery.ScalarQueryParameter("limit", "INT64", int(limit)),
                ]
            )
            rows = [dict(row) for row in bq_client.query(sql, job_config=job_config).result()]
            return {
                "source": "bigquery",
                "catalog_count": get_shelter_catalog_count(bq_client=bq_client, dataset_fqn=fqn),
                "query": sql,
                "shelters": rows,
            }
        except Exception as exc:
            return {
                "source": "offline-fallback",
                "catalog_count": len(SAMPLE_SHELTERS),
                "fallback_reason": str(exc),
                "query": sql,
                "shelters": _rank_offline_shelters(lat, lng, min_capacity, require_accessible, limit),
            }

    return {
        "source": "offline-fallback",
        "catalog_count": len(SAMPLE_SHELTERS),
        "query": sql,
        "shelters": _rank_offline_shelters(lat, lng, min_capacity, require_accessible, limit),
    }


_ANATOLIA_DISTRICTS = {
    "adalar",
    "atasehir",
    "ataşehir",
    "beykoz",
    "cekmekoy",
    "çekmeköy",
    "kadikoy",
    "kadıköy",
    "kartal",
    "maltepe",
    "pendik",
    "sancaktepe",
    "sultanbeyli",
    "sile",
    "şile",
    "tuzla",
    "umraniye",
    "ümraniye",
    "uskudar",
    "üsküdar",
}

_BOSPHORUS_CENTERLINE = [
    (40.900, 28.950),
    (40.990, 29.005),
    (41.020, 29.009),
    (41.045, 29.026),
    (41.070, 29.050),
    (41.120, 29.073),
    (41.170, 29.095),
    (41.225, 29.120),
]


def _bosphorus_side(lat: float, lng: float, district: str = "") -> str:
    """Classify an Istanbul coordinate/district as 'anatolia' or 'europe' relative to the Bosphorus."""
    dn = district.strip().lower()
    if dn in _ANATOLIA_DISTRICTS:
        return "anatolia"
    pts = _BOSPHORUS_CENTERLINE
    if lat <= pts[0][0]:
        border_lng = pts[0][1]
    elif lat >= pts[-1][0]:
        border_lng = pts[-1][1]
    else:
        border_lng = pts[-1][1]
        for (lat0, lng0), (lat1, lng1) in zip(pts, pts[1:]):
            if lat0 <= lat <= lat1:
                t = (lat - lat0) / (lat1 - lat0)
                border_lng = lng0 + t * (lng1 - lng0)
                break
    return "anatolia" if lng >= border_lng else "europe"


def _rank_offline_shelters(
    lat: float,
    lng: float,
    min_capacity: int,
    require_accessible: bool,
    limit: int,
) -> list[dict[str, Any]]:
    incident_side = _bosphorus_side(float(lat), float(lng))
    candidates: list[dict[str, Any]] = []
    for item in SAMPLE_SHELTERS:
        if item["capacity"] < int(min_capacity):
            continue
        if require_accessible and not item["accessible"]:
            continue
        enriched = dict(item)
        enriched["distance_km"] = haversine_km(float(lat), float(lng), item["lat"], item["lng"])
        enriched["same_side"] = item.get("side") == incident_side
        candidates.append(enriched)

    candidates.sort(key=lambda s: (0 if s["same_side"] else 1, s["distance_km"], -s["capacity"]))
    return candidates[: max(1, int(limit))]


def _post_json(url: str, payload: dict[str, Any], timeout_s: float = 5.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


# A checked accessible area further away than this loses to a nearer one whose access is unknown.
MAX_VERIFIED_DETOUR_KM = 5.0


def _accessibility(shelter: dict[str, Any]) -> str:
    """The AFAD rows carry no access information, so their False means "not known"."""
    if shelter["accessible"]:
        return "verified"
    return "unknown" if str(shelter["shelter_id"]).startswith("AFAD-") else "not_accessible"


def find_shelters(triage: dict[str, Any], bq_client: Any = None) -> dict[str, Any]:
    """Rank assembly areas for a triaged report. The first one is the one to use."""

    def search(min_capacity: int, require_accessible: bool, limit: int = 3) -> dict[str, Any]:
        found = query_nearest_shelters(
            lat=triage["lat"],
            lng=triage["lng"],
            min_capacity=min_capacity,
            require_accessible=require_accessible,
            limit=limit,
            bq_client=bq_client,
        )
        found["shelters"] = [{**s, "accessibility": _accessibility(s)} for s in found["shelters"]]
        return found

    needs_access = triage["requires_accessible_shelter"]
    lookup = search(triage["people_count"], needs_access)
    if needs_access and (not lookup["shelters"] or lookup["shelters"][0]["distance_km"] > MAX_VERIFIED_DETOUR_KM):
        wider = search(triage["people_count"], False, limit=6)
        wider["shelters"] = [s for s in wider["shelters"] if s["accessibility"] != "not_accessible"][:3]
        if wider["shelters"]:
            lookup = wider
    if not lookup["shelters"]:
        lookup = search(1, False)
    lookup["accessibility_unverified"] = needs_access and lookup["shelters"][0]["accessibility"] != "verified"
    return lookup


def build_drill_request(triage: dict[str, Any], shelter: dict[str, Any]) -> dict[str, Any] | None:
    """What the TaksiTelsiz drill desk gets. It never holds the report text, which may name people."""
    if not triage["location_recognized"]:
        return None
    return {
        "priority": triage["priority"],
        "people_count": min(triage["people_count"], 500),
        "accessible": triage["requires_accessible_shelter"],
        "lat": triage["lat"],
        "lng": triage["lng"],
        "shelter_id": shelter["shelter_id"],
    }


def dispatch_evacuation(
    report: dict[str, Any],
    shelter: dict[str, Any],
    dispatch_base_url: str | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Prepare a rescue-team request (P1) or a TaksiTelsiz evacuation vehicle job (P2 and P3).

    A life threat never goes to a taxi. No rescue service is connected, so a P1 is only ever
    prepared here, and the caller is told to ring 112.
    """
    is_p1 = report["priority"] == "P1_LIFE_THREAT"
    result: dict[str, Any] = {
        "dry_run": bool(dry_run),
        "team": "rescue" if is_p1 else "vehicle",
        "call_112": is_p1,
        "target_url": None,
        "rescue_payload": None,
        "job_payload": None,
        "job_response": None,
    }
    if not report.get("location_recognized", True):
        # The coordinates are a placeholder, so there is no address to send anyone to.
        return {**result, "held": "location_not_recognised"}

    if is_p1:
        result["target_url"] = "dry-run://rescue-team"
        result["rescue_payload"] = {
            "report": report["raw_report"],
            "people_count": report["people_count"],
            "lat": report["lat"],
            "lng": report["lng"],
        }
        return result if dry_run else {**result, "held": "needs_rescue_team"}

    if report.get("confirm_no_danger") and not dry_run:
        # It may be a life threat in words we do not know. A person asks before a vehicle is sent.
        return {**result, "held": "ask_about_danger"}

    base_url = (dispatch_base_url or os.environ.get("TAKSI_TELSIZ_URL", "")).rstrip("/")
    result["dry_run"] = bool(dry_run or not base_url)
    result["target_url"] = base_url or "dry-run://local"
    result["job_payload"] = {
        "customerText": (
            f"[{report['priority']}] {report['raw_report']} | Hedef: {shelter['name']} ({report['lat']}, {report['lng']})"
        ),
        "customerPhone": "",
        "source": "afet-telsiz-adk",
        "selectionMode": "nearest",
    }
    if not result["dry_run"]:
        try:
            result["job_response"] = _post_json(f"{base_url}/api/jobs", result["job_payload"])
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            result["error"] = str(exc)
    return result


def run_evacuation_pipeline(
    report_text: str,
    lat: float | None = None,
    lng: float | None = None,
    dry_run: bool = True,
    dispatch_base_url: str | None = None,
    bq_client: Any = None,
) -> dict[str, Any]:
    """Run the full 3-stage evacuation pipeline: triage -> shelter lookup -> dispatch."""
    triage = triage_emergency_report(report_text, lat=lat, lng=lng)
    lookup = find_shelters(triage, bq_client=bq_client)
    selected, *alternatives = lookup["shelters"]
    return {
        "triage": triage,
        "shelter_source": lookup["source"],
        "selected_shelter": selected,
        "alternative_shelters": alternatives,
        "accessibility_unverified": lookup["accessibility_unverified"],
        "bigquery_sql": lookup["query"],
        "dispatch": dispatch_evacuation(triage, selected, dispatch_base_url=dispatch_base_url, dry_run=dry_run),
        "drill_request": build_drill_request(triage, selected),
    }


def build_adk_agent(model: str = "gemini-2.5-flash") -> Any:
    """Create the Google ADK SequentialAgent pipeline when google-adk is installed."""
    from google.adk.agents import LlmAgent, SequentialAgent  # type: ignore

    triage_agent = LlmAgent(
        name="evac_triage_agent",
        model=model,
        instruction=(
            "Classify incoming emergency or evacuation reports into P1_LIFE_THREAT, "
            "P2_VULNERABLE_EVAC, or P3_GENERAL_EVAC using triage_emergency_report."
        ),
        tools=[triage_emergency_report],
    )

    shelter_agent = LlmAgent(
        name="evac_shelter_agent",
        model=model,
        instruction=(
            "Query the nearest safe assembly shelter with sufficient capacity using "
            "query_nearest_shelters (BigQuery GEOGRAPHY ST_DISTANCE)."
        ),
        tools=[query_nearest_shelters],
    )

    dispatch_agent = LlmAgent(
        name="evac_dispatch_agent",
        model=model,
        instruction=(
            "Prepare a rescue-team request for P1 reports, or a nearest-vehicle job for P2 and P3, "
            "via dispatch_evacuation. Never send a taxi to a P1 report."
        ),
        tools=[dispatch_evacuation],
    )

    return SequentialAgent(
        name="afet_telsiz_evac_pipeline",
        sub_agents=[triage_agent, shelter_agent, dispatch_agent],
    )


# Expose `root_agent` only when google-adk is available in the runtime.
try:
    root_agent = build_adk_agent(os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"))
except ImportError:
    root_agent = None


if __name__ == "__main__":
    sample = "Kadikoy Iskele onunde deprem sonrasi 3 kisilik yarali aile var, acil tahliye lazim"
    print(json.dumps(run_evacuation_pipeline(sample, dry_run=True), ensure_ascii=False, indent=2))
