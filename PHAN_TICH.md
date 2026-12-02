# Phân tích và thiết kế: đối soát VNPAY

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Xem tóm tắt hai sổ | Không nhập tham số (đọc trực tiếp `system` và `bank`). | In 2 dòng thống kê số lượng và tổng tiền định dạng dấu chấm phân cách nghìn:<br>`Hệ thống: <n> giao dịch, tổng <tiền>đ`<br>`Ngân hàng: <m> giao dịch, tổng <tiền>đ` | Nếu sổ rỗng: in `0 giao dịch, tổng 0đ`. |
| 2. Thêm giao dịch | Menu phụ chọn sổ (`"1"` hoặc `"2"`), `code_text` (`str`: `VP` + $\ge 4$ chữ số), `amount_text` (`str` chuyển thành `int > 0`). | Ghi `[MÃ, số_tiền]` vào cuối sổ được chọn và in xác nhận:<br>`Đã thêm vào <tên sổ>: <MÃ> (<tiền>đ).` | - Sai mã: `Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên.`<br>- Trùng mã trong sổ: `Lỗi: Mã <MÃ> đã có trong sổ.`<br>- Sai tiền ($\le 0$ hoặc không phải số nguyên): `Lỗi: Số tiền phải là số nguyên dương.` |
| 3. Đối soát | Menu phụ chọn giải pháp (`"1"` hoặc `"2"`). | In 3 dòng nhóm sai lệch, mã giao dịch xếp tăng dần:<br>`Chỉ có ở hệ thống: ...`<br>`Chỉ có ở ngân hàng: ...`<br>`Lệch số tiền: ...` | - Nhóm không có sai lệch in `(không có)`.<br>- Một hoặc hai sổ rỗng: toàn bộ giao dịch sổ kia liệt kê vào nhóm `Chỉ có ở ...`.<br>- Hai sổ giữ nguyên thứ tự gốc sau khi chạy. |
| 4. Đo so sánh hai giải pháp | Không nhập tham số (chạy trên `SIZES = (1000, 2000, 4000)`). | Bảng thời gian chạy (ms) của `reconcile_v1` và `reconcile_v2` kèm hệ số tăng `x<tỉ_lệ>` so với mốc trước đó. | Xử lý 100.000 giao dịch với Giải pháp 2 hoàn thành dưới 2 giây. |
| Menu chính, menu phụ | Chuỗi lựa chọn từ bàn phím (`str`). | Điều hướng sang chức năng 1–4 hoặc in `Đã lưu biên bản đối soát. Tạm biệt!` và thoát (5). | - Sai menu chính: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.`<br>- Sai menu phụ: `Lựa chọn không hợp lệ.` |

## 2. Luồng chương trình

1. **Khởi tạo:** Gọi `make_books()` lấy bản sao dữ liệu mẫu cho `system` và `bank`.
2. **Vòng lặp điều khiển (`main`):**
   - In menu chính (`show_menu()`).
   - Nhận lựa chọn `choice`:
     - `"1"` $\rightarrow$ Gọi `summary(system)` và `summary(bank)` duyệt 1 vòng tính tổng và in báo cáo tóm tắt.
     - `"2"` $\rightarrow$ Gọi `add_menu(system, bank)`: chọn sổ $\rightarrow$ đọc mã và số tiền $\rightarrow$ gọi `add_tx` bên trong khối `try...except ValueError` để kiểm tra ràng buộc và `append` vào cuối sổ; bắt lỗi và in thông báo mà không làm sập chương trình.
     - `"3"` $\rightarrow$ Gọi `reconcile_menu(system, bank)`: chọn `reconcile_v1` hoặc `reconcile_v2` $\rightarrow$ gọi `print_result` hiển thị 3 nhóm sai lệch.
     - `"4"` $\rightarrow$ Gọi `benchmark_menu()`: chạy `benchmark((1000, 2000, 4000))` và in bảng đối chiếu tốc độ.
     - `"5"` $\rightarrow$ In thông báo lưu biên bản và `break` kết thúc chương trình.
     - Khác $\rightarrow$ In cảnh báo lỗi menu chính và lặp lại.

## 3. Hai giải pháp đối soát

Gọi $n$ là số giao dịch của `system` và $m$ là số giao dịch của `bank`.

### Giải pháp 1: Đối chiếu lồng nhau (Nested Loop — $O(n \cdot m)$)
- **Ý tưởng:** Với mỗi giao dịch trong `system`, quét tuần tự từ đầu đến cuối `bank` để tìm mã trùng khớp. Nếu không thấy thì đưa vào `only_system`; nếu thấy nhưng khác số tiền thì đưa vào `mismatched`. Sau đó làm ngược lại từ `bank` sang `system` để tìm `only_bank`. Cuối cùng sắp xếp 3 danh sách kết quả tăng dần theo mã.
- **Minh họa trên dữ liệu mẫu:**
  - `system`: `[VP1001, VP1002, VP1003(89k), VP1005, VP1006]`
  - `bank`: `[VP1006, VP1001, VP1003(98k), VP1004, VP1002]`
  - Duyệt `VP1001` quét `bank` tới vị trí 2 $\rightarrow$ khớp tiền. Duyệt `VP1003` quét `bank` tới vị trí 3 $\rightarrow$ lệch tiền (`89k != 98k`). Duyệt `VP1005` quét hết 5 phần tử `bank` không thấy $\rightarrow$ `only_system = ['VP1005']`. Tương tự quét ngược từ `bank` tìm được `only_bank = ['VP1004']`.
- **Mã giả:**
  ```text
  HÀM reconcile_v1(system, bank):
      only_sys, only_bank, mismatched ← [], [], []
      VỚI MỖI (sys_code, sys_amt) TRONG system:
          found ← False
          VỚI MỖI (bank_code, bank_amt) TRONG bank:
              NẾU sys_code == bank_code:
                  found ← True
                  NẾU sys_amt != bank_amt: thêm (sys_code, sys_amt, bank_amt) vào mismatched
                  THOÁT vòng trong
          NẾU KHÔNG found: thêm sys_code vào only_sys
      VỚI MỖI (bank_code, _) TRONG bank:
          NẾU bank_code không xuất hiện trong system: thêm bank_code vào only_bank
      SẮP XẾP tăng dần only_sys, only_bank, mismatched theo mã
      TRẢ VỀ (only_sys, only_bank, mismatched)