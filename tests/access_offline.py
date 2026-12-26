"""Exercise the access decision only. No Monid SDK, I/O, response or receipt."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'parent-guide-pdf/scripts'))
from access import route
cases = [
    ('mcp',False,'stop_mcp_unverified'),
    ('mcp',True,'stop_mcp_unverified'),
    ('cli',False,'stop_unconfirmed'),
    ('cli','yes','stop_unconfirmed'),
    ('cli',True,'cli_preflight'),
    (None,True,'stop_unconfirmed'),
    ('unknown',True,'stop_unconfirmed'),
    ('both',True,'stop_unconfirmed'),
]
for selected,authorized,expected in cases:
    assert route(selected,cli_authorized=authorized)==expected
print('8 routing decisions OK, no network or receipt')
