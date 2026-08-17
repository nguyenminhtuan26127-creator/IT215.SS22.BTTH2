"""
Lớp "database" đơn giản, lưu trong bộ nhớ (dict/list) để tập trung vào
phần Auth/JWT/RBAC. Trong dự án thật, thay thế bằng ORM (SQLAlchemy,
Tortoise...) và các bảng thật sự trong PostgreSQL/MySQL.

Cấu trúc mỗi user lưu trong DB:
{
    "username": "bs_lan",
    "hashed_password": b"$2b$12$....."   # bytes trả về từ bcrypt.hashpw
    "role": "doctor" | "pharmacist"
}
"""
from typing import Dict, List, Optional


class InMemoryUserDB:
    def __init__(self) -> None:
        self._users: Dict[str, dict] = {}

    def get_user(self, username: str) -> Optional[dict]:
        return self._users.get(username)

    def user_exists(self, username: str) -> bool:
        return username in self._users

    def create_user(self, username: str, hashed_password: bytes, role: str) -> dict:
        user = {
            "username": username,
            "hashed_password": hashed_password,
            "role": role,
        }
        self._users[username] = user
        return user


class InMemoryPrescriptionDB:
    def __init__(self) -> None:
        self._prescriptions: List[dict] = []
        self._next_id = 1

    def create_prescription(
        self, patient_name: str, medicine: str, dosage: str, created_by: str
    ) -> dict:
        prescription = {
            "id": self._next_id,
            "patient_name": patient_name,
            "medicine": medicine,
            "dosage": dosage,
            "created_by": created_by,
        }
        self._prescriptions.append(prescription)
        self._next_id += 1
        return prescription

    def list_prescriptions(self) -> List[dict]:
        return list(self._prescriptions)


# Instance dùng chung cho toàn bộ app (singleton đơn giản)
user_db = InMemoryUserDB()
prescription_db = InMemoryPrescriptionDB()
