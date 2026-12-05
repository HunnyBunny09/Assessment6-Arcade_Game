MIN_PASSWORD = 10
MAX_PASSWORD = 256
USERNAME_PATTERN = r"[A-Za-z0-9_]{3,20}"
RESERVED_NAMES = {
    "admin",
    "administrator",
    "root",
    "moderator",
    "system",
    "support",
    "staff",
    "owner",
    "null",
    "undefined",
    "gateway",
    "arcade",
}
COMMON_PASSWORDS = {
    "password123",
    "password1234",
    "passw0rd123",
    "p@ssw0rd123",
    "password!",
    "1234567890",
    "12345678910",
    "0987654321",
    "1111111111",
    "123123123123",
    "qwertyuiop",
    "qwerty12345",
    "1q2w3e4r5t",
    "1qaz2wsx3edc",
    "abcdefghij",
    "abc1234567",
    "iloveyou123",
    "letmein1234",
    "welcome123",
    "changeme123",
    "trustno1234",
    "admin12345",
    "administrator",
    "football123",
    "baseball123",
    "sunshine123",
    "princess123",
    "monkey12345",
    "dragon12345",
    "superman123",
}
RESET_MINUTES = 30
SITE_URL = "http://localhost:3100"
ACCESS_MINUTES = 15
REFRESH_DAYS = 7
JWT_ALGORITHM = "HS256"
LIMITS = {
    "login": (5, 900),
    "register": (5, 3600),
    "forgot": (3, 3600),
    "action": (30, 60),
    "new_game": (10, 3600),
    "leaderboard": (60, 60),
}
DAILY_MODEL_ACTIONS = 300
TRUSTED_PROXIES = {"127.0.0.1", "::1"}
