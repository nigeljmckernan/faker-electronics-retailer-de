from datetime import date
SNOWFLAKE_CREDS_PATH = '/usr/local/airflow/include/snowflake-creds.yml'


# ===============================================================
# CONFIGURATION
# ===============================================================

N_PRODUCTS = 500
MIN_PRODUCT_VERSIONS = 3
MAX_PRODUCT_VERSIONS = 8

N_ORDERS = 100

START_DATE = date(2022, 1, 1)
END_DATE = date(2025, 12, 31)

LINES_PER_ORDER = [1, 2, 3, 4, 5]
LINE_PROBABILITIES = [0.45, 0.28, 0.15, 0.08, 0.04]




# ===============================================================
# PRODUCT DIMENSION SOURCE
# ===============================================================

DEPARTMENTS = {
    "Computers": [
        "Laptops",
        "Desktops",
        "Monitors",
        "Accessories"
    ],
    "Audio": [
        "Headphones",
        "Speakers",
        "Soundbars"
    ],
    "TV & Home Theatre": [
        "Televisions",
        "Streaming Devices",
        "Projectors"
    ],
    "Mobile": [
        "Smartphones",
        "Tablets",
        "Wearables"
    ],
    "Gaming": [
        "Consoles",
        "Games",
        "Controllers"
    ]
}

BRANDS = [
    "ApexTech",
    "Nova",
    "Vertex",
    "Titan",
    "Quantum",
    "Lumina"
]

COLORS = [
    "Black",
    "White",
    "Silver",
    "Blue",
    "Grey",
    "Red"
]


# ===============================================================
# CONSTANT ATTRIBUTES
# ===============================================================

PROVINCES = [
    "British Columbia",
    "Alberta",
    "Ontario",
    "Quebec",
    "Manitoba",
    "Nova Scotia"
]

CITIES = {
    "British Columbia": [
        "Vancouver",
        "Victoria",
        "Kelowna"
    ],
    "Alberta": [
        "Calgary",
        "Edmonton"
    ],
    "Ontario": [
        "Toronto",
        "Ottawa"
    ],
    "Quebec": [
        "Montreal",
        "Quebec City"
    ],
    "Manitoba": [
        "Winnipeg"
    ],
    "Nova Scotia": [
        "Halifax"
    ]
}

ACQUISITION_CHANNELS = [
    "Organic Search",
    "Paid Search",
    "Social Media",
    "Email",
    "Referral",
    "Store"
]


N_CUSTOMERS = 20_000