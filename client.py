"""Client tương tác, không thực hiện phép tính tại máy khách."""
import http.client
import io
from xml.parsers.expat import ExpatError
from xmlrpc.client import Error, Fault, ServerProxy, Transport

from rpc_common import URL, LINE, check_number, configure_console, show_xml

MENU = {
    "1": ("add", "cộng", "+"),
    "2": ("subtract", "trừ", "-"),
    "3": ("multiply", "nhân", "*"),
    "4": ("divide", "chia", "/"),
}


class TraceTransport(Transport):
    accept_gzip_encoding = False

    def __init__(self, timeout=5):
        super().__init__()
        self.timeout = timeout

    def make_connection(self, host):
        connection = super().make_connection(host)
        connection.timeout = self.timeout
        return connection

    def send_content(self, connection, request_body):
        print("[CLIENT STUB] Đã marshalling tên hàm và tham số thành XML")
        show_xml("REQUEST", request_body)
        print("[CLIENT STUB] Gửi HTTP POST đến Server")
        super().send_content(connection, request_body)

    def parse_response(self, response):
        body = response.read()
        print("[CLIENT STUB] Đã nhận Response từ Server")
        show_xml("RESPONSE", body)
        print("[CLIENT STUB] Unmarshalling phản hồi")
        # Bộ phân tích chuẩn đọc đúng các byte vừa nhận, kể cả XML Fault.
        return super().parse_response(io.BytesIO(body))


def read_number(prompt):
    while True:
        text = input(prompt).strip()
        try:
            if not text:
                raise ValueError("Không được bỏ trống.")
            if text.lstrip("+-").isdecimal():
                value = int(text)
            else:
                value = float(text)
        except ValueError:
            print("[ERROR] Hãy nhập một số, dùng dấu chấm cho phần thập phân.")
            continue
        try:
            check_number(value)
            return value
        except ValueError as error:
            print(f"[ERROR] {error}")


def call(proxy, choice, a, b):
    method, _, symbol = MENU[choice]
    print("\n" + LINE)
    print(f"[CLIENT] Gọi hàm {method}({a}, {b})")
    try:
        result = getattr(proxy, method)(a, b)
        print(f"[CLIENT] Kết quả: {a} {symbol} {b} = {result}")
        return result
    except Fault as error:
        print(f"[ERROR] XML-RPC Fault {error.faultCode}: {error.faultString}")
    except TimeoutError:
        print("[ERROR] Hết thời gian chờ Server.")
    except (OSError, http.client.HTTPException):
        print("[ERROR] Không thể kết nối hoặc mất kết nối với Server. Kiểm tra server.py.")
    except (Error, ExpatError, ValueError, OverflowError) as error:
        print(f"[ERROR] Lỗi giao tiếp XML-RPC: {error}")


def main():
    configure_console()
    print(LINE, "REMOTE CALCULATOR   |   XML-RPC CLIENT", LINE, sep="\n")
    print(f"[CLIENT] Server: {URL}")
    for key, (method, name, _) in MENU.items():
        print(f"{key}. Phép {name} ({method})")
    print("0. Thoát")
    with ServerProxy(URL, transport=TraceTransport()) as proxy:
        while True:
            choice = input("\nChọn chức năng (1-4, 0 để thoát): ").strip()
            if choice == "0":
                return
            if choice not in MENU:
                print("[ERROR] Lựa chọn không hợp lệ.")
                continue
            a = read_number("Nhập số thứ nhất: ")
            b = read_number("Nhập số thứ hai: ")
            call(proxy, choice, a, b)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n[CLIENT] Đã thoát.")
