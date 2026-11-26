"""Real application over copied account; no credentials or external connections."""
from paper_trading.strategy_terminal_api import create_app as native
from paper_trading.b3_config import Settings
from .evidence import OUT
def create_app():
    import paper_trading.strategy_completion_api as api
    api.load_settings=lambda:Settings()
    return native(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
