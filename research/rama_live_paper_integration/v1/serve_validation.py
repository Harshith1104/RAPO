"""Real local app, disabled provider settings, isolated disposable account DBs.

No token read, no network connection, no synthetic provider observations. The
normal live_strategy_api factory uses the existing app's private settings flow.
"""
from paper_trading.live_strategy_api import create_app as integrated_app
from paper_trading.b3_config import Settings
from paper_trading.live_strategies import OUT
def create_app():
    return integrated_app(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
