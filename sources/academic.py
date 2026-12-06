"""Academic System - gui thong diep JSON toi Integration Adapter.

SV3 - Application Integration.

Endpoint: POST /api/messages/academic
Content-Type: application/json

Thong diep mau: samples/input/academic.json
"""

import sys

import sources.sender_common as sender_common


SOURCE = "academic"

CONTENT_TYPE = "application/json"

SAMPLE_FILE = "samples/input/academic.json"


def main() -> int:
    """Diem chay: gui thong diep JSON tu Academic System."""
    result = sender_common.run(
        SOURCE,
        CONTENT_TYPE,
        SAMPLE_FILE
    )

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
