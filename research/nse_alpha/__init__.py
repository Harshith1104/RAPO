"""Phase A3.3 daily NSE alpha and regime research."""

from .config import ResearchConfig
from .data import ResearchPanel, load_research_panel

__all__ = ["ResearchConfig", "ResearchPanel", "load_research_panel"]
