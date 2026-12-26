"""Give each transaction one of our categories, and label what kind it is."""

import re

# The bank's category -> ours. Vague ones like Chase's "Personal" are left out
# on purpose, so the words in the description get a chance instead.
BANK_CATEGORIES = {
    "Groceries": "Groceries",
    "Grocery": "Groceries",
    "Supermarkets": "Groceries",
    "Warehouse Clubs": "Groceries",
    "Dining": "Dining",
    "Food & Drink": "Dining",
    "Restaurants": "Dining",
    "Transport": "Transport",
    "Gas": "Transport",
    "Gasoline": "Transport",
    "Gas/Automotive": "Transport",
    "Automotive": "Transport",
    "Fun": "Fun",
    "Entertainment": "Fun",
    "Shopping": "Shopping",
    "Merchandise": "Shopping",
    "Department Stores": "Shopping",
    "Home": "Shopping",
    "Home Improvement": "Shopping",
    "Bills & Utilities": "Bills",
    "Phone/Cable": "Bills",
    "Insurance": "Bills",
    "Fees & Adjustments": "Bills",
    "Fee/Interest Charge": "Bills",
    "Health & Wellness": "Health",
    "Health Care": "Health",
    "Medical Services": "Health",
    "Education": "Education",
    "Travel": "Travel",
    "Airfare": "Travel",
    "Lodging": "Travel",
    "Car Rental": "Travel",
    "Other Travel": "Travel",
}

# Our category -> words to look for in the description.
# - If several match, the longest wins: "uber eats" beats "uber".
# - Words match from the start of a word: "gap" can't match "singapore".
# - A space at the end means the whole word: "shell " can't match "shelly".
# - Leave out apostrophes and dots, as clean_description does.
# This repo is public, so only add general words and big chains.
CATEGORY_WORDS = {
    "Dining": [
        # General words
        "restaurant", "cafe", "coffee", "espresso", "bakery", "bagel", "donut",
        "doughnut", "cookies", "cupcake", "ice cream", "gelato", "frozen yogurt",
        "smoothie", "juice bar", "boba", "bubble tea", "milk tea", "pizza", "pizzeria",
        "burger", "taco", "taqueria", "burrito", "mexican grill", "grill ",
        "bbq", "barbecue", "steakhouse", "seafood", "sushi", "ramen", "noodle",
        "dumpling", "dim sum", "dimsum", "malatang", "hibachi", "teriyaki",
        "pho ", "thai ", "curry",
        "shawarma", "kebab", "falafel", "gyro", "sandwich", "deli ", "wings",
        "fried chicken", "diner ", "bistro", "eatery", "brewery", "brewing",
        "tavern", "catering", "concessions",
        "tst ",  # Toast, a payment system made for restaurants
        # Delivery
        "uber eats", "doordash", "grubhub", "postmates", "seamless",
        # Coffee, bakeries and dessert
        "starbucks", "dunkin", "tim hortons", "dutch bros", "peets",
        "caribou coffee", "krispy kreme", "einstein bros", "paris baguette",
        "tous les jours", "insomnia cookies", "crumbl", "baskin robbins",
        "dairy queen", "cold stone", "red mango", "ben & jerry", "jamba",
        "smoothie king",
        "auntie anne", "cinnabon", "nothing bundt", "kona ice", "mrs fields",
        # Fast food
        "mcdonald", "burger king", "wendys", "chick fil a", "chipotle",
        "taco bell", "subway ", "panera", "panda express", "popeyes", "kfc ",
        "raising cane", "five guys", "shake shack", "in n out", "culvers",
        "sonic drive", "arbys", "jack in the box", "whataburger", "white castle",
        "wingstop", "buffalo wild", "zaxbys", "qdoba", "jimmy john",
        "jersey mike", "firehouse subs", "noodles & co", "sweetgreen", "cava ",
        "dominos", "papa john", "little caesar", "blaze pizza",
        # Sit-down
        "applebee", "chilis", "olive garden", "red lobster", "texas roadhouse",
        "outback", "longhorn steak", "cheesecake factory", "cheesecake",
        "cracker barrel", "ihop", "dennys", "waffle house", "red robin",
        "pf chang", "cheddars", "giordano", "kura revolving", "kpot",
    ],
    "Groceries": [
        "grocery", "grocer", "supermark", "supercenter", "farmers market",
        "food mart", "asian market", "asian mart", "oriental market",
        "kroger", "trader joe", "whole foods", "wholefds", "aldi ", "publix",
        "safeway", "albertsons", "meijer", "wegmans", "h e b ", "hy vee",
        "food lion", "giant eagle", "stop & shop", "shoprite", "sprouts",
        "fresh thyme", "winco", "winn dixie", "ralphs", "jewel osco", "schnucks",
        "harris teeter", "piggly wiggly", "save a lot", "h mart", "99 ranch",
        "weee", "instacart", "amazon fresh", "costco", "sams club", "samsclub",
        "sam s club", "bjs wholesale",
    ],
    "Transport": [
        "gas station", "fuel", "gasoline", "petrol", "parking", "parkmobile",
        "pmusa", "spothero", "toll ", "tolls ", "tollway", "turnpike", "ezpass",
        "e zpass", "e z pass", "car wash", "carwash", "auto repair",
        "auto parts", "auto service", "oil change", "tire ", "tires", "transit", "taxi",
        "metro ", "scooter", "veo ", "travel center", "costco gas",
        "costco fuel", "sams fuel",
        "uber", "lyft", "lime ride", "bird ride", "shell ", "shell oil",
        "exxon", "mobil ", "chevron", "bp ", "marathon", "speedway", "sunoco",
        "citgo", "valero", "conoco", "phillips 66", "sinclair", "texaco",
        "arco ", "circle k", "7 eleven", "wawa", "sheetz", "quiktrip", "qt ",
        "racetrac", "caseys", "maverik", "buc ees", "loves travel", "loves ",
        "pilot ", "flying j", "jiffy lube", "valvoline", "autozone",
        "o reilly auto", "oreilly auto", "advance auto", "discount tire",
        "pep boys", "firestone", "midas",
    ],
    "Fun": [
        "cinema", "movie", "theater", "theatre", "museum", "aquarium",
        "bowling", "arcade", "amusement", "theme park", "mini golf", "concert",
        "tickets", "festival", "video game",
        "netflix", "spotify", "hulu", "disney plus", "disneyplus", "hbo",
        "paramount", "peacock", "crunchyroll", "youtube", "twitch", "audible",
        "amazon prime", "prime video", "amc ", "regal ", "cinemark", "fandango",
        "ticketmaster", "stubhub", "seatgeek", "eventbrite", "six flags",
        "dave & buster", "topgolf", "steam games", "steamgames", "steam purchase",
        "playstation", "xbox", "nintendo", "roblox", "rblx", "epic games",
        "riot games", "blizzard", "xsolla", "pokemon", "discord",
    ],
    "Shopping": [
        "boutique", "clothing", "apparel", "shoes", "jewelry", "gift shop",
        "outlet", "mall ", "hardware", "furniture", "bookstore", "books", "florist",
        "department store", "general store", "thrift", "cosmetics", "beauty",
        "amazon", "amzn", "walmart", "wal mart", "target", "ebay", "etsy",
        "temu", "shein", "aliexpress", "tiktok shop", "best buy", "bestbuy",
        "apple store", "micro center", "gamestop", "home depot", "lowes",
        "menards", "ace hardware", "harbor freight", "ikea", "wayfair",
        "bed bath", "homegoods", "tj maxx", "tjmaxx", "marshalls", "ross store",
        "burlington coat", "burlington store", "macys", "kohls", "nordstrom",
        "jcpenney", "dillards",
        "dollar general", "dollar tree", "family dollar", "five below",
        "big lots", "michaels", "joann", "hobby lobby", "staples",
        "office depot", "officemax", "petsmart", "petco", "chewy", "nike",
        "adidas", "lululemon", "foot locker", "gap ", "old navy", "h&m",
        "zara", "uniqlo", "hollister", "abercrombie", "american eagle",
        "urban outfitters", "forever 21", "victorias secret", "sephora",
        "ulta", "bath & body", "academy sports", "dicks sporting", "rei ",
        "build a bear", "barnes & noble",
    ],
    "Bills": [
        "electric", "utility", "utilities", "water dept", "internet",
        "wireless", "insurance", "rent payment", "apartments", "laundry",
        "membership fee", "annual fee", "late fee", "transaction fee",
        "interest charge", "storage",
        "verizon", "at&t", "t mobile", "tmobile", "mint mobile", "cricket wire",
        "us cellular", "comcast", "xfinity", "spectrum", "cox comm",
        "duke energy", "geico", "progressive", "state farm", "allstate",
        "apple com bill", "icloud", "google one", "google storage", "microsoft",
        "adobe", "dropbox", "openai", "chatgpt", "anthropic", "claude",
        "perplexity", "github", "canva",
    ],
    "Health": [
        "pharmacy", "drugstore", "hospital", "clinic", "medical", "urgent care",
        "doctor", "dental", "dentist", "orthodont", "optical", "vision center",
        "eye care", "dermatology", "therapy", "health plan", "healthplan",
        "gym ", "fitness", "yoga", "barber", "hair", "salon", "nails", "spa ",
        "cvs", "walgreens", "rite aid", "planet fit", "la fitness", "anytime fit",
        "crunch fit", "orangetheory", "ymca", "gnc ", "vitamin", "great clips",
        "supercuts", "sport clips", "warby parker", "lenscrafters",
    ],
    "Education": [
        "tuition", "textbook", "bursar",
        "chegg", "course hero", "coursehero", "coursera", "udemy", "quizlet",
        "duolingo", "pearson", "mcgraw", "cengage", "leetcode",
    ],
    "Travel": [
        "hotel", "motel", "resort", "hostel", "airline", "airways", "airport",
        "car rental", "rent a car", "cruise", "travel",
        "airbnb", "vrbo", "expedia", "booking com", "hotels com", "priceline",
        "kayak", "marriott", "hilton", "hyatt", "holiday inn", "hampton inn",
        "days inn", "best western", "la quinta", "motel 6", "super 8 ",
        "courtyard by", "residence inn", "fairfield inn", "delta air",
        "united air", "american air", "southwes", "jetblue", "spirit air",
        "frontier air", "alaska air", "amtrak", "greyhound", "megabus",
        "flixbus", "hertz", "avis ", "enterprise rent", "budget rent",
    ],
}

# Words banks use when you pay off your card
PAYMENT_WORDS = ["payment", "pymt", "autopay"]


def categorize(transaction):
    """Return a copy of the transaction with our category and its kind."""
    description = clean_description(transaction["description"])
    return {
        **transaction,
        "category": choose_category(transaction["category"], description),
        "kind": choose_kind(transaction["amount"], description),
    }


def clean_description(text):
    """Make descriptions easy to match: "UBER   *EATS" -> " uber eats "."""
    text = text.lower().replace("'", "")
    text = re.sub(r"[^a-z0-9&]+", " ", text)  # other symbols become one space
    return f" {text.strip()} "


def choose_category(bank_category, description):
    """Use the bank's category if we know it, then our words, then "Other"."""
    if bank_category in BANK_CATEGORIES:
        return BANK_CATEGORIES[bank_category]

    best_word = ""
    best_category = "Other"
    for category, words in CATEGORY_WORDS.items():
        for word in words:
            # The space in front means we only match from the start of a word
            if f" {word}" in description and len(word) > len(best_word):
                best_word = word
                best_category = category
    return best_category


def choose_kind(amount, description):
    """Label a credit card row as a purchase, refund or transfer.

    A transfer is you paying your card. It isn't spending, because the
    purchases it pays for were already counted.
    """
    if amount <= 0:
        return "purchase"
    if any(word in description for word in PAYMENT_WORDS):
        return "transfer"
    return "refund"


# Runs only with "python3 backend/categories.py": a few made-up rows to try
if __name__ == "__main__":
    examples = [
        {"description": "CORNER GROCERY", "category": "Groceries", "amount": -42},
        {"description": "STARBUCKS STORE 123", "category": "", "amount": -5},
        {"description": "UBER   *EATS", "category": "", "amount": -20},
        {"description": "UBER *TRIP", "category": "", "amount": -12},
        {"description": "MAIN STREET PARKING", "category": "", "amount": -3},
        {"description": "AMAZON REFUND", "category": "", "amount": 30},
        {"description": "PAYMENT - THANK YOU", "category": "", "amount": 200},
        {"description": "JOE'S SHOP", "category": "", "amount": -8},
    ]
    for example in examples:
        result = categorize(example)
        print(result["description"], "|", result["category"], "|", result["kind"])
