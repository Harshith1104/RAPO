from paper_trading.operational_readiness_api import create_app as existing
from paper_trading.b3_config import Settings
from .probe import OUT
def create_app():return existing(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
