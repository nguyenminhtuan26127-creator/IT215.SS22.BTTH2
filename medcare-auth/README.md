# MedCare – Xác thực Bác sĩ & Cấp quyền Ký Đơn thuốc điện tử (E-Prescription)

Tái cấu trúc phân hệ xác thực của MedCare: thay MD5 + Session-Cookie bằng
**bcrypt** (băm mật khẩu) + **JWT stateless có role-based claims** để phân
biệt Bác sĩ (`doctor`) và Dược sĩ (`pharmacist`).

## Cấu trúc dự án

```
medcare-auth/
├── main.py               # FastAPI app: register, login, prescriptions (RBAC)
├── password_hasher.py    # Module bcrypt ĐỘC LẬP: hash_password / verify_password
├── jwt_handler.py         # Module JWT ĐỘC LẬP: create_access_token / decode_access_token
├── database.py            # "DB" giả lập trong bộ nhớ (user + đơn thuốc)
├── schemas.py             # Pydantic schemas (Role enum, request/response)
├── requirements.txt
├── .env.example            # Mẫu biến môi trường MEDCARE_SECRET_KEY
└── test-evidence/
    └── test-cases-output.txt   # Bằng chứng chạy 3 kịch bản kiểm thử bắt buộc
```

## Cài đặt & chạy

```bash
pip install -r requirements.txt

# Tạo file .env từ mẫu, rồi thay MEDCARE_SECRET_KEY bằng khóa của riêng bạn
cp .env.example .env
# hoặc tự sinh khóa mới:
python3 -c "import secrets; print(secrets.token_hex(32))"

uvicorn main:app --reload
```

Mở http://127.0.0.1:8000/docs để test bằng Swagger UI.

## Các endpoint

| Method | Endpoint | Quyền truy cập | Mô tả |
|---|---|---|---|
| POST | `/api/v1/medical/register` | Public | Đăng ký, nhận `username`, `password`, `role` (`doctor` \| `pharmacist`) |
| POST | `/api/v1/medical/login` | Public | Đăng nhập, trả về JWT (`access_token`) kèm `role` |
| POST | `/api/v1/prescriptions` | Chỉ `doctor` | Tạo đơn thuốc mới |
| GET  | `/api/v1/prescriptions/view` | `doctor` và `pharmacist` | Xem danh sách đơn thuốc |

## Ví dụ curl

```bash
# 1. Đăng ký bác sĩ
curl -X POST http://127.0.0.1:8000/api/v1/medical/register \
  -H "Content-Type: application/json" \
  -d '{"username":"bs_lan","password":"DoctorPass123","role":"doctor"}'

# 2. Đăng nhập -> lấy access_token
curl -X POST http://127.0.0.1:8000/api/v1/medical/login \
  -H "Content-Type: application/json" \
  -d '{"username":"bs_lan","password":"DoctorPass123"}'

# 3. Tạo đơn thuốc (cần role=doctor)
curl -X POST http://127.0.0.1:8000/api/v1/prescriptions \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"patient_name":"Nguyen Van A","medicine":"Paracetamol 500mg","dosage":"1 vien x 3 lan/ngay"}'

# 4. Xem đơn thuốc (doctor hoặc pharmacist đều được)
curl http://127.0.0.1:8000/api/v1/prescriptions/view \
  -H "Authorization: Bearer <access_token>"
```

## Map yêu cầu đề bài -> triển khai

| Yêu cầu | Nơi triển khai | Giải thích |
|---|---|---|
| Xác thực Stateless | Toàn bộ hệ thống dùng JWT, không lưu session server-side | Bác sĩ chuyển từ Wifi bệnh viện sang 4G vẫn giữ nguyên phiên làm việc vì token tự chứa mọi thông tin cần thiết, server không cần tra cứu session lưu sẵn. |
| Thay MD5 bằng bcrypt | `password_hasher.py` | `bcrypt.gensalt()` sinh salt ngẫu nhiên riêng cho từng nhân viên y tế, `bcrypt.hashpw` băm mật khẩu + salt — khác hẳn MD5 không salt của hệ thống cũ, chống được Rainbow Table. |
| Role-based claims trong JWT | `jwt_handler.create_access_token` | Payload có `sub`, `role` (`doctor`/`pharmacist`), `iat`, `exp` (20 phút — `ACCESS_TOKEN_EXPIRE_MINUTES`). |
| Không lộ thông tin khi login sai | `main.login` | Trả cùng một lỗi 401 "Thông tin đăng nhập không chính xác" dù sai username hay sai password. |
| Signature ký bằng `MEDCARE_SECRET_KEY` qua `.env` | `jwt_handler.py` (`load_dotenv()` + `os.getenv("MEDCARE_SECRET_KEY")`) | Không hard-code khóa trong source; app raise lỗi ngay khi khởi động nếu thiếu biến môi trường. |
| RBAC: `doctor` mới được tạo đơn | `main.require_role(Role.DOCTOR)` dùng cho `POST /api/v1/prescriptions` | `pharmacist` gọi vào sẽ nhận 403 Forbidden. |
| Cả 2 role đều xem được đơn | `main.require_role(Role.DOCTOR, Role.PHARMACIST)` dùng cho `GET /api/v1/prescriptions/view` | |
| Token hết hạn/sai chữ ký -> 401 | `main.get_current_user` bắt riêng `jwt.ExpiredSignatureError` và `jwt.InvalidTokenError` | `InvalidTokenError` bao trùm cả trường hợp chữ ký bị giả mạo/sửa đổi (`InvalidSignatureError` là con của nó). |

## Kịch bản kiểm thử (Test Cases)

File `test-evidence/test-cases-output.txt` ghi lại output curl thực tế của
3 kịch bản bắt buộc, tất cả đều PASS:

1. **Bác sĩ đăng nhập -> lấy token -> tạo đơn thuốc thành công** → `201 Created`
2. **Dược sĩ đăng nhập -> tạo đơn thuốc bị từ chối (403)** nhưng **xem đơn thuốc thành công (200)**
3. **Token bị sửa 1 ký tự (giả mạo chữ ký) -> bị chặn (401)**

Kèm thêm 2 test bổ sung: login sai mật khẩu (401) và gọi API không kèm token (401).

Muốn tự chạy lại: xem lệnh curl trong `test-evidence/test-cases-output.txt`
hoặc chạy trực tiếp qua Swagger UI tại `/docs`.

## Lưu ý khi đưa lên production

- Thay `InMemoryUserDB` / `InMemoryPrescriptionDB` bằng DB thật (PostgreSQL + SQLAlchemy), có mã hóa dữ liệu bệnh án theo chuẩn HIPAA khi lưu trữ.
- Bật HTTPS bắt buộc để token không bị đánh cắp khi truyền qua mạng di động.
- Cân nhắc thêm **refresh token** để bác sĩ không phải đăng nhập lại mỗi 20 phút khi đang trong ca trực dài.
- Ghi log truy cập (audit trail) cho mọi thao tác trên đơn thuốc để phục vụ thanh tra y tế.
- Giới hạn tốc độ (rate limiting) cho `/api/v1/medical/login` để chống brute-force.
