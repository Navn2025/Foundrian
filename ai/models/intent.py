from enum import Enum


class Intent(str, Enum):
    BUILD_STARTUP = "build_startup"
    IMPROVE_STARTUP = "improve_startup"
    MARKET_RESEARCH = "market_research"
    COMPETITOR_ANALYSIS = "competitor_analysis"
    MVP_PLANNING = "mvp_planning"
    SYSTEM_DESIGN = "system_design"
