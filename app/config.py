from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "FinanList"
APP_AUTHOR = "STASIMAC"
APP_LOGO = "logo.svg"

# Help & contact (shown in the Help & contact dialog)
CONTACT_EMAIL = "dev@stasimac.pl"
GITHUB_URL = "https://github.com/PilgrimMatthias/FinanList"
APP_VERSION = "2.0"

# Window settings
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 650


DATA_DIR = Path(user_data_dir(APP_NAME, APP_AUTHOR))
DB_PATH = DATA_DIR / "finanlist_database.db"

ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"
IMAGES_DIR = Path(__file__).resolve().parent.parent / "assets" / "images"
SVG_DIR = Path(__file__).resolve().parent.parent / "assets" / "svg"
FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
UI_ICONS_DIR = SVG_DIR / "icons"  # {{ICON_COLOR}} templates, recoloured at runtime
WELCOME_IMAGES_DIR = IMAGES_DIR / "welcome"
APP_LOGO_SVG = ICONS_DIR / APP_LOGO
APP_LOGO_BIG = IMAGES_DIR / "app_logo_big.png"  # 1024 px, used for the macOS Dock
APP_ICON_DIR = IMAGES_DIR / "app_icon"  # icon-<size>.png, used for window icons
LOGIN_LOGO_LIGHT = IMAGES_DIR / "login_logo_light.png"
LOGIN_LOGO_DARK = IMAGES_DIR / "login_logo_dark.png"
DOWN_ARROW_ICON = SVG_DIR / "down_arrow.svg"
RIGHT_ARROW_ICON = SVG_DIR / "right_arrow.svg"
SEARCH_ICON = SVG_DIR / "search_icon.svg"
EMPTY_TRANSACTIONS = SVG_DIR / "empty_transactions.svg"
EMPTY_BOX = SVG_DIR / "empty_box.svg"

# New transaction window
TRANSACTION_WINDOW_WIDTH = 500
TRANSACTION_WINDOW_HEIGHT = 715

# Importer window
IMPORTER_WINDOW_WIDTH = 1340
IMPORTER_WINDOW_HEIGHT = 720

# New/Edit category window
CATEGORY_WINDOW_WIDTH = 350
CATEGORY_WINDOW_HEIGHT = 480

# Wallet window
WALLET_WINDOW_WIDTH = 500
WALLET_WINDOW_HEIGHT = 600

# New/Edit wallet form
WALLET_DIALOG_WIDTH = 500
WALLET_DIALOG_HEIGHT = 760

# Due transaction form
DUE_TRANSACTION_DIALOG_WIDTH = 650
DUE_TRANSACTION_DIALOG_HEIGHT = 600

# Due transaction form
WELCOME_DIALOG_WIDTH = 950
WELCOME_DIALOG_HEIGHT = 580

HELP_DIALOG_WIDTH = 450
