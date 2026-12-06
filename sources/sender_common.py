"""Chuong trinh gui thong diep tu he thong nguon toi Integration Adapter.

SV3 - Application Integration.

Ba chuong trinh nguon trong goi sources:
- academic.py: gui JSON  toi /api/messages/academic
- portal.py:   gui XML   toi /api/messages/portal
- legacy.py:   gui CSV   toi /api/messages/legacy

Chung nay chi chua logic dung chung: doc file UTF-8, gui HTTP
voi HTTPX, hien thi ket qua va xu ly loi ket noi/timeout.
"""

import sys

from pathlib import Path

import httpx

from shared.config import (
    ADAPTER_BASE_URL,
    HTTP_TIMEOUT
)


BASE_DIR = Path(__file__).resolve().parent.parent


def read_sample_file(
    relative_path: str
) -> str:
    """Doc noi dung tho cua file mau theo duong dan tuong doi.

    File duoc doc voi ma hoa UTF-8. Khong boc JSON trung gian
    va khong chuan hoa du lieu o tang sender.
    """
    file_path = BASE_DIR / relative_path

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Khong tim thay file mau: {file_path}"
        )

    return file_path.read_text(encoding="utf-8")


def send_message(
    source: str,
    content_type: str,
    body: str
) -> dict:
    """Gui thong diep tho toi Adapter va tra ve ket qua.

    Args:
        source: Ten nguon, khop voi ten endpoint cua Adapter.
        content_type: Content-Type cua thong diep.
        body: Noi dung tho cua thong diep.

    Returns:
        Dictionary mo ta ket qua gui (truong hop thanh cong).
    """
    url = f"{ADAPTER_BASE_URL}/api/messages/{source}"

    try:
        with httpx.Client(
            timeout=HTTP_TIMEOUT
        ) as client:
            response = client.post(
                url,
                content=body.encode("utf-8"),
                headers={
                    "Content-Type": content_type
                }
            )

    except httpx.TimeoutException as e:
        return {
            "ok": False,
            "source": source,
            "error": "TIMEOUT",
            "message": (
                f"Adapter khong phan hoi trong {HTTP_TIMEOUT} giay. "
                f"Chi tiet: {e}"
            ),
            "http_status": None,
            "response": None
        }

    except httpx.ConnectError as e:
        return {
            "ok": False,
            "source": source,
            "error": "CONNECTION_ERROR",
            "message": (
                f"Khong ket noi duoc Adapter tai {url}. "
                f"Hay kiem tra Adapter da chay chua. Chi tiet: {e}"
            ),
            "http_status": None,
            "response": None
        }

    except httpx.HTTPError as e:
        return {
            "ok": False,
            "source": source,
            "error": "HTTP_ERROR",
            "message": f"Loi HTTP khi gui toi Adapter: {e}",
            "http_status": None,
            "response": None
        }

    response_text = response.text

    try:
        response_json = response.json()
    except ValueError:
        response_json = None

    return {
        "ok": response.is_success,
        "source": source,
        "error": None,
        "message": None,
        "http_status": response.status_code,
        "response": (
            response_json
            if response_json is not None
            else response_text
        )
    }


def print_result(result: dict) -> None:
    """In ket qua gui thong diep ra man hinh."""
    print("=" * 60)
    print(f"NGUON: {result['source']}")
    print("=" * 60)

    if not result["ok"] and result["http_status"] is None:
        print(f"[LOI] {result['error']}")
        print(f"Chi tiet: {result['message']}")
        print()
        return

    print(f"HTTP Status: {result['http_status']}")

    if result["ok"]:
        print("Ket qua: THANH CONG")
    else:
        print("Ket qua: THAT BAI")

    response = result["response"]

    if isinstance(response, dict):
        for key, value in response.items():
            print(f"  {key}: {value}")
    else:
        print(f"  {response}")

    print()


def run(
    source: str,
    content_type: str,
    relative_path: str
) -> dict:
    """Quy trinh gui thong diep tu file mau va in ket qua."""
    print(f"Doc file mau: {relative_path}")
    print(f"Gui toi: {ADAPTER_BASE_URL}/api/messages/{source}")
    print(f"Content-Type: {content_type}")
    print()

    try:
        body = read_sample_file(relative_path)
    except OSError as e:
        result = {
            "ok": False,
            "source": source,
            "error": "FILE_ERROR",
            "message": f"Khong doc duoc file mau: {e}",
            "http_status": None,
            "response": None
        }
        print_result(result)
        return result

    result = send_message(source, content_type, body)

    print_result(result)

    return result


def main() -> int:
    """Diem chay cua chuong trinh gui thong diep."""
    raise SystemExit(0)


if __name__ == "__main__":
    sys.exit(main())
