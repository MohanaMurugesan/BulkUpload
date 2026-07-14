from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model


User = get_user_model()


class ProfileTestCase(TestCase):

    def setUp(self):
        self.client = Client()

        self.user = User.objects.create_user(
            username='testuser',
            email='testuser@gmail.com',
            password='Password123!',
            first_name='Test User'
        )

        self.other_user = User.objects.create_user(
            username='otheruser',
            email='otheruser@gmail.com',
            password='Password123!',
            first_name='Other User'
        )


    # --------------------------------------------------
    # PROFILE PAGE TEST
    # --------------------------------------------------

    def test_profile_page_shows_current_user(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test User')
        self.assertContains(response, 'testuser')
        self.assertContains(response, 'testuser@gmail.com')


    # --------------------------------------------------
    # UPDATE PROFILE TESTS
    # --------------------------------------------------

    def test_user_can_update_name(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(
            reverse('update_profile'),
            {'first_name': 'Updated User'}
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.user.first_name, 'Updated User')


    def test_blank_name_is_rejected(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(
            reverse('update_profile'),
            {'first_name': ''}
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.user.first_name, 'Test User')


    def test_name_with_only_spaces_is_rejected(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(
            reverse('update_profile'),
            {'first_name': '   '}
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.user.first_name, 'Test User')


    # --------------------------------------------------
    # USER OWNERSHIP TEST
    # --------------------------------------------------

    def test_user_cannot_edit_another_users_profile(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(
            reverse('update_profile'),
            {
                'first_name': 'Updated Test User',
                'user_id': self.other_user.id
            }
        )

        self.user.refresh_from_db()
        self.other_user.refresh_from_db()

        self.assertEqual(response.status_code, 302)

        # Logged-in user's name is updated.
        self.assertEqual(self.user.first_name, 'Updated Test User')

        # Another user's name must remain unchanged.
        self.assertEqual(self.other_user.first_name, 'Other User')