"""Actual integrated app with disabled provider settings and isolated accounts."""
from paper_trading.live_markowitz_api import create_app as integrated_app,OUT
from paper_trading.b3_config import Settings
def create_app():return integrated_app(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
