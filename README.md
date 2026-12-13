# Helpdesk Agent

Dự án tối thiểu trong mini course **Agentic AI — 2026**.

## Doanh nghiệp hư cấu

**Mây Mộc** là cửa hàng trực tuyến chuyên bán đồ gia dụng thân thiện với môi trường.

## Các nhóm yêu cầu khách hàng thường gửi

| Nhóm yêu cầu | Ví dụ |
|---|---|
| Tra cứu đơn hàng | Hỏi trạng thái đơn hoặc thời gian giao dự kiến. |
| Thay đổi hoặc hủy đơn | Cập nhật thông tin nhận hàng hoặc yêu cầu hủy đơn. |
| Đổi trả và hoàn tiền | Hỏi điều kiện đổi trả hoặc tiến độ hoàn tiền. |
| Sản phẩm và tồn kho | Hỏi thông tin sản phẩm hoặc tình trạng còn hàng. |
| Hỗ trợ giao hàng | Báo giao trễ, giao thiếu hoặc chưa nhận được hàng. |

## Hướng dẫn chạy thử

### Yêu cầu

- Python 3.10 trở lên.

### Cài đặt

Mở terminal tại thư mục gốc của repo, sau đó tạo môi trường ảo và cài thư viện cần thiết.

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Gửi câu hỏi cho agent

Sau khi cài đặt, chạy Python từ thư mục gốc của repo:

```bash
python
```

Trong Python shell, nhập:

```python
from agent import run_agent

questions = [
    "Đơn hàng MM-1001 đang ở đâu?",
    "Bình nước tre 600 ml còn hàng không?",
    "Tôi muốn hoàn tiền cho đơn MM-1002.",
]

for question in questions:
    result = run_agent(question)
    print(f"Khách: {question}")
    print(f"Agent: {result.answer}")
    print(f"Số bước: {result.steps}")
    print()
```

Thoát Python shell bằng `exit()`.

### Dữ liệu và phạm vi demo

Dữ liệu giả nằm trong `data/orders.json` và `data/inventory.json`. Agent có thể tra trạng thái đơn hàng và tồn kho bằng các tool chỉ đọc. Bản demo phân loại câu hỏi bằng quy tắc cục bộ, không gọi mô hình AI; các yêu cầu đổi trả, hoàn tiền hoặc xử lý giao hàng được nhận diện nhưng chưa có tool để thực hiện.

Kết quả của ba câu hỏi mẫu cũng có trong `runs/buoi1.txt`.
