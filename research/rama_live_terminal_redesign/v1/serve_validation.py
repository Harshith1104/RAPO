"""Real API/React composition; original authorized account copied to scratch."""
from paper_trading.strategy_terminal_api import create_app as existing
from paper_trading.b3_config import Settings,ROOT
OUT=ROOT/'outputs/rama_live_terminal_redesign/v1'
def create_app():return existing(db_path=OUT/'validation_account/paper.sqlite3',provider_settings=Settings())
