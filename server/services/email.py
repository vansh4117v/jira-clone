import logging
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from config.settings import settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self):
        conf = ConnectionConfig(
            MAIL_USERNAME=settings.smtp_username,
            MAIL_PASSWORD=settings.smtp_password.get_secret_value(),
            MAIL_FROM=settings.smtp_username,
            MAIL_PORT=settings.smtp_port,
            MAIL_SERVER=settings.smtp_server,
            MAIL_STARTTLS=True,
            MAIL_SSL_TLS=False,
            USE_CREDENTIALS=True,
        )
        self.mailer = FastMail(conf)

    async def send_invitation_email(self, email: str, project_name: str, invitation_link: str):
        subject = f"Invitation to join project: {project_name}"
        body = f"You have been invited to join the project '{project_name}'. Click the link below to accept the invitation:\n\n{invitation_link}"

        message = MessageSchema(
            subject=subject,
            recipients=[email],
            body=body,
            subtype=MessageType.plain,
        )

        try:
            await self.mailer.send_message(message)
        except Exception as e:
            logger.error(f"Failed to send email to {email}: {e}")

    async def send_due_task_email(
        self, email: str, user_name: str, task_title: str, due_date: str
    ):
        subject = f"Task Due Reminder: {task_title}"
        body = f"Hello {user_name},\n\nThis is a reminder that your assigned task '{task_title}' is due within 24 hours (due at {due_date}).\n\nPlease make sure to complete it on time!"

        message = MessageSchema(
            subject=subject,
            recipients=[email],
            body=body,
            subtype=MessageType.plain,
        )

        try:
            await self.mailer.send_message(message)
        except Exception as e:
            logger.error(f"Failed to send due task email to {email}: {e}")