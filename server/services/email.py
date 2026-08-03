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