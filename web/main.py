"""Plant Monitor web app with a 3D room view (NiceGUI + Three.js/WebGL).

Run from the repository root:
    python -m web.main
"""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from nicegui import app, ui  # noqa: E402

from web import config, services  # noqa: E402
from web.ui.dashboard import Dashboard  # noqa: E402


@ui.page("/")
def index() -> None:
    Dashboard()


app.on_startup(services.startup)
app.on_shutdown(services.shutdown)

if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="Plant Monitor 3D",
        host=config.HOST,
        port=config.PORT,
        favicon="🌿",
        dark=True,
        reload=False,
        show=False,
        storage_secret=config.STORAGE_SECRET,
    )
