from paper_trading.paper_strategy_bridge_api import create_app as integrated
from paper_trading.b3_config import Settings
from .preserve import OUT
def create_app():return integrated(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
