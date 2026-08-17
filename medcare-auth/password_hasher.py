"""
Module bcrypt độc lập - chỉ chịu trách nhiệm hash & verify mật khẩu.
Tách riêng khỏi phần JWT (xem jwt_handler.py) để dễ test, dễ tái sử dụng.
"""
import bcrypt


def hash_password(plain_password: str) -> bytes:
    """
    Sinh salt ngẫu nhiên rồi hash mật khẩu.
    bcrypt tự nhúng salt vào trong chuỗi hash trả về, nên không cần lưu
    salt riêng - đây cũng là cơ chế giúp chống Rainbow Table: mỗi nhân
    viên y tế có một salt khác nhau nên bảng tra cứu hash dựng sẵn
    (rainbow table) trở nên vô dụng, khác hẳn với MD5 đơn giản của hệ
    thống cũ.
    """
    salt = bcrypt.gensalt()  # mặc định cost factor = 12
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt)


def verify_password(plain_password: str, hashed_password: bytes) -> bool:
    """So khớp mật khẩu nhập vào với hash đã lưu trong DB."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password)
    except ValueError:
        # hashed_password không đúng định dạng bcrypt hợp lệ
        return False
