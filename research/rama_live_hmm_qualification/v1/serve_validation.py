"""Actual app with credentials disabled and isolated validation account only."""
from paper_trading.live_hmm_api import create_app as integrated
from paper_trading.b3_config import Settings
from .core import OUT
def create_app():return integrated(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
