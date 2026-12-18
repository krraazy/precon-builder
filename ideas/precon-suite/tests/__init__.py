
# The Forge reader's review list (data/user/reader_review.jsonl) is the owner's: tests that compile real cards write
# theirs to a temp file instead.
import atexit as _atexit  # noqa: E402
import os as _os  # noqa: E402
import tempfile as _tempfile  # noqa: E402

from pcb import forgeread as _forgeread  # noqa: E402

_REVIEW_DIR = _tempfile.TemporaryDirectory()
_forgeread.REVIEW_PATH = _os.path.join(_REVIEW_DIR.name, "reader_review.jsonl")
_atexit.register(_REVIEW_DIR.cleanup)

# EDHREC's live pages change every two weeks; the tests read a frozen copy.
from pcb import net as _net  # noqa: E402
from tests import pins as _pins  # noqa: E402

_net.get_json = _pins.get_json

# Live cheat sheets (data/cache/cheatsheets/live) are promoted by the owner: the gate never reads the disk's.
from pcb import cheatsheet as _cheatsheet  # noqa: E402

_LIVE_DIR = _tempfile.TemporaryDirectory()
_cheatsheet.LIVE = _LIVE_DIR.name
_atexit.register(_LIVE_DIR.cleanup)
