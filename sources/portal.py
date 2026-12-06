"""Student Portal - gui thong diep XML toi Integration Adapter.

SV3 - Application Integration.

Endpoint: POST /api/messages/portal
Content-Type: application/xml

Thong diep mau: samples/input/portal.xml
"""

import sys

import sources.sender_common as sender_common


SOURCE = "portal"

CONTENT_TYPE = "application/xml"

SAMPLE_FILE = "samples/input/portal.xml"


def main() -> int:
    """Diem chay: gui thong diep XML tu Student Portal."""
    result = sender_common.run(
        SOURCE,
        CONTENT_TYPE,
        SAMPLE_FILE
    )

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
