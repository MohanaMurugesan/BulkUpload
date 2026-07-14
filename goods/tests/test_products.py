from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from goods.models import Product


User = get_user_model()


class ProductTestCase(TestCase):

    def setUp(self):
        self.client = Client()

        self.user = User.objects.create_user(username='testuser', email='testuser@gmail.com', password='Password123!')

        self.other_user = User.objects.create_user(username='otheruser', email='otheruser@gmail.com', password='Password123!')

        self.product = Product.objects.create(
            user_id=self.user,
            name='Samsung Mobile',
            category='Electronics',
            shop_name='Mobile Store',
            description='Samsung Android mobile',
            price=Decimal('25000.00')
        )


    # --------------------------------------------------
    # PRODUCT CREATION TESTS
    # --------------------------------------------------

    def test_product_created_for_logged_in_user(self):
        product = Product.objects.create(
            user_id=self.user,
            name='Dell Laptop',
            category='Electronics',
            shop_name='Laptop Store',
            description='Dell laptop with 16GB RAM',
            price=Decimal('65000.00')
        )

        self.assertEqual(product.user_id, self.user)
        self.assertEqual(product.name, 'Dell Laptop')
        self.assertEqual(product.shop_name, 'Laptop Store')
        self.assertEqual(product.description, 'Dell laptop with 16GB RAM')
        self.assertEqual(product.price, Decimal('65000.00'))


    def test_same_product_name_allowed_for_different_users(self):
        Product.objects.create(
            user_id=self.other_user,
            name='Samsung Mobile',
            category='Electronics',
            shop_name='Mobile Store',
            description='Product belonging to another user',
            price=Decimal('26000.00')
        )

        product_count = Product.objects.filter(name='Samsung Mobile', shop_name='Mobile Store').count()

        self.assertEqual(product_count, 2)


    # --------------------------------------------------
    # PRODUCT UPDATE TESTS
    # --------------------------------------------------

    def test_owner_can_update_product(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Updated Samsung Mobile', 'category': 'Electronics', 'shop_name': 'Updated Mobile Store', 'description': 'Updated product description', 'price': '27000.00'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.name, 'Updated Samsung Mobile')
        self.assertEqual(self.product.category, 'Electronics')
        self.assertEqual(self.product.shop_name, 'Updated Mobile Store')
        self.assertEqual(self.product.description, 'Updated product description')
        self.assertEqual(self.product.price, Decimal('27000.00'))


    def test_user_cannot_update_another_users_product(self):
        self.client.login(username='otheruser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Hacked Product', 'category': 'Electronics', 'shop_name': 'Hacked Store', 'description': 'Changed by another user', 'price': '100.00'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.name, 'Samsung Mobile')
        self.assertEqual(self.product.shop_name, 'Mobile Store')
        self.assertEqual(self.product.description, 'Samsung Android mobile')
        self.assertEqual(self.product.price, Decimal('25000.00'))


    def test_update_product_with_invalid_price(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Samsung Mobile', 'category': 'Electronics', 'shop_name': 'Mobile Store', 'description': 'Samsung Android mobile', 'price': 'invalid-price'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.price, Decimal('25000.00'))


    def test_update_product_with_zero_price(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Samsung Mobile', 'category': 'Electronics', 'shop_name': 'Mobile Store', 'description': 'Samsung Android mobile', 'price': '0'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.price, Decimal('25000.00'))


    def test_update_product_with_negative_price(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Samsung Mobile', 'category': 'Electronics', 'shop_name': 'Mobile Store', 'description': 'Samsung Android mobile', 'price': '-500'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.price, Decimal('25000.00'))


    def test_update_product_with_blank_name(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': '', 'category': 'Electronics', 'shop_name': 'Mobile Store', 'description': 'Samsung Android mobile', 'price': '25000.00'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.name, 'Samsung Mobile')


    def test_update_product_with_blank_shop_name(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Samsung Mobile', 'category': 'Electronics', 'shop_name': '', 'description': 'Samsung Android mobile', 'price': '25000.00'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.shop_name, 'Mobile Store')


    def test_update_product_with_blank_description(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[self.product.id]), {'name': 'Samsung Mobile', 'category': 'Electronics', 'shop_name': 'Mobile Store', 'description': '', 'price': '25000.00'})

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.product.description, 'Samsung Android mobile')


    def test_update_nonexistent_product_returns_404(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('update_product', args=[99999]), {'name': 'Product', 'category': 'Electronics', 'shop_name': 'Store', 'description': 'Description', 'price': '1000.00'})

        self.assertEqual(response.status_code, 404)


    # --------------------------------------------------
    # PRODUCT DELETE TESTS
    # --------------------------------------------------

    def test_owner_can_delete_product_with_post(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('delete_product', args=[self.product.id]))

        product_exists = Product.objects.filter(id=self.product.id).exists()

        self.assertEqual(response.status_code, 302)
        self.assertFalse(product_exists)


    def test_delete_product_rejects_get_request(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('delete_product', args=[self.product.id]))

        product_exists = Product.objects.filter(id=self.product.id).exists()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(product_exists)


    def test_user_cannot_delete_another_users_product(self):
        self.client.login(username='otheruser', password='Password123!')

        response = self.client.post(reverse('delete_product', args=[self.product.id]))

        product_exists = Product.objects.filter(id=self.product.id).exists()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(product_exists)


    def test_delete_nonexistent_product_returns_404(self):
        self.client.login(username='testuser', password='Password123!')

        response = self.client.post(reverse('delete_product', args=[99999]))

        self.assertEqual(response.status_code, 404)


    # --------------------------------------------------
    # DASHBOARD TESTS
    # --------------------------------------------------

    def test_dashboard_shows_only_current_users_products(self):
        Product.objects.create(
            user_id=self.other_user,
            name='Private Laptop',
            category='Electronics',
            shop_name='Private Store',
            description='Another users product',
            price=Decimal('50000.00')
        )

        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Samsung Mobile')
        self.assertContains(response, 'Mobile Store')
        self.assertNotContains(response, 'Private Laptop')
        self.assertNotContains(response, 'Private Store')


    def test_dashboard_does_not_show_other_users_products(self):
        self.product.delete()

        Product.objects.create(
            user_id=self.other_user,
            name='Other User Product',
            category='Electronics',
            shop_name='Other User Store',
            description='Product belonging to another user',
            price=Decimal('15000.00')
        )

        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Other User Product')
        self.assertNotContains(response, 'Other User Store')


    def test_dashboard_shows_empty_state_when_no_products(self):
        self.product.delete()

        self.client.login(username='testuser', password='Password123!')

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)

        products = response.context['products']

        self.assertEqual(len(products), 0)