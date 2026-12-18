
# EDHREC's live pages change every two weeks; the tests read a frozen copy.
from pcb import net as _net  # noqa: E402
from tests import pins as _pins  # noqa: E402

_net.get_json = _pins.get_json
