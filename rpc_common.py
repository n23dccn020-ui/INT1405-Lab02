"""Quy ước chung của hai đầu XML-RPC."""
import math
import re
import sys
from xmlrpc.client import MAXINT, MININT

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}/RPC2"
LINE = "=" * 66


def configure_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", line_buffering=True)


def check_number(value):
    # bool là lớp con của int nên phải so sánh kiểu chính xác.
    if type(value) not in (int, float):
        raise TypeError("Chỉ chấp nhận số nguyên hoặc số thực.")
    if type(value) is int and not MININT <= value <= MAXINT:
        raise ValueError("Số nguyên ngoài phạm vi XML-RPC 32 bit.")
    if type(value) is float and not math.isfinite(value):
        raise ValueError("Số thực phải hữu hạn.")


def show_xml(label, body):
    # Chỉ thu gọn xuống dòng giữa các thẻ trên bản hiển thị.
    text = body.decode("utf-8", errors="replace")
    text = re.sub(r">\r?\n<", "><", text)
    text = text.replace("?><", "?>\n<")
    text = re.sub(r"(<methodCall>|<methodResponse>|</methodName>)", r"\1\n  ", text)
    text = re.sub(r"(<param>|<member>)", r"\n    \1", text)
    text = re.sub(r"(</params>|</struct>)", r"\n  \1", text)
    text = re.sub(r"(</methodCall>|</methodResponse>)", r"\n\1", text)
    print(f"[{label}] XML-RPC\n{text.rstrip()}")
