"""Legacy System - gui thong diep CSV toi Integration Adapter.

SV3 - Application Integration.

Endpoint: POST /api/messages/legacy
Content-Type: text/csv

Thong diep mau: samples/input/legacy.csv
"""

import sys

import sources.sender_common as sender_common


SOURCE = "legacy"

CONTENT_TYPE = "text/csv"

SAMPLE_FILE = "samples/input/legacy.csv"


def main() -> int:
    """Diem chay: gui thong diep CSV tu Legacy System."""
    result = sender_common.run(
        SOURCE,
        CONTENT_TYPE,
        SAMPLE_FILE
    )

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
