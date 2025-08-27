from .constants import CURVE_STYLES, LAYOUTS
from .error_analysis_tools import accumulated_errors
from typing import Any


def initialize_session_variables(session_state: Any) -> None:
    if "token" not in session_state:
        session_state.token = None
    if "instance" not in session_state:
        session_state.instance = None
    if "service" not in session_state:
        session_state.service = None
