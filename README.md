# CafeF Stock Analytics

Dashboard phân tích và sàng lọc cổ phiếu trên HOSE, HNX và UPCOM bằng dữ liệu CafeF.

## Tính năng

- Tải và giải nén dữ liệu CafeF; dùng dữ liệu có sẵn trong `data/` nếu không tải được dữ liệu mới.
- Làm sạch, chuẩn hóa và kiểm tra dữ liệu giá giao dịch.
- Hiển thị biểu đồ nến, khối lượng, SMA20, SMA50, RSI14 và MACD.
- Tạo tín hiệu kỹ thuật BUY, SELL hoặc HOLD và bảng sàng lọc cổ phiếu.

## Yêu cầu

- Python 3.10 trở lên
- Kết nối Internet để tải dữ liệu mới từ CafeF (hoặc tự cung cấp dữ liệu trong `data/`)

## Chạy trên Windows

Mở PowerShell tại thư mục dự án và chạy:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install streamlit pandas numpy requests plotly
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Mở dashboard tại <http://127.0.0.1:8501>.

Nếu máy đã có môi trường `venv`, bỏ qua bước tạo môi trường ảo và kích hoạt môi trường hiện có.

## Dữ liệu

Ứng dụng tạo các thư mục `data/extracted/` và `data/processed/` để lưu dữ liệu giải nén và dữ liệu đã xử lý. Các file này có thể được tạo lại khi ứng dụng chạy. Không cần đưa môi trường ảo `venv/` hoặc dữ liệu CafeF vào GitHub.

Các tín hiệu chỉ mang tính tham khảo, không phải khuyến nghị đầu tư.
