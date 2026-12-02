"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    clean_code = code_text.strip().upper() if isinstance(code_text, str) else ""
    if len(clean_code) < 6 or not clean_code.startswith("VP") or not clean_code[2:].isdigit():
        raise ValueError("Mã giao dịch phải gồm VP và 4 chữ số trở lên")

    for existing_code, _ in book:
        if existing_code.upper() == clean_code:
            raise ValueError(f"Mã {clean_code} đã có trong sổ")

    if isinstance(amount_text, int) and not isinstance(amount_text, bool):
        amount = amount_text
    elif isinstance(amount_text, str):
        raw_amt = amount_text.strip()
        if not raw_amt.isdigit():
            raise ValueError("Số tiền phải là số nguyên dương")
        amount = int(raw_amt)
    else:
        raise ValueError("Số tiền phải là số nguyên dương")

    if amount <= 0:
        raise ValueError("Số tiền phải là số nguyên dương")

    new_tx = [clean_code, amount]
    book.append(new_tx)
    return new_tx


def summary(book):
    """(số giao dịch, tổng tiền)."""
    total_amount = 0
    for _, amount in book:
        total_amount += amount
    return (len(book), total_amount)


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank."""
    only_system = []
    only_bank = []
    mismatched = []

    # Tìm giao dịch có ở system nhưng thiếu ở bank, hoặc có ở cả hai nhưng lệch số tiền
    for sys_code, sys_amt in system:
        found = False
        for bank_code, bank_amt in bank:
            if sys_code == bank_code:
                found = True
                if sys_amt != bank_amt:
                    mismatched.append((sys_code, sys_amt, bank_amt))
                break
        if not found:
            only_system.append(sys_code)

    # Tìm giao dịch chỉ có ở bank
    for bank_code, _ in bank:
        found = False
        for sys_code, _ in system:
            if bank_code == sys_code:
                found = True
                break
        if not found:
            only_bank.append(bank_code)

    only_system.sort()
    only_bank.sort()
    mismatched.sort(key=lambda item: item[0])
    return (only_system, only_bank, mismatched)


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn."""
    # Tạo bản sao đã sắp xếp tăng dần theo mã giao dịch -> không làm đổi system và bank gốc
    sorted_sys = sorted(system, key=lambda tx: tx[0])
    sorted_bank = sorted(bank, key=lambda tx: tx[0])

    only_system = []
    only_bank = []
    mismatched = []

    i, j = 0, 0
    n_sys, n_bank = len(sorted_sys), len(sorted_bank)

    # Duyệt hai con trỏ song song trên hai danh sách đã sắp xếp -> O(n + m)
    while i < n_sys and j < n_bank:
        sys_code, sys_amt = sorted_sys[i]
        bank_code, bank_amt = sorted_bank[j]

        if sys_code == bank_code:
            if sys_amt != bank_amt:
                mismatched.append((sys_code, sys_amt, bank_amt))
            i += 1
            j += 1
        elif sys_code < bank_code:
            only_system.append(sys_code)
            i += 1
        else:
            only_bank.append(bank_code)
            j += 1

    # Thu thập phần giao dịch còn dư ở sổ chưa duyệt hết (bao gồm trường hợp sổ kia rỗng)
    while i < n_sys:
        only_system.append(sorted_sys[i][0])
        i += 1

    while j < n_bank:
        only_bank.append(sorted_bank[j][0])
        j += 1

    return (only_system, only_bank, mismatched)


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    results = []
    for n in sizes:
        system, bank = make_big_books(n)
        t_v1 = timeit.timeit(lambda: reconcile_v1(system, bank), number=number)
        t_v2 = timeit.timeit(lambda: reconcile_v2(system, bank), number=number)

        ms_v1 = (t_v1 / number) * 1000
        ms_v2 = (t_v2 / number) * 1000
        results.append((n, ms_v1, ms_v2))
    return results