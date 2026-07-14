import tempfile
from django.urls import reverse
from goods.models import Product
from django.test import TestCase, override_settings
from django.core import mail
from unittest.mock import  patch
from goods.views import send_invalid_excel_email
import os


class EmailTestCase(TestCase):

    def remove_file_if_exists(self, file_path):
        if os.path.exists(file_path):
            os.remove(file_path)


    def create_temporary_excel_file(self):
        temporary_file = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        temporary_file.write(b'Test Excel content')
        temporary_file.close()

        self.addCleanup(self.remove_file_if_exists, temporary_file.name)

        return temporary_file.name


    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='default@gmail.com',
        SERVER_TYPE='PRODUCTION',
        PRODUCTION_SERVER='PRODUCTION'
    )
    def test_email_contains_invalid_excel_attachment(self):
        file_path = self.create_temporary_excel_file()

        send_invalid_excel_email('testuser@gmail.com', file_path)

        self.assertEqual(len(mail.outbox), 1)

        sent_email = mail.outbox[0]

        self.assertEqual(len(sent_email.attachments), 1)

        attachment = sent_email.attachments[0]

        self.assertTrue(attachment[0].endswith('.xlsx'))


    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='default@gmail.com',
        SERVER_TYPE='PRODUCTION',
        PRODUCTION_SERVER='PRODUCTION'
    )
    def test_email_sent_to_user_in_production(self):
        file_path = self.create_temporary_excel_file()

        send_invalid_excel_email('testuser@gmail.com', file_path)

        self.assertEqual(len(mail.outbox), 1)

        sent_email = mail.outbox[0]

        self.assertEqual(sent_email.to, ['testuser@gmail.com'])


    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='default@gmail.com',
        SERVER_TYPE='DEVELOPMENT',
        PRODUCTION_SERVER='PRODUCTION'
    )
    def test_email_sent_to_default_address_in_non_production(self):
        file_path = self.create_temporary_excel_file()

        send_invalid_excel_email('testuser@gmail.com', file_path)

        self.assertEqual(len(mail.outbox), 1)

        sent_email = mail.outbox[0]

        self.assertEqual(sent_email.to, ['default@gmail.com'])

