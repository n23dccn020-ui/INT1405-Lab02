"""Máy tính từ xa chỉ tiếp nhận XML-RPC trên localhost."""
import socket
from xmlrpc.client import Fault
from xmlrpc.server import SimpleXMLRPCServer

from rpc_common import HOST, PORT, URL, LINE, check_number, configure_console, show_xml


def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def multiply(a, b):
    return a * b


def divide(a, b):
    if b == 0:
        raise Fault(422, "Không thể chia cho 0.")
    return a / b


class CalculatorServer(SimpleXMLRPCServer):
    allow_reuse_address = False

    def server_bind(self):
        # Trên Windows, ngăn tiến trình khác chiếm cùng địa chỉ đang phục vụ.
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def _marshaled_dispatch(self, data, dispatch_method=None, path=None):
        # Chuyển nguyên thân POST cho bộ giải mã và đóng gói của thư viện.
        print(LINE)
        print("[SERVER STUB] Đã nhận XML-RPC Request")
        show_xml("REQUEST", data)
        response = super()._marshaled_dispatch(data, dispatch_method, path)
        print("[SERVER STUB] Đã marshalling phản hồi thành XML")
        show_xml("RESPONSE", response)
        print("[SERVER STUB] Chuyển Response cho HTTP để gửi về Client")
        return response

    def _dispatch(self, method, params):
        print(f"[SERVER STUB] Đã unmarshalling | Phương thức: {method} | Tham số: {params}")
        try:
            if method not in self.funcs:
                raise Fault(404, "Phương thức chưa đăng ký.")
            if len(params) != 2:
                raise Fault(400, "Cần đúng hai tham số.")
            for value in params:
                check_number(value)
            print(f"[SERVER] Thực hiện {method}{params}")
            result = super()._dispatch(method, params)
            check_number(result)
            print(f"[SERVER] Kết quả: {result}")
            return result
        except (TypeError, ValueError, OverflowError) as error:
            print(f"[ERROR] {error}")
            raise Fault(400, str(error)) from error
        except Fault as error:
            print(f"[ERROR] {error.faultString}")
            raise


def create_server(port=PORT):
    server = CalculatorServer((HOST, port), logRequests=False)
    for function in (add, subtract, multiply, divide):
        server.register_function(function)
    return server


def main():
    configure_console()
    try:
        with create_server() as server:
            print(LINE, "REMOTE CALCULATOR   |   XML-RPC SERVER", LINE, sep="\n")
            print(f"[SERVER] Đang lắng nghe tại {URL}")
            print("[SERVER] Phương thức: add, subtract, multiply, divide")
            print("[SERVER] Nhấn Ctrl+C để dừng.")
            server.serve_forever()
    except KeyboardInterrupt:
        print("\n[SERVER] Đã dừng.")
    except OSError as error:
        print(f"[ERROR] Không thể chạy Server tại {URL}: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
