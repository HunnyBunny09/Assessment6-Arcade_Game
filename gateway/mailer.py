import smtplib
from email.message import EmailMessage

import config
from arcade import setting

MAIL_HOST = setting("MAIL_HOST", "localhost")
MAIL_PORT = int(setting("MAIL_PORT", "1025"))
MAIL_FROM = setting("MAIL_FROM", "AI Arcade <no-reply@arcade.localhost>")
MAIL_USER = setting("MAIL_USER", "-")  # "-" means no sign-in: the local test mailbox needs none
MAIL_PASSWORD = setting("MAIL_PASSWORD", "-")
RESET_PATH = "/reset-password"


def reset_link(token):
    return f"{config.SITE_URL}{RESET_PATH}#token={token}"


def send_reset(email, token):
    message = EmailMessage()
    message["Subject"] = "Reset your AI Arcade password"
    message["From"] = MAIL_FROM
    message["To"] = email
    message.set_content(
        "Someone asked to reset the password for your AI Arcade account.\n\n"
        f"Open this link within {config.RESET_MINUTES} minutes to choose a new password:\n"
        f"{reset_link(token)}\n\n"
        "The link works once. If you did not ask for this, ignore this email."
    )
    with smtplib.SMTP(MAIL_HOST, MAIL_PORT, timeout=10) as smtp:
        if MAIL_USER != "-" and MAIL_PASSWORD != "-":  # a real mail account (Player build): encrypt, then sign in
            smtp.starttls()
            smtp.login(MAIL_USER, MAIL_PASSWORD)
        smtp.send_message(message)
