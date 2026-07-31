from pwdlib import PasswordHash

class HashingService:
    password_hasher = PasswordHash.recommended()

    @staticmethod
    def hash_password(password: str) -> str:
        return HashingService.password_hasher.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return HashingService.password_hasher.verify(plain_password, hashed_password)