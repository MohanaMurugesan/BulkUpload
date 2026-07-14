from datetime import timedelta

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from goods.models import LoginHistory


User = get_user_model()


class AuthTestCase(TestCase):

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', email='testuser@gmail.com', password='Password123!')


    # --------------------------------------------------
    # EMAIL VALIDATION TESTS
    # --------------------------------------------------

    def test_validate_registration_email_valid(self):
        response = self.client.post(reverse('validate_registration_email'), {'email': 'newuser@gmail.com'})

        self.assertEqual(response.json()['valid'], True)


    def test_validate_registration_email_company_domain_valid(self):
        response = self.client.post(reverse('validate_registration_email'), {'email': 'newuser@inessconsulting.com'})

        self.assertEqual(response.json()['valid'], True)


    def test_validate_registration_email_invalid_domain(self):
        response = self.client.post(reverse('validate_registration_email'), {'email': 'newuser@yahoo.com'})

        self.assertEqual(response.json()['valid'], False)
        self.assertIn('accepted', response.json()['message'])


    def test_validate_registration_email_spaces(self):
        response = self.client.post(reverse('validate_registration_email'), {'email': 'new user@gmail.com'})

        self.assertEqual(response.json()['valid'], False)


    def test_validate_registration_email_exists(self):
        response = self.client.post(reverse('validate_registration_email'), {'email': 'testuser@gmail.com'})

        self.assertEqual(response.json()['valid'], False)
        self.assertIn('already exists', response.json()['message'])


    # --------------------------------------------------
    # REGISTRATION TESTS
    # --------------------------------------------------

    def test_register_valid_user(self):
        response = self.client.post(reverse('register'), {'name': 'New User', 'email': 'newuser@gmail.com', 'password': 'Password123!45', 'confirm_password': 'Password123!45'})

        new_user = User.objects.filter(username='newuser').first()

        self.assertIsNotNone(new_user)
        self.assertEqual(new_user.email, 'newuser@gmail.com')
        self.assertTrue(new_user.check_password('Password123!45'))
        self.assertRedirects(response, reverse('login'))


    def test_register_password_mismatch(self):
        response = self.client.post(reverse('register'), {'name': 'New User', 'email': 'newuser@gmail.com', 'password': 'Password123!45', 'confirm_password': 'DifferentPassword123!'})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='newuser@gmail.com').exists())


    def test_register_duplicate_email(self):
        response = self.client.post(reverse('register'), {'name': 'Another User', 'email': 'testuser@gmail.com', 'password': 'Password123!45', 'confirm_password': 'Password123!45'})

        user_count = User.objects.filter(email='testuser@gmail.com').count()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(user_count, 1)


    def test_register_invalid_email_domain(self):
        response = self.client.post(reverse('register'), {'name': 'New User', 'email': 'newuser@yahoo.com', 'password': 'Password123!45', 'confirm_password': 'Password123!45'})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='newuser@yahoo.com').exists())


    def test_register_email_with_spaces(self):
        response = self.client.post(reverse('register'), {'name': 'New User', 'email': 'new user@gmail.com', 'password': 'Password123!45', 'confirm_password': 'Password123!45'})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='new user@gmail.com').exists())


    def test_register_short_password(self):
        response = self.client.post(reverse('register'), {'name': 'New User', 'email': 'newuser@gmail.com', 'password': 'Short1!', 'confirm_password': 'Short1!'})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='newuser@gmail.com').exists())


    # --------------------------------------------------
    # LOGIN TESTS
    # --------------------------------------------------

    def test_login_with_valid_username(self):
        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'Password123!'})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertIn('_auth_user_id', self.client.session)


    def test_login_with_valid_email(self):
        response = self.client.post(reverse('login'), {'username': 'testuser@gmail.com', 'password': 'Password123!'})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertIn('_auth_user_id', self.client.session)


    def test_login_invalid_password(self):
        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'WrongPassword!'})

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)


    def test_login_nonexistent_user(self):
        response = self.client.post(reverse('login'), {'username': 'notexist', 'password': 'Password123!'})

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)


    def test_authenticated_user_redirected_after_login(self):
        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'Password123!'})

        self.assertRedirects(response, reverse('dashboard'))


    # --------------------------------------------------
    # LOGIN HISTORY TESTS
    # --------------------------------------------------

    def test_successful_login_creates_success_history(self):
        self.client.post(reverse('login'), {'username': 'testuser', 'password': 'Password123!'})

        history = LoginHistory.objects.filter(user=self.user, status='SUCCESS').order_by('-id').first()

        self.assertIsNotNone(history)
        self.assertEqual(history.username, 'testuser')
        self.assertEqual(history.status, 'SUCCESS')


    def test_successful_email_login_creates_success_history(self):
        self.client.post(reverse('login'), {'username': 'testuser@gmail.com', 'password': 'Password123!'})

        history = LoginHistory.objects.filter(user=self.user, status='SUCCESS').order_by('-id').first()

        self.assertIsNotNone(history)
        self.assertEqual(history.status, 'SUCCESS')


    def test_failed_password_creates_failed_history(self):
        self.client.post(reverse('login'), {'username': 'testuser', 'password': 'WrongPassword!'})

        history = LoginHistory.objects.filter(username='testuser', status='FAILED').order_by('-id').first()

        self.assertIsNotNone(history)
        self.assertEqual(history.status, 'FAILED')
        self.assertEqual(history.failure_reason, 'Invalid Password')


    def test_nonexistent_user_creates_failed_history(self):
        self.client.post(reverse('login'), {'username': 'notexist', 'password': 'Password123!'})

        history = LoginHistory.objects.filter(username='notexist', status='FAILED').order_by('-id').first()

        self.assertIsNotNone(history)
        self.assertEqual(history.status, 'FAILED')
        self.assertEqual(history.failure_reason, 'User does not exist')


    # --------------------------------------------------
    # LOGOUT TESTS
    # --------------------------------------------------

    def test_authenticated_user_can_logout(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('logout'))

        self.assertRedirects(response, reverse('login'))


    def test_logout_clears_authenticated_session(self):
        self.client.login(username='testuser', password='Password123!')

        self.assertIn('_auth_user_id', self.client.session)

        self.client.get(reverse('logout'))

        self.assertNotIn('_auth_user_id', self.client.session)


    def test_logout_updates_latest_open_login_history(self):
        active_history = LoginHistory.objects.create(user=self.user, username='testuser', status='SUCCESS')

        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('logout'))

        active_history.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIsNotNone(active_history.logout_time)


    def test_logout_does_not_update_old_closed_history(self):
        old_logout_time = timezone.now() - timedelta(days=1)

        old_history = LoginHistory.objects.create(
            user=self.user,
            username='testuser',
            status='SUCCESS',
            logout_time=old_logout_time
        )

        active_history = LoginHistory.objects.create(
            user=self.user,
            username='testuser',
            status='SUCCESS'
        )

        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('logout'))

        old_history.refresh_from_db()
        active_history.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(old_history.logout_time, old_logout_time)
        self.assertIsNotNone(active_history.logout_time)


    # --------------------------------------------------
    # PASSWORD CHANGE TESTS
    # --------------------------------------------------

    def test_valid_password_change(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('change_password'), {'current_password': 'Password123!', 'new_password': 'NewPassword123!', 'confirm_password': 'NewPassword123!'})

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.user.check_password('NewPassword123!'))


    def test_password_change_with_wrong_current_password(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('change_password'), {'current_password': 'WrongPassword123!', 'new_password': 'NewPassword123!', 'confirm_password': 'NewPassword123!'})

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.user.check_password('Password123!'))
        self.assertFalse(self.user.check_password('NewPassword123!'))


    def test_password_change_mismatch(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('change_password'), {'current_password': 'Password123!', 'new_password': 'NewPassword123!', 'confirm_password': 'DifferentPassword123!'})

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.user.check_password('Password123!'))
        self.assertFalse(self.user.check_password('NewPassword123!'))


    def test_password_change_short_password(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('change_password'), {'current_password': 'Password123!', 'new_password': 'Short1!', 'confirm_password': 'Short1!'})

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.user.check_password('Password123!'))
        self.assertFalse(self.user.check_password('Short1!'))


    def test_user_can_login_with_new_password(self):
        self.client.login(username='testuser', password='Password123!')

        self.client.post(reverse('change_password'), {'current_password': 'Password123!', 'new_password': 'NewPassword123!', 'confirm_password': 'NewPassword123!'})

        self.client.logout()

        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'NewPassword123!'})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertIn('_auth_user_id', self.client.session)


    # --------------------------------------------------
    # PROTECTED PAGE TESTS
    # --------------------------------------------------

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


    def test_upload_requires_login(self):
        response = self.client.get(reverse('upload'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)