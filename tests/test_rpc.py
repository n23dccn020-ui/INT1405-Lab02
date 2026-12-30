import contextlib
import io
import socket
import threading
import unittest
from unittest.mock import patch
from xmlrpc.client import Fault, ServerProxy, dumps, loads

from client import TraceTransport, call, main, read_number
from server import add, subtract, multiply, divide, create_server


class RecordingTransport(TraceTransport):
    """Ghi lại byte đi qua Transport để kiểm tra trước và sau giải mã."""

    def send_content(self, connection, request_body):
        self.request_body = request_body
        super().send_content(connection, request_body)

    def parse_response(self, response):
        self.response_body = response.read()
        return super().parse_response(io.BytesIO(self.response_body))


class TestCalculator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Hệ điều hành chọn cổng riêng cho kiểm thử để không chạm Server đang chạy.
        cls.server = create_server(0)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/RPC2"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.worker.join()
        cls.server.server_close()

    def setUp(self):
        self.trace = io.StringIO()
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(self.trace))
        self.transport = RecordingTransport()
        self.proxy = stack.enter_context(ServerProxy(self.url, transport=self.transport))

    def test_01_add(self):
        self.assertEqual(self.proxy.add(10, 5), 15)

    def test_02_subtract(self):
        self.assertEqual(self.proxy.subtract(10, 5), 5)

    def test_03_multiply(self):
        self.assertEqual(self.proxy.multiply(10, 5), 50)

    def test_04_divide(self):
        result = self.proxy.divide(10, 5)
        self.assertIs(type(result), float)
        self.assertEqual(result, 2.0)

    def test_05_negative(self):
        self.assertEqual(self.proxy.add(-10, 5), -5)

    def test_06_double(self):
        self.assertEqual(self.proxy.multiply(2.5, 4), 10.0)
        self.assertIn(b"<double>10.0</double>", self.transport.response_body)

    def test_07_divide_zero(self):
        with self.assertRaises(Fault) as caught:
            self.proxy.divide(10, 0)
        self.assertEqual(caught.exception.faultCode, 422)
        self.assertIn(b"<fault>", self.transport.response_body)
        self.assertEqual(self.trace.getvalue().count("<fault>"), 2)

    def test_08_invalid_types(self):
        for value in ("10", True, False, [1], {}):
            with self.assertRaises(Fault) as caught:
                self.proxy.add(value, 5)
            self.assertEqual(caught.exception.faultCode, 400)

    def test_09_offline(self):
        self.check_connection(False, "Không thể kết nối")

    def check_connection(self, listening, message):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            if listening:
                sock.listen()
            url = f"http://127.0.0.1:{sock.getsockname()[1]}/RPC2"
            with ServerProxy(url, transport=TraceTransport(0.3 if listening else 4)) as proxy:
                self.assertIsNone(call(proxy, "1", 10, 5))
            self.assertIn(message, self.trace.getvalue())

    def test_10_xml(self):
        self.assertEqual(call(self.proxy, "1", 10, 5), 15)
        self.assertEqual(loads(self.transport.request_body), ((10, 5), "add"))
        self.assertEqual(loads(self.transport.response_body), ((15,), None))
        for tag in ("<methodName>add</methodName>", "<int>10</int>", "<int>5</int>", "<int>15</int>"):
            self.assertEqual(self.trace.getvalue().count(tag), 2)

    def test_11_recovery(self):
        self.assertIsNone(call(self.proxy, "4", 10, 0))
        self.assertEqual(call(self.proxy, "1", 10, 5), 15)

    def test_12_ranges(self):
        for value in (-2147483648, 2147483647):
            self.assertEqual(self.proxy.add(value, 0), value)
        for args in [(2147483647, 1), (float("inf"), 2), (float("nan"), 1)]:
            with self.assertRaises(Fault):
                self.proxy.add(*args)
        with self.assertRaises(Fault):
            self.proxy.multiply(1e308, 2)
        with self.assertRaises(OverflowError):
            self.proxy.add(2147483648, 0)
        # Bỏ qua giới hạn marshaller Client để thử kiểm tra độc lập tại Server.
        body = dumps((2147483647, 0), methodname="add").replace("2147483647", "2147483648")
        with self.assertRaises(Fault):
            self.transport.request(self.url.split("/")[2], "/RPC2", body.encode())

    def test_13_method_and_arity(self):
        for method, args, code in [("unknown", (), 404), ("add", (1,), 400)]:
            with self.assertRaises(Fault) as caught:
                getattr(self.proxy, method)(*args)
            self.assertEqual(caught.exception.faultCode, code)

    def test_14_input(self):
        with patch("builtins.input", side_effect=["", "abc", "2147483648", "nan", "-2.5"]):
            self.assertEqual(read_number(""), -2.5)
        with patch("builtins.input", side_effect=["9", "0"]):
            main()
        self.assertIn("Lựa chọn không hợp lệ", self.trace.getvalue())

    def test_15_timeout(self):
        self.check_connection(True, "Hết thời gian")

    def test_16_functions(self):
        self.assertEqual([fn(10, 5) for fn in (add, subtract, multiply, divide)], [15, 5, 50, 2.0])
        with self.assertRaises(Fault):
            divide(1, 0)

    def test_17_duplicate_port(self):
        with self.assertRaises(OSError):
            with create_server(self.server.server_address[1]):
                self.fail("Server thứ hai đã chiếm cùng cổng.")
        self.assertEqual(self.proxy.add(10, 5), 15)
