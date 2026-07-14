from unittest.mock import patch

from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model

from goods.models import Product
from goods.views import import_valid_rows


User = get_user_model()


class TransactionTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.user = User.objects.create_user(
            username='testuser',
            email='testuser@gmail.com',
            password='Password123!'
        )


    # --------------------------------------------------
    # TRANSACTION ROLLBACK TEST
    # --------------------------------------------------

    def test_import_rolls_back_when_unexpected_error_occurs(self):
        request = self.factory.post('/upload/')
        request.user = self.user

        valid_rows = [
            {
                'name': 'Samsung Mobile',
                'category': 'Electronics',
                'shop_name': 'Mobile Store',
                'description': 'Samsung Android mobile',
                'price': 25000
            },
            {
                'name': 'Dell Laptop',
                'category': 'Electronics',
                'shop_name': 'Laptop Store',
                'description': 'Dell laptop',
                'price': 65000
            }
        ]

        original_save = Product.save
        save_count = {'count': 0}

        def save_with_error(product, *args, **kwargs):
            save_count['count'] += 1

            if save_count['count'] == 2:
                raise RuntimeError('Unexpected import error')

            return original_save(product, *args, **kwargs)

        with patch.object(Product, 'save', new=save_with_error):
            with self.assertRaises(RuntimeError):
                import_valid_rows(request, valid_rows)

        products = Product.objects.filter(user_id=self.user)

        self.assertEqual(products.count(), 0)


    # --------------------------------------------------
    # SUCCESSFUL TRANSACTION TEST
    # --------------------------------------------------

    def test_multiple_valid_rows_are_imported_successfully(self):
        request = self.factory.post('/upload/')
        request.user = self.user

        valid_rows = [
            {
                'name': 'Samsung Mobile',
                'category': 'Electronics',
                'shop_name': 'Mobile Store',
                'description': 'Samsung Android mobile',
                'price': 25000
            },
            {
                'name': 'Dell Laptop',
                'category': 'Electronics',
                'shop_name': 'Laptop Store',
                'description': 'Dell laptop with 16GB RAM',
                'price': 65000
            }
        ]

        import_valid_rows(request, valid_rows)

        products = Product.objects.filter(user_id=self.user)

        self.assertEqual(products.count(), 2)

        mobile = products.filter(name='Samsung Mobile').first()
        laptop = products.filter(name='Dell Laptop').first()

        self.assertIsNotNone(mobile)
        self.assertIsNotNone(laptop)

        self.assertEqual(mobile.shop_name, 'Mobile Store')
        self.assertEqual(mobile.price, 25000)

        self.assertEqual(laptop.shop_name, 'Laptop Store')
        self.assertEqual(laptop.price, 65000)