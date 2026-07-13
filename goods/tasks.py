#from celery import shared_task
from django.core.mail import EmailMessage
from django.conf import settings
import os


#@shared_task
def send_invalid_excel_email(recipient_email, attachment_path):

    if settings.SERVER_TYPE == settings.PRODUCTION_SERVE:
        # Send email only if the server type is PRODUCTION
        recipient_email = [recipient_email]
    else:
        # In non-production environments, send the email to a default address
        recipient_email = [settings.DEFAULT_FROM_EMAIL]

    email = EmailMessage(
        subject="Product Import Completed",
        body="""
            Hello,

            Your product import has been completed.

            Some rows contained invalid data and could not be imported.

            Please find the attached Excel report for the rejected rows.

            Thank you,
            Product Import Team
            """,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient_email],
    )

    email.attach_file(attachment_path)

    email.send()

    if os.path.exists(attachment_path):
        os.remove(attachment_path)