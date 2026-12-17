# Phân tích lỗi: QuoteCache (Xanh SM)

Mã cũ có ba lỗi: khóa thiếu loại xe và làm tròn sai (`int`), dịch vụ gọi với quãng đường gốc, và `reset` thiếu dấu ngoặc.

## 1. Chạy tay `quote` cũ trên bốn lần hỏi đầu

| Lần hỏi | Khóa `int(d)` | Gọi dịch vụ? | `_cache` sau lần hỏi | Trả về |
|---|---|---|---|---|
| Bike 5,2 | 5 | có (`calls` = 1) | `{5: 35400}` | 35400 |
| Car 5,2 | 5 | không (khóa có rồi) | `{5: 35400}` | 35400 (sai, đúng là 90700) |
| Bike 5,8 | 5 | không | `{5: 35400}` | 35400 (sai, đúng là 37900) |
| Bike 5,24 | 5 | không | `{5: 35400}` | 35400 |

## 2. Vì sao Car trả giá của Bike

Khóa chỉ có `int(distance_km)`, không có loại xe, nên `Car` 5,2 km và `Bike` 5,2 km cùng khóa `5` và dùng chung giá. Khóa phải chứa **mọi** thông tin làm đổi kết quả: quãng đường (đã làm tròn) **và** loại xe, tức tuple `(5.2, "Car")`. Không dùng list `[5.2, "Car"]` làm khóa vì list là kiểu có thể thay đổi nên không hashable: `TypeError: unhashable type: 'list'`. Tuple bất biến nên hashable.

## 3. `int(d)` và `round(d, 1)`

| Quãng đường | `int(d)` | `round(d, 1)` |
|---|---|---|
| 5,2 | 5 | 5.2 |
| 5,24 | 5 | 5.2 |
| 5,8 | 5 | 5.8 |
| 5,25 | 5 | 5.2 |

- `int` bỏ phần thập phân: cả bốn đều thành 5, nên trùng nhau hết (5,2 và 5,8 dùng chung giá, sai đặc tả).
- `round(d, 1)`: 5,2; 5,24 và 5,25 trùng nhau (5.2), còn 5,8 là khóa riêng, đúng đặc tả.
- Lưu ý: `round(5.25, 1)` ra 5.2 chứ không phải 5.3, vì Python làm tròn về số chẵn khi đúng giữa (5.25 biểu diễn chính xác trong nhị phân). Đặc tả chỉ cần "làm tròn tới 0,1 km", mã dùng `round`.

## 4. Gọi dịch vụ với quãng đường gốc thì sao

Giá lưu cho một khóa sẽ phụ thuộc vào **lần hỏi đầu tiên** của khóa đó. Ví dụ với Bike (khóa `(5.2, "Bike")`):
- Hỏi 5,24 trước: dịch vụ tính cho 5,24 km = **35500**, lưu; hỏi 5,2 sau nhận lại 35500.
- Hỏi 5,2 trước: dịch vụ tính cho 5,2 km = **35400**, lưu; hỏi 5,24 sau nhận lại 35400.

Cùng một khóa mà giá khác nhau tùy thứ tự hỏi. Gọi với quãng đường đã làm tròn thì giá chỉ phụ thuộc vào khóa, luôn nhất quán.

## 5. Vì sao `self._cache.clear` không xóa gì

`self._cache.clear` (không ngoặc) chỉ **lấy ra** phương thức như một đối tượng, không gọi nó. Đó là một biểu thức hợp lệ nên Python không báo lỗi, chỉ là không làm gì. Phải viết `self._cache.clear()`. Vì vậy sau `reset()` cũ, giá giờ thường vẫn nằm trong bộ nhớ đệm.

## 6. Sau khi sửa

- Kịch bản gọi dịch vụ **3 lần** trước khi đổi giờ cao điểm (Bike 5.2, Car 5.2, Bike 5.8; Bike 5.24 và 1000 lần Car 5.2 dùng lại), thêm **1 lần** sau `reset()`: tổng **4 lần**.
- Không có bộ nhớ đệm: 4 + 1000 + 1 = **1005 lần** (4 lần hỏi đầu, 1000 lần Car, 1 lần sau giờ cao điểm).
- Mỗi lần 300 ms: tiết kiệm (1005 − 4) × 0,3 s = **300,3 giây** (khoảng 5 phút).

## 7. Năm bộ dữ liệu thử (có trong `test_bao_gia.py`)

| Dữ liệu | Mong đợi |
|---|---|
| Bike 5,2 và Car 5,2 | 35400 và 90700; 2 lần gọi, 2 giá đã lưu |
| Bike 5,24 rồi 5,2 rồi 5,8 | 35400, 35400, 37900; 2 lần gọi, 2 giá đã lưu (5,24 dùng giá của 5,2) |
| Hỏi lại sau `reset()` | `size()` = 0 rồi hỏi lại thì gọi dịch vụ lại, `size()` = 1 |
| Đổi `surge` = 1,5 mà không `reset()` | vẫn giá cũ (90700), vì bộ nhớ đệm chưa bị xóa (đây là lý do phải gọi `reset()`) |
| Hỏi Car 5,2 một nghìn lần | `calls` = 1, `size()` = 1 |

Sau `reset()` ở chế độ giờ cao điểm: Car 5,2 = 136100.

## 8. Bộ nhớ đệm có lớn mãi không

Số khóa tối đa là số quãng đường × số loại xe. Quãng đường từ 0,1 đến 50 km làm tròn 0,1 có 500 giá trị, 2 loại xe: tối đa **1000 khóa**, nên bộ nhớ nhỏ (cỡ vài trăm KB) và không lớn mãi trong phạm vi này. Nếu không giới hạn quãng đường hoặc thêm nhiều loại xe, số khóa tăng theo.

Bộ nhớ đệm không đáng dùng khi: hiếm khi hỏi lại cùng một khóa (tỉ lệ trúng thấp); giá đổi liên tục (phải `reset()` luôn, phí công); hoặc việc tính giá rất rẻ nên tiết kiệm không bù được bộ nhớ và độ phức tạp thêm vào.

## 9. Kiểm tra

`python bao_gia.py` in đúng 4 dòng của đề; `pytest -q`: 4 test xanh.
