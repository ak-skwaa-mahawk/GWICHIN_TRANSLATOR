"""
GSCI Sound Chart mapping extracted from the Gwich'in Topical Dictionary
(Gwich'in Social and Cultural Institute, 6th Ed., March 2009, pp. 14-17).
"""

CONSONANTS = {
    "'": "sharp, abrupt stop (glottal stop)",
    "b": "same as English baby",
    "ch": "same as English chair",
    "ch'": "ch with a sharp, abrupt stop",
    "d": "same as English door, doctor",
    "dh": "same as English this",
    "dl": "same as English sadly",
    "dr": "same as English drum",
    "dz": "same as English edge",
    "ddh": "d plus th as in this",
    "dzh": "similar to gee with the g more drawn out",
    "f": "same as English frying pan",
    "g": "same as give, trigger",
    "gh": "similar to French rouge",
    "gw": "same as Gwendolyn",
    "ghw": "similar to roy in French royal",
    "h": "same as English hat, has",
    "j": "same as English just",
    "k": "same as English kite",
    "k'": "k with a sharp, abrupt stop or breath",
    "kh": "similar to German ch in Bach",
    "kw": "same as English quest, queen",
    "l": "same as English low, mellow",
    "ł": "l with air coming out of both sides of the tongue",
    "m": "same as English mouse, milk",
    "n": "same as English good",
    "nd": "same as English end, sand",
    "nj": "same as nj in Punjab",
    "r": "same as English read, pin",
    "s": "same as English",
    "sh": "same as English",
    "sr": "equivalent to shr in shrew, shroud",
    "t": "same as English",
    "t'": "t with a sharp, abrupt stop or breath",
    "th": "same as English thin, thick",
    "tł": "similar to cl in clean, clear without vocal cord movement",
    "tł'": "tł with a sharp, abrupt stop",
    "tr": "same as English",
    "tr'": "tr followed with a sharp, abrupt stop",
    "ts": "same as English bets, cats",
    "ts'": "ts with a sharp, abrupt stop",
    "tsh": "similar to ch with heavier pronunciation on ch",
    "tth": "similar to t with th as in thin",
    "tth'": "tth with a sharp, abrupt stop",
    "v": "same as English",
    "y": "same as English",
}

VOWELS = {
    "i": "same as English grin, sin",
    "e": "same as English met, let, bet",
    "a": "same as English shut, gut, nut",
    "o": "similar to English coke, poke",
    "u": "same as English toot, boot, took",
    "ii": "same as English bee, see, knee",
    "ee": "same as English bay, lay, way",
    "aa": "similar to a in Albert",
    "oo": "same as English in go",
    "uu": "same as English in moon, toque",
}

# Nasalized vowels (hook placed under the vowel gives a nasal or 'n' sound)
NASAL_VOWELS = ("ą", "ę", "į", "ǫ", "ų", "ąą", "ęę", "įį", "ǫǫ", "ųų")

VOWEL_COMBINATIONS = {
    "ao": ("gaołii", "I expect", "same as English cow, town, pout"),
    "eu": ("dizheu", "cow moose", "similar to English eh followed with oo"),
    "aii": ("taii", "trail, road, street", "similar to English a with ee following"),
    "eii": ("gwileii", "she/he/it is poor", "similar to English eh with ee following"),
    "ai": ("vatai'", "its handle", "a with short English ee, sharp abrupt stop"),
}

# Low tone minimal pairs from the chart
LOW_TONE_MINIMAL_PAIRS = [
    ("zhuh", "snow", "zhùh", "wolf"),
    ("shuh", "drum", "shùh", "wart"),
    ("khah", "packsack", "khàh", "war club"),
    ("shih", "grizzly bear", "shìh", "food"),
    ("sryuh", "inconnu", "sryùh", "robin"),
]

# Possessed forms showing low-tone placement after the second set of consonants
POSSESSED_TONE_EXAMPLES = [
    ("srìi", "knife", "vizrìi'", "his knife"),
    ("ts'eh", "hat, cap", "vits'èe'", "his hat, his cap"),
    ("tàh", "socks", "vitàh'", "her socks"),
    ("tr'ih", "boat", "vitr'ìi'", "his boat"),
]
