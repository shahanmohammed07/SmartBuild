"""Names, cities and limits shared by the price updater."""
import re
import unicodedata

BULLETIN_PAGE = "https://ihsa.gov.iq/ar/DynamicPage/Menu/76"
REBAR_PAGE = "https://alhadeedonline.com/en"

# key: (English name, Arabic name printed in the bulletin, unit)
MATERIALS = {
    "ordinaryBrick": ("Ordinary brick", "طابوق عادي", "1,000 pieces"),
    "jumhouriBrick": ("Jumhouri brick", "طابوق جمهوري", "1,000 pieces"),
    "thermostone": ("Thermostone block", "ثرمستون", "1,000 pieces"),
    "largeBlock": ("Large concrete block", "بلوك حجم كبير", "1,000 pieces"),
    "mediumBlock": ("Medium concrete block", "بلوك حجم متوسط", "1,000 pieces"),
    "smallBlock": ("Small concrete block", "بلوك حجم صغير", "1,000 pieces"),
    "ordinaryCement": ("Ordinary cement", "سمنت عادي", "tonne"),
    "resistantCement": ("Sulphate-resistant cement", "سمنت مقاوم", "tonne"),
    "whiteCement": ("White cement", "سمنت ابيض", "tonne"),
    "gypsum": ("Gypsum plaster (bork)", "بورك", "tonne"),
    "rebar": ("Reinforcing steel", "حديد شيش", "tonne"),
    "blackSand": ("Black sand", "رمل اسود", "m³"),
    "redSand": ("Red sand", "رمل احمر", "m³"),
    "ordinaryGravel": ("Ordinary gravel", "حصو عادي", "m³"),
    "crushedGravel": ("Crushed gravel", "حصو مكسر", "m³"),
    "ordinaryTile": ("Ceramic tile", "سيراميك", "m²"),
    "woodDoor": ("Wood door", "ابواب خشب جام", "m²"),
    "woodSheetDoor": ("Teak (saj) wood door", "ابواب خشب صاج", "m²"),
    "steelDoor": ("Steel door", "ابواب حديد", "m²"),
    "steelWindow": ("Steel window", "شبابيك حديدية", "m²"),
    "aluminumWindow": ("Aluminium window", "شبابيك المنيوم", "m²"),
}

# city id: (market city, Arabic governorate name, None when the bulletin has no column for it)
CITIES = {
    "nineveh": ("Mosul", "نينوى"), "kirkuk": ("Kirkuk", "كركوك"), "diyala": ("Baqubah", "ديالى"),
    "anbar": ("Ramadi", "الانبار"), "baghdad": ("Baghdad", "بغداد"), "babil": ("Hillah", "بابل"),
    "karbala": ("Karbala", "كربلاء"), "wasit": ("Kut", "واسط"), "saladin": ("Tikrit", "صلاح الدين"),
    "najaf": ("Najaf", "النجف"), "qadisiyah": ("Diwaniyah", "القادسية"), "muthanna": ("Samawah", "المثنى"),
    "dhiqar": ("Nasiriyah", "ذي قار"), "maysan": ("Amarah", "ميسان"), "basra": ("Basra", "البصرة"),
    "erbil": ("Erbil", None), "duhok": ("Duhok", None),
    "sulaymaniyah": ("Sulaymaniyah", None), "halabja": ("Halabja", None),
}
CITY_BY_MARKET = {market.lower(): cid for cid, (market, _) in CITIES.items()}
# Cities with no mill of their own borrow the closest listed Kurdistan market.
NEAREST_REBAR = {"duhok": "erbil", "halabja": "sulaymaniyah"}

WAGE_COLUMNS = ("engineer", "admin", "unskilled", "guard", "semiSkilled", "skilled")

MONTHS = {
    "كانون الثاني": 1, "شباط": 2, "اذار": 3, "نيسان": 4, "ايار": 5, "حزيران": 6,
    "تموز": 7, "اب": 8, "ايلول": 9, "تشرين الاول": 10, "تشرين الثاني": 11, "كانون الاول": 12,
}

_MARKS = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069\u0640\u064b-\u0652]")


def letters(text: str) -> str:
    """Arabic letters only, with spelling variants folded together."""
    text = _MARKS.sub("", unicodedata.normalize("NFKC", text))
    text = text.translate(str.maketrans("أإآٱىیکھہ", "ااااييكهه"))
    return "".join(ch for ch in text if "\u0621" <= ch <= "\u064a")


def month_from_caption(caption: str):
    """Month number named in a bulletin title, longest name first so 'اب' cannot match inside a word."""
    words = [letters(w) for w in re.split(r"[\s\d]+", unicodedata.normalize("NFKC", caption)) if letters(w)]
    joined = " " + " ".join(words) + " "
    joined = joined.replace(" لشهر", " ").replace(" شهر", " ")
    joined = " " + " ".join(joined.split()) + " "
    for name in sorted(MONTHS, key=len, reverse=True):
        if f" {name} " in joined:
            return MONTHS[name]
    return None
