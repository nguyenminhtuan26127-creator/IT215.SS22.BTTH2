"""
Module xử lý logic mã hóa / giải mã JWT - tách riêng khỏi phần bcrypt
(xem password_hasher.py).

Khóa bí mật MEDCARE_SECRET_KEY được đọc từ biến môi trường (.env) -
KHÔNG hard-code trong code.
"""
import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv

load_dotenv()  # đọc file .env nếu có

SECRET_KEY = os.getenv("MEDCARE_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "MEDCARE_SECRET_KEY chưa được cấu hình. Hãy tạo file .env với biến "
        "MEDCARE_SECRET_KEY=<chuỗi bí mật ngẫu nhiên đủ dài> "
        "(xem .env.example)."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 20  # môi trường y tế -> token hết hạn nhanh


def create_access_token(subject: str, role: str) -> tuple[str, int]:
    """
    Tạo JWT với các claim bắt buộc:
      - sub: username của nhân viên y tế
      - role: "doctor" hoặc "pharmacist" (dùng để phân quyền RBAC)
      - iat: thời điểm phát hành (Unix timestamp)
      - exp: thời điểm hết hạn (iat + 20 phút)

    Trả về (token, số_giây_còn_hạn) để tiện trả cho client.
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": expire,
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    expires_in = int((expire - now).total_seconds())
    return token, expires_in


def decode_access_token(token: str) -> dict:
    """
    Giải mã + xác thực chữ ký JWT.
    PyJWT tự động kiểm tra `exp` và ném ExpiredSignatureError nếu hết hạn,
    hoặc InvalidTokenError (bao gồm InvalidSignatureError khi token bị sửa
    đổi/giả mạo chữ ký) nếu không hợp lệ.
    """
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
