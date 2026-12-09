import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


class NotificationService:
    """Envio de e-mails; configuração SMTP injetada. Sem SMTP_HOST, as notificações ficam desabilitadas."""

    def __init__(self, host, port, user, password, sender, smtp_factory=smtplib.SMTP):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.sender = sender or user
        self.smtp_factory = smtp_factory

    @classmethod
    def from_config(cls, config):
        return cls(config['SMTP_HOST'], config['SMTP_PORT'], config['SMTP_USER'],
                   config['SMTP_PASSWORD'], config['SMTP_SENDER'])

    @property
    def enabled(self):
        return bool(self.host)

    def send_email(self, to, subject, body):
        if not self.enabled:
            logger.debug('Notificações desabilitadas; e-mail para %s não enviado', to)
            return False
        message = EmailMessage()
        message['From'], message['To'], message['Subject'] = self.sender, to, subject
        message.set_content(body)
        try:
            with self.smtp_factory(self.host, self.port) as server:
                server.starttls()
                if self.user:
                    server.login(self.user, self.password)
                server.send_message(message)
        except (smtplib.SMTPException, OSError):
            logger.exception('Falha ao enviar e-mail para %s', to)
            return False
        logger.info('E-mail enviado para %s', to)
        return True

    def notify_task_assigned(self, user, task):
        subject = f'Nova task atribuída: {task.title}'
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f'Prioridade: {task.priority}\nStatus: {task.status}')
        return self.send_email(user.email, subject, body)
