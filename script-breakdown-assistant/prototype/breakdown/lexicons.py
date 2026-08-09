"""Domain lexicons and trigger phrases.

These are the rule-layer's knowledge. In the production system they are the bootstrap that
generates weak labels for annotation and the fallback the learned extractors are measured
against; nothing here is expected to survive contact with an open vocabulary on its own.
"""

# Verbs that imply a character physically handles an object. The presence of one of these
# governing a noun is the strongest cheap signal that separates a prop from set dressing.
MANIPULATION_VERBS = {
    "grab", "grabs", "grabbed", "hold", "holds", "held", "pick", "picks", "picked",
    "draw", "draws", "drew", "pour", "pours", "poured", "load", "loads", "loaded",
    "hand", "hands", "handed", "throw", "throws", "threw", "unfold", "unfolds",
    "drop", "drops", "dropped", "slam", "slams", "slammed", "lift", "lifts", "lifted",
    "carry", "carries", "carried", "open", "opens", "opened", "close", "closes",
    "slide", "slides", "slid", "push", "pushes", "pushed", "pull", "pulls", "pulled",
    "take", "takes", "took", "reach", "reaches", "reached", "set", "sets", "put", "puts",
    "wave", "waves", "waved", "raise", "raises", "raised", "clutch", "clutches",
    "shove", "shoves", "shoved", "toss", "tosses", "tossed", "wield", "wields",
    "sip", "sips", "sipped", "drink", "drinks", "drank", "eat", "eats", "ate",
    "light", "lights", "lit", "fire", "fires", "fired", "aim", "aims", "aimed",
    "check", "checks", "checked", "read", "reads", "flip", "flips", "flipped",
    "wipe", "wipes", "wiped", "button", "buttons", "buttoned", "zip", "zips",
    "wear", "wears", "wore", "pockets", "pocket", "swings", "swing", "unlock", "unlocks",
}

PROP_NOUNS = {
    "mug", "cup", "glass", "bottle", "flask", "thermos", "plate", "tray", "napkin",
    "revolver", "pistol", "gun", "rifle", "shotgun", "knife", "blade", "bat", "crowbar",
    "phone", "cellphone", "smartphone", "radio", "walkie", "laptop", "tablet", "camera",
    "briefcase", "suitcase", "backpack", "duffel", "bag", "purse", "wallet", "envelope",
    "letter", "note", "notebook", "journal", "map", "photograph", "photo", "polaroid",
    "newspaper", "magazine", "book", "ledger", "folder", "file", "document", "passport",
    "key", "keys", "keyring", "lighter", "cigarette", "cigar", "matchbook", "match",
    "watch", "pocketwatch", "ring", "necklace", "locket", "bracelet", "badge", "medal",
    "coin", "cash", "banknote", "briefcase", "syringe", "bandage", "flashlight", "torch",
    "lantern", "candle", "umbrella", "rope", "chain", "handcuffs", "shovel", "axe",
    "hammer", "wrench", "screwdriver", "toolbox", "canteen", "sandwich", "pie", "coffee",
    "whiskey", "beer", "wine", "pill", "bottle", "ticket", "boarding", "cheque", "check",
    "guitar", "violin", "microphone", "binoculars", "compass", "stopwatch", "grenade",
    "walkie-talkie", "cassette", "tape", "disk", "usb", "drive", "remote", "clipboard",
}

WARDROBE_NOUNS = {
    "jacket", "coat", "overcoat", "trench", "parka", "blazer", "suit", "tuxedo", "dress",
    "gown", "skirt", "blouse", "shirt", "t-shirt", "sweater", "hoodie", "cardigan",
    "trousers", "pants", "jeans", "shorts", "uniform", "apron", "overalls", "vest",
    "waistcoat", "tie", "bowtie", "scarf", "gloves", "glove", "hat", "cap", "helmet",
    "beanie", "boots", "boot", "shoes", "sneakers", "heels", "sandals", "socks",
    "belt", "suspenders", "cloak", "robe", "pajamas", "swimsuit", "veil", "mask",
    "sunglasses", "glasses", "spectacles", "wig", "costume", "armor", "armour",
}

VEHICLE_NOUNS = {
    "car", "sedan", "truck", "pickup", "van", "bus", "taxi", "cab", "motorcycle", "bike",
    "bicycle", "scooter", "jeep", "suv", "ambulance", "firetruck", "police", "cruiser",
    "convertible", "mustang", "limousine", "limo", "tractor", "forklift", "train",
    "subway", "tram", "boat", "ship", "yacht", "ferry", "canoe", "helicopter", "chopper",
    "plane", "airplane", "jet", "hovercraft", "snowmobile", "tank", "wagon", "carriage",
}

ANIMAL_NOUNS = {
    "dog", "puppy", "cat", "kitten", "horse", "pony", "cow", "bull", "sheep", "goat",
    "pig", "chicken", "rooster", "duck", "goose", "bird", "crow", "raven", "hawk",
    "eagle", "owl", "snake", "rat", "mouse", "rabbit", "wolf", "bear", "lion", "tiger",
    "monkey", "elephant", "camel", "donkey", "mule", "fish", "parrot",
}

SET_DRESSING_NOUNS = {
    "table", "chair", "stool", "booth", "counter", "bar", "desk", "sofa", "couch",
    "armchair", "bed", "bunk", "shelf", "bookshelf", "cabinet", "dresser", "wardrobe",
    "mirror", "rug", "carpet", "curtain", "blind", "lamp", "chandelier", "poster",
    "painting", "clock", "jukebox", "register", "fridge", "refrigerator", "stove",
    "oven", "sink", "fireplace", "safe", "locker", "crate", "barrel", "sign", "neon",
    "banner", "fence", "gate", "bench", "streetlight", "payphone", "vending",
}

BACKGROUND_NOUNS = {
    "crowd", "crowds", "patrons", "customers", "commuters", "passers-by", "passersby",
    "pedestrians", "bystanders", "onlookers", "shoppers", "diners", "drinkers",
    "students", "soldiers", "guards", "officers", "nurses", "doctors", "reporters",
    "photographers", "mourners", "guests", "dancers", "workers", "protesters", "extras",
}

GREENERY_NOUNS = {
    "tree", "trees", "bush", "bushes", "hedge", "flowers", "flower", "grass", "vines",
    "plant", "plants", "fern", "palm", "cornfield", "forest", "garden",
}

SPECIAL_EQUIPMENT_NOUNS = {
    "crane", "scaffold", "ladder", "generator", "dolly", "wheelchair", "gurney",
    "stretcher", "winch", "harness", "zipline", "trampoline",
}

# Event-level triggers. These are scene flags, not nouns, so they are matched as phrases
# and reported with the phrase itself as the evidence span.
STUNT_TRIGGERS = [
    "fight", "fights", "punches", "punch", "kicks", "tackles", "wrestles", "brawl",
    "falls from", "leaps", "jumps from", "car chase", "chase", "crashes", "crash",
    "tumbles", "throws himself", "throws herself", "dives", "slams into", "collides",
    "shoves him", "shoves her", "struggle", "struggles", "grapples", "flips over",
]

SFX_TRIGGERS = [
    "explodes", "explosion", "fire", "flames", "smoke", "burns", "burning", "rain",
    "downpour", "snow", "fog", "mist", "sparks", "gunfire", "muzzle flash", "blood",
    "squib", "shatters", "wind machine", "steam",
]

VFX_TRIGGERS = [
    "vfx", "cgi", "hologram", "holographic", "spaceship", "creature", "morphs",
    "dissolves into", "digitally", "green screen", "drone shot", "matte", "de-age",
    "set extension", "muzzle flashes", "wire removal", "composite",
]

SOUND_TRIGGERS = [
    "gunshot", "siren", "thunder", "alarm", "ringtone", "knocking", "crash of",
    "screech", "static", "radio broadcast",
]

MUSIC_TRIGGERS = [
    "jukebox plays", "music plays", "song plays", "band plays", "singing", "sings",
    "hums", "orchestra", "record plays",
]

MAKEUP_TRIGGERS = [
    "bruised", "bruise", "bleeding", "blood on", "scar", "burns on", "black eye",
    "swollen", "stitches", "wound", "makeup", "tattoo", "aged",
]

TIME_OF_DAY = {
    "DAY", "NIGHT", "MORNING", "EVENING", "DAWN", "DUSK", "AFTERNOON", "MIDNIGHT",
    "CONTINUOUS", "LATER", "MOMENTS LATER", "SAME", "SUNSET", "SUNRISE", "NOON",
}

TRANSITIONS = {
    "CUT TO:", "DISSOLVE TO:", "SMASH CUT TO:", "MATCH CUT TO:", "FADE IN:",
    "FADE OUT.", "FADE TO BLACK.", "FADE OUT:", "JUMP CUT TO:", "WIPE TO:",
    "INTERCUT:", "BACK TO:", "TIME CUT:", "THE END",
}

# All-caps tokens that appear in action lines but are camera or format directions rather
# than character introductions. Without this the parser invents characters called "ANGLE".
NON_CHARACTER_CAPS = {
    "INT", "EXT", "CONTINUOUS", "CONT'D", "CONTD", "SUPER", "TITLE", "POV", "ANGLE",
    "ANGLE ON", "CLOSE ON", "CLOSE", "WIDE", "INSERT", "MONTAGE", "SERIES", "CUT",
    "DISSOLVE", "FADE", "SMASH", "MATCH", "BACK", "LATER", "MOMENTS", "SAME", "DAY",
    "NIGHT", "MORNING", "EVENING", "DAWN", "DUSK", "AFTERNOON", "THE END", "OMITTED",
    "V.O", "O.S", "VO", "OS", "BEAT", "PAUSE", "SILENCE", "TIME", "END", "BEGIN",
    "FLASHBACK", "PRESENT", "INTERCUT", "SPLIT SCREEN", "STOCK FOOTAGE", "CHYRON",
    "SUBTITLE", "NOTE", "REVEAL", "PUSH IN", "PULL BACK", "TRACKING", "AERIAL",
    "OPEN", "CLOSED", "STOP", "EXIT", "ENTRANCE", "DANGER", "WARNING", "VACANCY",
    "NO VACANCY", "PRIVATE", "KEEP OUT", "SALE", "OPEN 24 HOURS", "BANG", "BOOM",
}

# Words that can precede a head noun and should be pulled into the surface form so the
# element reads the way a props master would write it ("chipped enamel mug").
STOP_MODIFIERS = {
    "a", "an", "the", "his", "her", "their", "its", "my", "your", "our", "this", "that",
    "these", "those", "some", "another", "one", "two", "three", "several", "of",
}

# Modifier expansion must stop at a preposition or conjunction, otherwise "cornfields" grows
# leftward into "empty road between cornfields".
PHRASE_BOUNDARIES = {
    "of", "between", "across", "under", "over", "with", "from", "into", "onto", "through",
    "behind", "beside", "near", "toward", "towards", "against", "on", "in", "at", "by",
    "for", "to", "and", "or", "but", "as", "than", "off", "up", "down", "out", "around",
}

DETERMINERS = {
    "a", "an", "the", "his", "her", "their", "its", "my", "your", "our", "this", "that",
    "these", "those", "another", "one", "each", "every", "no",
}

# Words that are as often verbs as nouns. "Rain hammers the windows" must not yield a hammer
# and "she checks her watch" must not yield a cheque. These only count as elements when a
# determiner or possessive marks them as a noun phrase.
AMBIGUOUS_NOUN_VERBS = {
    "hammer", "check", "drive", "watch", "light", "fire", "set", "ring", "match", "bat",
    "pocket", "wave", "sign", "tie", "suit", "mask", "chain", "shovel", "radio", "box",
    "map", "file", "note", "key", "train", "plane", "coach", "park", "stick", "screen",
}

CATEGORY_LEXICONS = None  # populated below to keep import order simple


def _build():
    from .model import Category

    return {
        Category.WARDROBE: WARDROBE_NOUNS,
        Category.VEHICLES: VEHICLE_NOUNS,
        Category.ANIMALS: ANIMAL_NOUNS,
        Category.PROPS: PROP_NOUNS,
        Category.SPECIAL_EQUIPMENT: SPECIAL_EQUIPMENT_NOUNS,
        Category.GREENERY: GREENERY_NOUNS,
        Category.BACKGROUND: BACKGROUND_NOUNS,
        Category.SET_DRESSING: SET_DRESSING_NOUNS,
    }


def category_lexicons():
    """Lexicons in precedence order: wardrobe beats props, props beat set dressing."""
    global CATEGORY_LEXICONS
    if CATEGORY_LEXICONS is None:
        CATEGORY_LEXICONS = _build()
    return CATEGORY_LEXICONS


def trigger_sets():
    from .model import Category

    return [
        (Category.STUNTS, STUNT_TRIGGERS, 0.72),
        (Category.VISUAL_EFFECTS, VFX_TRIGGERS, 0.78),
        (Category.SPECIAL_EFFECTS, SFX_TRIGGERS, 0.68),
        (Category.MAKEUP_HAIR, MAKEUP_TRIGGERS, 0.62),
        (Category.MUSIC, MUSIC_TRIGGERS, 0.7),
        (Category.SOUND, SOUND_TRIGGERS, 0.62),
    ]
