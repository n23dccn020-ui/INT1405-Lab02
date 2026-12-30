# BÀI TẬP 02 – COMMUNICATION & NAMING LAB (RPC)

## 1. Thông tin chung

| Mục | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông – Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Học phần | INT1405 – Hệ thống Phân tán |
| Họ và tên | Đinh Thiên Hiệu |
| Mã sinh viên | N23DCCN020 |
| Email trường | n23dccn020@student.ptithcm.edu.vn |

## 2. Mô tả bài tập

### Đề bài gốc từ bảng bài tập

> Lecture 02 – Distributed Communication and Naming
>
> Lab Assignment Title: Communication & Naming Lab (RPC / DNS)
>
> Language / Stack: Python / C / Linux CLI (dig, BIND)
>
> Architecture & Core Technical Task:
> Configure a basic RPC client-server stub or test DNS hierarchical zone and record resolution.
>
> Key Deliverables:
> - RPC stub or DNS zone config.
> - Query trace output.
> - Short verification summary.

### Diễn giải và phương án thực hiện

Đề bài yêu cầu cấu hình một trong hai cơ chế giao tiếp hoặc phân giải tên, ghi lại quá trình thực thi và giải thích kết quả. Bài này chọn RPC bằng Python XML-RPC.

Trong chương trình **Remote Calculator – Máy tính từ xa**, người dùng chọn phép tính và nhập hai số ở Terminal Client. Terminal Server hiển thị tên hàm nhận được, tham số và kết quả. Mục tiêu là theo dõi một lời gọi qua hai tiến trình, đối chiếu XML ở hai đầu và xác định lỗi phát sinh trước lúc gửi, trong lúc truyền hay khi xử lý phép tính.

## 3. Cơ sở lý thuyết

| Khái niệm | Vai trò trong bài |
|---|---|
| RPC (Remote Procedure Call) | Tiến trình này yêu cầu tiến trình khác thực thi một thủ tục theo tên rồi chờ kết quả. |
| Client và Server | Client khởi tạo lời gọi. Server công bố bốn hàm và thực hiện phép tính. |
| Client Stub | Đại diện phía gọi, chuyển tên hàm và tham số thành thông điệp, sau đó khôi phục kết quả hoặc báo lỗi. |
| Server Stub | Nhận thông điệp, khôi phục tên hàm và đối số, điều phối đến hàm đã đăng ký và đóng gói phản hồi. |
| Marshalling | Biểu diễn dữ liệu có kiểu của Python dưới dạng XML có thể truyền giữa các tiến trình. |
| Unmarshalling | Đọc XML để khôi phục các giá trị Python theo kiểu được mã hóa. |
| XML-RPC | Quy ước XML cho lời gọi, kết quả và lỗi, sử dụng HTTP để trao đổi thông điệp. |
| HTTP Request và Response | Thân POST chứa lời gọi. Thân phản hồi chứa kết quả hoặc XML-RPC Fault. |
| Location Transparency | Sau khi cấu hình địa chỉ cho proxy, mã gọi hàm chỉ cần biết tên phương thức và đối số. |

Với phép gọi cục bộ, hàm chạy trong tiến trình gọi và nhận trực tiếp các đối tượng Python. Với `proxy.add(10, 5)`, dữ liệu đi qua kết nối TCP trên loopback. Hai tiến trình có bộ nhớ riêng. Client có thể phải chờ, bị từ chối kết nối hoặc hết thời gian chờ dù cú pháp gọi tương tự.

Địa chỉ `127.0.0.1:8000` xác định nơi nhận yêu cầu, còn tên `add` xác định hàm trong bảng đăng ký của Server. Hai phía phải thống nhất tên, số lượng và thứ tự tham số, kiểu dữ liệu và giao thức. Chẳng hạn, đổi chỗ hai đối số của `subtract` sẽ đổi kết quả. Python tạo lời gọi động qua `ServerProxy`, không cần bước biên dịch Stub từ IDL trong bài này.

## 4. Thiết kế kiến trúc hệ thống

### Kiến trúc Client–Server RPC

```mermaid
flowchart LR
    subgraph P1["Tiến trình client.py"]
        C["Client · Menu"] -->|Tên hàm và hai số| CS["Client Stub · ServerProxy"]
        CS -->|Kết quả hoặc lỗi| C
    end
    subgraph P2["Tiến trình server.py"]
        SS["Server Stub · SimpleXMLRPCServer"] -->|Điều phối| S["Server · Bốn hàm tính toán"]
        S -->|Giá trị hoặc Fault| SS
    end
    CS -->|HTTP POST chứa XML| SS
    SS -->|HTTP Response chứa XML| CS
```

### Trình tự gọi add(10, 5)

```mermaid
sequenceDiagram
    participant C as Client
    participant CS as Client Stub
    participant SS as Server Stub
    participant S as Server
    C->>CS: 1. add(10, 5)
    CS->>CS: 2. Marshalling tên hàm và tham số
    CS->>SS: 3. HTTP POST /RPC2 chứa XML Request
    SS->>SS: 4. Unmarshalling và tra tên add
    SS->>S: 5. Thực thi add(10, 5)
    S-->>SS: 15
    SS->>SS: 6. Marshalling kết quả kiểu int
    SS-->>CS: 7. HTTP Response chứa XML
    CS->>CS: 8. Unmarshalling thành số nguyên 15
    CS-->>C: 9. Hiển thị 10 + 5 = 15
```

| Thành phần | Mã nguồn | Trách nhiệm |
|---|---|---|
| Client | `client.py`, `main`, `read_number`, `call` | Đọc lựa chọn, kiểm tra đầu vào, gọi phương thức và in giá trị nhận được. |
| Client Stub | `ServerProxy` và `TraceTransport` | Proxy tạo XML. Transport gửi HTTP, nhận dữ liệu và chuyển cho bộ phân tích của thư viện. |
| Server Stub | `CalculatorServer` kế thừa `SimpleXMLRPCServer` | Bộ xử lý HTTP đọc POST. Dispatcher giải mã XML, tra bảng hàm, gọi hàm và mã hóa phản hồi. |
| Server | `add`, `subtract`, `multiply`, `divide` | Tính kết quả và phát sinh Fault nếu chia cho 0. |
| Dùng chung | `rpc_common.py` | Định nghĩa địa chỉ, kiểm tra miền số và trình bày bản sao XML. |

## 5. Thiết kế giao tiếp RPC

Địa chỉ `http://127.0.0.1:8000/RPC2` chỉ phục vụ trên máy cục bộ. Client gửi HTTP POST với nội dung `text/xml`. Mỗi phương thức nhận đúng hai số theo thứ tự `a`, `b`.

| Phương thức | Kết quả | Ví dụ |
|---|---|---|
| `add(a, b)` | Tổng | `add(10, 5)` → 15 |
| `subtract(a, b)` | Hiệu a trừ b | `subtract(10, 5)` → 5 |
| `multiply(a, b)` | Tích | `multiply(10, 5)` → 50 |
| `divide(a, b)` | Thương kiểu float khi b khác 0 | `divide(10, 5)` → 2.0 |

Ba hàm đầu trả số nguyên khi cả hai đối số là số nguyên, còn khi có số thực thì trả số thực. Số nguyên nằm trong khoảng từ −2147483648 đến 2147483647. Số thực phải hữu hạn. Server kiểm tra cả đầu vào và kết quả, loại Boolean dù `bool` là lớp con của `int` trong Python.

Mã Fault do chương trình quy ước gồm **400** cho sai số lượng, kiểu hoặc miền giá trị, **404** cho tên chưa đăng ký và **422** cho chia cho 0. Đây là trường `faultCode` trong XML, độc lập với mã trạng thái HTTP. Thư viện cũng có thể trả Fault 1 khi gặp lỗi giải mã.

### XML Request thực tế của add(10, 5)

```xml
<?xml version='1.0'?>
<methodCall>
<methodName>add</methodName>
<params>
<param>
<value><int>10</int></value>
</param>
<param>
<value><int>5</int></value>
</param>
</params>
</methodCall>
```

### XML Response thực tế

```xml
<?xml version='1.0'?>
<methodResponse>
<params>
<param>
<value><int>15</int></value>
</param>
</params>
</methodResponse>
```

Hai thân thông điệp trên lấy từ lần chạy TC10. `methodCall` bao quanh lời gọi, `methodName` chỉ tên hàm, `params` chứa các `param` theo thứ tự. Mỗi `value` chứa giá trị có kiểu, chẳng hạn `int` cho số nguyên hoặc `double` cho số thực. Trong `methodResponse`, nhánh `params` mang kết quả thành công, còn nhánh `fault` mang mã và mô tả lỗi.

### Vị trí thu thập XML

1. `getattr(proxy, method)(a, b)` gọi phương thức do người dùng chọn từ menu. `ServerProxy` thực hiện marshalling. `TraceTransport.send_content` nhận chính `request_body` sắp gửi và chuyển nguyên dữ liệu cho lớp cha.
2. `CalculatorServer._marshaled_dispatch` ghi nhận thân POST. Lớp cha giải mã thành `method` và `params` rồi gọi `_dispatch`. Server kiểm tra và chuyển lời gọi đến hàm đã đăng ký bằng `register_function`.
3. Bộ điều phối chuẩn đóng gói giá trị hoặc Fault. Server in chính dãy byte trả về cho lớp HTTP. Client đọc thân phản hồi một lần, in XML rồi dùng `io.BytesIO` để bộ phân tích chuẩn đọc lại cùng dãy byte.
4. `show_xml` chỉ điều chỉnh khoảng trắng giữa các thẻ trên bản hiển thị. Việc ghi trace không tạo thêm request hay tự tính lại kết quả.

## 6. Công nghệ sử dụng

| Thành phần | Mục đích |
|---|---|
| Python 3.10 trở lên, Windows Terminal hoặc console Windows | Chạy hai chương trình dòng lệnh với tiếng Việt UTF-8. |
| `xmlrpc.client`, `xmlrpc.server` | Proxy, transport, dispatcher, mã hóa và giải mã XML-RPC. |
| `socket`, `http.client`, `xml.parsers.expat` | Quản lý cổng và xử lý lỗi kết nối, HTTP, XML. |
| `math`, `sys`, `io`, `re` | Kiểm tra số hữu hạn, cấu hình đầu ra, đọc byte và định dạng log. |
| `unittest`, `threading`, `contextlib` | Chạy kiểm thử, phục vụ HTTP trên luồng riêng và thu trace để đối chiếu. |

Thư viện chuẩn đã có cả Client Stub lẫn Server Stub nên hai chương trình chạy ngoại tuyến mà không cần cài gói bên ngoài.

## 7. Cấu trúc thư mục

```text
INT1405-Lab02/
├── server.py             # Đăng ký hàm, điều phối, tính toán và ghi trace Server
├── client.py             # Menu, proxy và trace HTTP phía Client
├── rpc_common.py         # Địa chỉ, kiểm tra số, UTF-8 và hiển thị XML
├── tests/
│   └── test_rpc.py       # 17 kiểm thử hàm, Client và tích hợp qua HTTP
├── screenshots/          # 11 ảnh console Windows ở mục 10
├── start.bat             # Kiểm tra cổng và mở hai cửa sổ
├── README.md             # Báo cáo thực hành
└── .gitignore            # Bỏ qua cache, log và môi trường ảo
```

## 8. Hướng dẫn cài đặt

1. Tải Python 3.10 trở lên tại [Python cho Windows](https://www.python.org/downloads/windows/). Cài trình thông dịch và bật tùy chọn thêm Python vào PATH nếu trình cài đặt cung cấp.
2. Mở Terminal mới. Chạy `python --version` hoặc `py -3 --version` và kiểm tra phiên bản.
3. Mở thư mục `INT1405-Lab02` trong Terminal. Không cần pip, môi trường ảo hay `requirements.txt`.

## 9. Hướng dẫn chạy chương trình

### Cách 1. Chạy start.bat

Nhấp đúp `start.bat`. Tập lệnh kiểm tra Python và khả năng mở cổng 8000, mở Terminal Server rồi chờ kết nối TCP thành công trước khi mở Terminal Client. Nếu cổng đã bị chiếm, tập lệnh báo lỗi và dừng. Không cần chạy thêm Server thủ công.

### Cách 2. Chạy thủ công bằng hai Terminal

Mở cả hai Terminal tại thư mục bài tập. Trong Terminal 1, chạy

```bat
python server.py
```

Sau khi thấy thông báo đang lắng nghe, chạy trong Terminal 2

```bat
python client.py
```

Có thể thay `python` bằng `py -3`. Tại Client, nhập `1` rồi lần lượt nhập `10` và `5`, nhấn Enter sau mỗi giá trị. Đối chiếu các khối [REQUEST] và [RESPONSE] ở hai cửa sổ. Chọn 2, 3 hoặc 4 để thử trừ, nhân hoặc chia. Nhập số thực bằng dấu chấm, ví dụ `2.5`. Nhập `0` ở menu để thoát Client. Nhấn Ctrl+C tại Server để dừng phục vụ.

### Kiểm thử tự động

```bat
python -m unittest discover -s tests -v
```

Bộ kiểm thử mở Server trên cổng loopback trống do hệ điều hành chọn và đóng lại sau khi chạy. Không cần bật trước Server ở cổng 8000.

## 10. Kết quả thực nghiệm

Các ảnh chụp trực tiếp từ console Windows. Khi thu trace, hai chương trình chạy trong hai tiến trình độc lập. Dữ liệu thử được cấp qua đầu vào chuẩn của Client nên các lời nhắc có thể nằm trên cùng một dòng. Dòng [CLIENT] cho biết tên hàm và hai giá trị thực tế đã đọc.

### Hình 1. Server lắng nghe

![Server lắng nghe](screenshots/01-server.png)

Server đã mở cổng 8000 và công bố bốn phương thức.

### Hình 2. Menu Client

![Menu Client](screenshots/02-client.png)

Client hiển thị địa chỉ đích và chờ chọn phép tính. Chưa có lời gọi RPC ở bước này.

### Hình 3. Gọi add từ Client

![Gọi add từ Client](screenshots/03-client-rpc-trace.png)

Client gửi hai số nguyên và nhận lại một giá trị kiểu int bằng 15.

### Hình 4. Đối chiếu cùng lời gọi tại Server

![Đối chiếu cùng lời gọi tại Server](screenshots/04-server-rpc-trace.png)

Server nhận đúng tên add, khôi phục bộ tham số (10, 5) và trả số 15.

### Hình 5a. Phép cộng

![5a. Phép cộng](screenshots/05-rpc-operations.png)

Lần gọi tiếp theo vẫn nhận 15 với cùng đầu vào.

### Hình 5b. Phép trừ

![5b. Phép trừ](screenshots/05b-subtract.png)

Giữ nguyên hai số và đổi tên thành subtract, kết quả là 5.

### Hình 5c. Phép nhân

![5c. Phép nhân](screenshots/05c-multiply.png)

Server thực hiện multiply và trả về số nguyên 50.

### Hình 5d. Phép chia

![5d. Phép chia](screenshots/05d-divide.png)

Phản hồi chứa `<double>2.0</double>` dù cả hai đối số là số nguyên.

### Hình 6. Chia cho 0

![Chia cho 0](screenshots/06-division-by-zero.png)

Client nhận được phản hồi XML có faultCode 422 và thông báo “Không thể chia cho 0.” Sau đó menu tiếp tục nhận lựa chọn.

### Hình 7. Khi Server đã dừng

![Khi Server đã dừng](screenshots/07-connection-error.png)

Client đã mã hóa yêu cầu nhưng không kết nối được. Không có XML Response để giải mã.

### Hình 8. Kết quả unittest

![Kết quả unittest](screenshots/08-test-results.png)

Cả 17 kiểm thử đều đạt. Lần chạy trong ảnh mất 3,125 giây. Đây là thời gian chạy cả 17 kiểm thử.

### Phân tích lời gọi add(10, 5)

| Điểm quan sát | Dữ liệu ghi nhận |
|---|---|
| Client trước khi gửi | Chọn 1, hai số nguyên 10 và 5 |
| XML Request | `methodName` là `add`, hai `param` lần lượt mang số nguyên 10 và 5 |
| Sau khi Server giải mã | Tên `add` và tuple `(10, 5)` |
| Server tính toán | Hàm `add` trả 15 |
| XML Response | Một `param` chứa `<int>15</int>` |
| Sau khi Client giải mã | Nhận số nguyên 15 và hiển thị `10 + 5 = 15` |

Hai Terminal cho thấy cùng dữ liệu trước và sau mỗi lần chuyển đổi. Client chỉ biết tên phương thức và địa chỉ proxy. Khi tắt Server rồi thử lại ở hình 7, Client vẫn tạo được XML của phép cộng nhưng không cho ra kết quả 15. Điều đó cho thấy phép tính phụ thuộc vào tiến trình phục vụ.

## 11. Kiểm thử và xử lý ngoại lệ

Các kiểm thử tích hợp sử dụng TCP và HTTP thật giữa proxy và Server trên một luồng phục vụ riêng. TC10 đọc các byte của Transport, giải mã độc lập và kiểm tra các thẻ tương ứng xuất hiện ở cả hai đầu. TC16 kiểm tra trực tiếp các hàm xử lý. Ngoài bộ kiểm thử, đã chạy hai tiến trình riêng bằng `start.bat` trên cổng 8000.

| Mã | Nội dung | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| TC01 | add(10, 5) | 15 | 15 | Đạt |
| TC02 | subtract(10, 5) | 5 | 5 | Đạt |
| TC03 | multiply(10, 5) | 50 | 50 | Đạt |
| TC04 | divide(10, 5) | 2.0 kiểu float | 2.0 kiểu float | Đạt |
| TC05 | add(-10, 5) | -5 | -5 | Đạt |
| TC06 | multiply(2.5, 4) | 10.0 | XML double 10.0 | Đạt |
| TC07 | divide(10, 0) | XML Fault | Fault 422 trên cả hai trace | Đạt |
| TC08 | Gửi chuỗi, Boolean, danh sách, từ điển | Từ chối từng kiểu | Fault 400 | Đạt |
| TC09 | Không có Server lắng nghe | Báo lỗi, không dừng Client | Lỗi kết nối được xử lý | Đạt |
| TC10 | Đối chiếu XML hai chiều | add, 10, 5 và 15 | Khớp tên, tham số và kết quả | Đạt |
| TC11 | Chia cho 0 rồi cộng | Server tiếp tục xử lý | Fault rồi trả 15 | Đạt |
| TC12 | Biên int32, tràn số, NaN và vô cực | Chấp nhận biên hợp lệ, chặn phần còn lại | Hai biên hợp lệ, marshaller chặn số quá lớn, Server trả Fault khi gửi vượt biên trực tiếp hoặc kết quả tràn | Đạt |
| TC13 | Tên lạ hoặc thiếu đối số | Từ chối | Fault 404 và 400 | Đạt |
| TC14 | Menu sai, đầu vào trống, chữ, số quá lớn, NaN | Nhắc nhập lại | Báo lỗi và đọc được -2.5 sau khi sửa | Đạt |
| TC15 | Socket lắng nghe nhưng không trả lời | Hết thời gian chờ | Client báo timeout | Đạt |
| TC16 | Gọi trực tiếp bốn hàm | Đúng kết quả và lỗi chia cho 0 | 15, 5, 50, 2.0 và Fault | Đạt |
| TC17 | Mở thêm Server cùng cổng | Chặn Server thứ hai | Lỗi bind, Server đầu vẫn trả 15 | Đạt |

- **Lỗi đầu vào** được phát hiện tại Client trước khi gửi, ví dụ bỏ trống hoặc nhập chữ.
- **Lỗi nghiệp vụ** phát sinh khi Server xử lý một yêu cầu có cấu trúc hợp lệ, ví dụ mẫu số bằng 0.
- **XML-RPC Fault** là cách Server truyền thông tin lỗi về Client. Bộ giải mã chuyển nhánh `fault` thành ngoại lệ `Fault` để Client in mã và lý do.
- **Lỗi kết nối** có thể xảy ra trước khi nhận được XML. Client báo mất kết nối hoặc hết thời gian chờ rồi quay lại menu. Timeout socket mặc định là 5 giây, TC15 đặt 0,3 giây để kiểm tra nhanh.

## 12. Kết luận – Short Lab Summary

Khi gọi `add(10, 5)`, Client Stub chuyển tên hàm và hai số nguyên thành XML. Server Stub khôi phục `(10, 5)`, tra tên `add` và chuyển tham số cho hàm xử lý. Kết quả 15 đi theo chiều ngược lại dưới dạng `int` trong XML trước khi trở thành số nguyên Python tại Client.

Proxy giúp mã gọi hàm không phải tự xây dựng HTTP POST hay phân tích XML. Tuy vậy, hai lỗi quan sát được có ý nghĩa khác nhau. Khi chia cho 0, Client nhận Fault 422 và vẫn gọi tiếp được phép cộng. Khi Server dừng, Client không nhận được phản hồi nào. Cú pháp gọi hàm có thể che giấu chi tiết truyền thông nhưng chương trình vẫn phải xử lý trường hợp dịch vụ không sẵn sàng.
