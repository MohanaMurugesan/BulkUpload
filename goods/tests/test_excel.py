from io import BytesIO
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pandas as pd

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from goods.models import Product
from goods.views import is_blank, clean_text, clean_category, validate_preview_row


User = get_user_model()


# --------------------------------------------------
# COMMON HELPER FUNCTIONS
# --------------------------------------------------

def get_valid_product_row():
    return {
        'name': 'Samsung Mobile',
        'shop_name': 'Mobile Store',
        'category': 'Electronics',
        'description': 'Samsung Android mobile',
        'price': 25000
    }


def create_excel_file(rows, columns=None, filename='products.xlsx'):
    dataframe = pd.DataFrame(rows, columns=columns)

    excel_content = BytesIO()
    dataframe.to_excel(excel_content, index=False, engine='openpyxl')
    excel_content.seek(0)

    return SimpleUploadedFile(
        filename,
        excel_content.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )


# ==================================================
# EXCEL VALIDATION TESTS
# ==================================================

class ExcelValidationTestCase(TestCase):

    def test_is_blank_with_none(self):
        self.assertEqual(is_blank(None), True)


    def test_is_blank_with_empty_string(self):
        self.assertEqual(is_blank(''), True)


    def test_is_blank_with_whitespace(self):
        self.assertEqual(is_blank('   '), True)


    def test_is_blank_with_nan(self):
        self.assertEqual(is_blank(float('nan')), True)


    def test_is_blank_with_valid_value(self):
        self.assertEqual(is_blank('Mobile'), False)


    def test_clean_text_removes_spaces(self):
        result = clean_text('   Samsung Mobile   ')

        self.assertEqual(result, 'Samsung Mobile')


    def test_clean_text_returns_empty_for_none(self):
        result = clean_text(None)

        self.assertEqual(result, '')


    def test_clean_category_with_none(self):
        result = clean_category(None)

        self.assertEqual(result, 'neutral')


    def test_clean_category_with_empty_string(self):
        result = clean_category('')

        self.assertEqual(result, 'neutral')


    def test_clean_category_with_nan_string(self):
        result = clean_category('nan')

        self.assertEqual(result, 'neutral')


    def test_clean_category_with_valid_value(self):
        result = clean_category('Electronics')

        self.assertEqual(result, 'Electronics')


    def test_valid_positive_price(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', 'Mobile Store', 'Android mobile', 25000)

        self.assertEqual(result['valid'], True)
        self.assertEqual(result['errors'], [])
        self.assertEqual(result['price'], 25000.0)


    def test_zero_price_is_invalid(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', 'Mobile Store', 'Android mobile', 0)

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Price', result['errors'])


    def test_negative_price_is_invalid(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', 'Mobile Store', 'Android mobile', -500)

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Price', result['errors'])


    def test_non_numeric_price_is_invalid(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', 'Mobile Store', 'Android mobile', 'invalid')

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Price', result['errors'])


    def test_blank_price_is_invalid(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', 'Mobile Store', 'Android mobile', '')

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Price', result['errors'])


    def test_blank_name_is_invalid(self):
        result = validate_preview_row(2, '', 'Electronics', 'Mobile Store', 'Android mobile', 25000)

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Name', result['errors'])


    def test_blank_shop_name_is_invalid(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', '', 'Android mobile', 25000)

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Shop Name', result['errors'])


    def test_blank_description_is_invalid(self):
        result = validate_preview_row(2, 'Mobile', 'Electronics', 'Mobile Store', '', 25000)

        self.assertEqual(result['valid'], False)
        self.assertIn('Invalid Description', result['errors'])


    def test_missing_category_uses_neutral(self):
        result = validate_preview_row(2, 'Mobile', None, 'Mobile Store', 'Android mobile', 25000)

        self.assertEqual(result['valid'], True)
        self.assertEqual(result['category'], 'neutral')


    def test_validation_removes_spaces_from_text(self):
        result = validate_preview_row(2, '  Mobile  ', 'Electronics', '  Mobile Store  ', '  Android mobile  ', 25000)

        self.assertEqual(result['name'], 'Mobile')
        self.assertEqual(result['shop_name'], 'Mobile Store')
        self.assertEqual(result['description'], 'Android mobile')


# ==================================================
# EXCEL UPLOAD TESTS
# ==================================================

class ExcelUploadTestCase(TestCase):

    def setUp(self):
        self.client = Client()

        self.user = User.objects.create_user(username='testuser', email='testuser@gmail.com', password='Password123!')

        self.other_user = User.objects.create_user(username='otheruser', email='otheruser@gmail.com', password='Password123!')

        self.client.login(username='testuser', password='Password123!')


    def upload_rows(self, rows, columns=None, filename='products.xlsx'):
        excel_file = create_excel_file(rows, columns, filename)

        return self.client.post(reverse('upload'), {'excel_file': excel_file})


    def test_upload_requires_login(self):
        self.client.logout()

        response = self.client.post(reverse('upload'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


    def test_upload_valid_excel_file(self):
        response = self.upload_rows([get_valid_product_row()])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())


    def test_excel_with_all_required_columns(self):
        response = self.upload_rows([get_valid_product_row()])

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Product.objects.filter(user_id=self.user).count(), 1)


    def test_excel_missing_name_column(self):
        row = get_valid_product_row()
        row.pop('name')

        response = self.upload_rows([row])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_excel_missing_shop_name_column(self):
        row = get_valid_product_row()
        row.pop('shop_name')

        response = self.upload_rows([row])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_excel_missing_description_column(self):
        row = get_valid_product_row()
        row.pop('description')

        response = self.upload_rows([row])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_excel_missing_price_column(self):
        row = get_valid_product_row()
        row.pop('price')

        response = self.upload_rows([row])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_missing_category_uses_default_value(self):
        row = get_valid_product_row()
        row.pop('category')

        response = self.upload_rows([row])

        product = Product.objects.filter(user_id=self.user).first()

        self.assertRedirects(response, reverse('dashboard'))
        self.assertIsNotNone(product)
        self.assertEqual(product.category, 'neutral')


    def test_upload_non_excel_file(self):
        invalid_file = SimpleUploadedFile('products.txt', b'This is not an Excel file', content_type='text/plain')

        response = self.client.post(reverse('upload'), {'excel_file': invalid_file})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_corrupted_excel_file_is_rejected(self):
        corrupted_file = SimpleUploadedFile(
            'products.xlsx',
            b'Invalid Excel content',
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        response = self.client.post(reverse('upload'), {'excel_file': corrupted_file})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_upload_empty_excel_file(self):
        columns = ['name', 'shop_name', 'category', 'description', 'price']

        response = self.upload_rows([], columns=columns)

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_upload_excel_with_valid_rows_only(self):
        rows = [
            {
                'name': 'Mobile',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Android mobile',
                'price': 25000
            },
            {
                'name': 'Laptop',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 65000
            }
        ]

        response = self.upload_rows(rows)

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.filter(user_id=self.user).count(), 2)
        self.assertNotIn('preview_data', self.client.session)


    def test_upload_excel_with_invalid_rows_only(self):
        rows = [
            {
                'name': '',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Android mobile',
                'price': 25000
            },
            {
                'name': 'Laptop',
                'shop_name': '',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 65000
            }
        ]

        response = self.upload_rows(rows)

        preview_data = self.client.session.get('preview_data')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'preview.html')
        self.assertEqual(Product.objects.count(), 0)
        self.assertEqual(len(preview_data), 2)


    def test_upload_excel_with_valid_and_invalid_rows(self):
        rows = [
            {
                'name': 'Mobile',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Android mobile',
                'price': 25000
            },
            {
                'name': '',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 65000
            }
        ]

        response = self.upload_rows(rows)

        preview_data = self.client.session.get('preview_data')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'preview.html')
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Mobile').exists())
        self.assertEqual(len(preview_data), 1)


    def test_all_valid_rows_import_and_redirect_to_dashboard(self):
        response = self.upload_rows([get_valid_product_row()])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())
        self.assertNotIn('preview_data', self.client.session)


    def test_valid_rows_imported_and_invalid_rows_sent_to_preview(self):
        rows = [
            {
                'name': 'Mobile',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Android mobile',
                'price': 25000
            },
            {
                'name': 'Laptop',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 'invalid'
            }
        ]

        response = self.upload_rows(rows)

        preview_data = self.client.session.get('preview_data')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Mobile').exists())
        self.assertFalse(Product.objects.filter(user_id=self.user, name='Laptop').exists())
        self.assertEqual(len(preview_data), 1)
        self.assertEqual(preview_data[0]['name'], 'Laptop')


    def test_all_invalid_rows_are_sent_to_preview(self):
        rows = [
            {
                'name': '',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Android mobile',
                'price': -100
            },
            {
                'name': 'Laptop',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': '',
                'price': 0
            }
        ]

        response = self.upload_rows(rows)

        preview_data = self.client.session.get('preview_data')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Product.objects.count(), 0)
        self.assertEqual(len(preview_data), 2)
        self.assertEqual(preview_data[0]['valid'], False)
        self.assertEqual(preview_data[1]['valid'], False)


    def test_duplicate_product_updates_existing_product(self):
        product = Product.objects.create(
            user_id=self.user,
            name='Samsung Mobile',
            shop_name='Mobile Store',
            category='Electronics',
            description='Old description',
            price=Decimal('20000.00')
        )

        response = self.upload_rows([get_valid_product_row()])

        product.refresh_from_db()

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.filter(user_id=self.user, name='Samsung Mobile', shop_name='Mobile Store').count(), 1)
        self.assertEqual(product.description, 'Samsung Android mobile')
        self.assertEqual(product.price, Decimal('25000.00'))


    def test_product_matching_is_case_insensitive(self):
        product = Product.objects.create(
            user_id=self.user,
            name='Samsung Mobile',
            shop_name='Mobile Store',
            category='Electronics',
            description='Old description',
            price=Decimal('20000.00')
        )

        rows = [
            {
                'name': 'samsung mobile',
                'shop_name': 'mobile store',
                'category': 'Electronics',
                'description': 'Updated description',
                'price': 30000
            }
        ]

        self.upload_rows(rows)

        product.refresh_from_db()

        self.assertEqual(Product.objects.filter(user_id=self.user).count(), 1)
        self.assertEqual(product.description, 'Updated description')
        self.assertEqual(product.price, Decimal('30000.00'))


    def test_same_product_for_different_user_is_not_updated(self):
        other_product = Product.objects.create(
            user_id=self.other_user,
            name='Samsung Mobile',
            shop_name='Mobile Store',
            category='Electronics',
            description='Other user product',
            price=Decimal('15000.00')
        )

        self.upload_rows([get_valid_product_row()])

        other_product.refresh_from_db()

        self.assertEqual(other_product.description, 'Other user product')
        self.assertEqual(other_product.price, Decimal('15000.00'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())
        self.assertEqual(Product.objects.filter(name='Samsung Mobile', shop_name='Mobile Store').count(), 2)


    def test_same_name_with_different_shop_creates_new_product(self):
        Product.objects.create(
            user_id=self.user,
            name='Samsung Mobile',
            shop_name='First Store',
            category='Electronics',
            description='First product',
            price=Decimal('20000.00')
        )

        rows = [
            {
                'name': 'Samsung Mobile',
                'shop_name': 'Second Store',
                'category': 'Electronics',
                'description': 'Second product',
                'price': 25000
            }
        ]

        self.upload_rows(rows)

        self.assertEqual(Product.objects.filter(user_id=self.user, name='Samsung Mobile').count(), 2)


    def test_same_shop_with_different_name_creates_new_product(self):
        Product.objects.create(
            user_id=self.user,
            name='Samsung Mobile',
            shop_name='Mobile Store',
            category='Electronics',
            description='First product',
            price=Decimal('20000.00')
        )

        rows = [
            {
                'name': 'OnePlus Mobile',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Second product',
                'price': 30000
            }
        ]

        self.upload_rows(rows)

        self.assertEqual(Product.objects.filter(user_id=self.user, shop_name='Mobile Store').count(), 2)


    def test_valid_rows_are_not_imported_twice(self):
        row = get_valid_product_row()

        self.upload_rows([row])
        self.upload_rows([row])

        product_count = Product.objects.filter(user_id=self.user, name='Samsung Mobile', shop_name='Mobile Store').count()

        self.assertEqual(product_count, 1)


    def test_price_is_saved_as_decimal(self):
        self.upload_rows([get_valid_product_row()])

        product = Product.objects.get(user_id=self.user, name='Samsung Mobile')

        self.assertEqual(product.price, Decimal('25000.00'))


    def test_uppercase_excel_extension_is_accepted(self):
        response = self.upload_rows([get_valid_product_row()], filename='PRODUCTS.XLSX')

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())


    def test_decorated_excel_headers_are_normalized(self):
        rows = [
            {
                'Name *': 'Samsung Mobile',
                'Shop Name *': 'Mobile Store',
                'Category': 'Electronics',
                'Description *': 'Samsung Android mobile',
                'Price *': 25000
            }
        ]

        response = self.upload_rows(rows)

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())


    def test_excel_headers_with_wrong_names_are_rejected(self):
        rows = [
            {
                'product_name': 'Samsung Mobile',
                'store': 'Mobile Store',
                'details': 'Samsung Android mobile',
                'amount': 25000
            }
        ]

        response = self.upload_rows(rows)

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_email_not_sent_when_all_rows_are_valid(self):
        with patch('goods.views.send_invalid_excel_email') as mock_email:
            response = self.upload_rows([get_valid_product_row()])

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())
        mock_email.assert_not_called()


# ==================================================
# PREVIEW TESTS
# ==================================================

class PreviewTestCase(TestCase):

    def setUp(self):
        self.client = Client()

        self.user = User.objects.create_user(username='testuser', email='testuser@gmail.com', password='Password123!')

        self.client.login(username='testuser', password='Password123!')


    def save_preview_data(self, preview_data):
        session = self.client.session
        session['preview_data'] = preview_data
        session.save()


    def get_invalid_preview_row(self):
        return {
            'row_number': 2,
            'name': '',
            'shop_name': 'Mobile Store',
            'category': 'Electronics',
            'description': 'Samsung Android mobile',
            'price': 25000,
            'errors': ['Invalid Name'],
            'valid': False
        }


    def test_preview_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('preview'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


    def test_import_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('import_products'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


    def test_preview_without_session_data_redirects_to_dashboard(self):
        response = self.client.get(reverse('preview'))

        self.assertRedirects(response, reverse('dashboard'))


    def test_import_without_session_data_redirects_to_dashboard(self):
        response = self.client.get(reverse('import_products'))

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_preview_displays_only_invalid_rows(self):
        preview_data = [
            self.get_invalid_preview_row(),
            {
                'row_number': 3,
                'name': 'Laptop',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 'invalid',
                'errors': ['Invalid Price'],
                'valid': False
            }
        ]

        self.save_preview_data(preview_data)

        response = self.client.get(reverse('preview'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'preview.html')
        self.assertEqual(len(response.context['products']), 2)
        self.assertEqual(response.context['invalid_rows'], 2)


    def test_preview_row_can_be_corrected(self):
        self.save_preview_data([self.get_invalid_preview_row()])

        response = self.client.post(reverse('preview'), {'total_rows': '1', 'row_number0': '2', 'name0': 'Samsung Mobile', 'category0': 'Electronics', 'shop_name0': 'Mobile Store', 'description0': 'Samsung Android mobile', 'price0': '25000'})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())


    def test_corrected_valid_row_is_imported(self):
        self.save_preview_data([self.get_invalid_preview_row()])

        response = self.client.post(reverse('preview'), {'total_rows': '1', 'row_number0': '2', 'name0': 'Corrected Mobile', 'category0': 'Electronics', 'shop_name0': 'Mobile Store', 'description0': 'Corrected description', 'price0': '30000'})

        product = Product.objects.filter(user_id=self.user, name='Corrected Mobile').first()

        self.assertRedirects(response, reverse('dashboard'))
        self.assertIsNotNone(product)
        self.assertEqual(product.price, Decimal('30000.00'))
        self.assertNotIn('preview_data', self.client.session)


    def test_still_invalid_row_is_not_imported(self):
        self.save_preview_data([self.get_invalid_preview_row()])

        fake_file_path = MagicMock()

        with patch('goods.views.create_invalid_excel', return_value=fake_file_path), patch('goods.views.send_invalid_excel_email'):
            response = self.client.post(reverse('preview'), {'total_rows': '1', 'row_number0': '2', 'name0': '', 'category0': 'Electronics', 'shop_name0': 'Mobile Store', 'description0': 'Samsung Android mobile', 'price0': '25000'})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_preview_row_can_be_excluded(self):
        self.save_preview_data([self.get_invalid_preview_row()])

        response = self.client.post(reverse('preview'), {'total_rows': '1', 'delete_rows': ['0']})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)


    def test_import_clears_preview_session(self):
        preview_data = [
            {
                'row_number': 2,
                'name': 'Samsung Mobile',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Samsung Android mobile',
                'price': 25000,
                'errors': [],
                'valid': True
            }
        ]

        self.save_preview_data(preview_data)

        response = self.client.get(reverse('import_products'))

        self.assertRedirects(response, reverse('dashboard'))
        self.assertNotIn('preview_data', self.client.session)
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())


    def test_email_sent_when_invalid_rows_remain(self):
        self.save_preview_data([self.get_invalid_preview_row()])

        fake_file_path = MagicMock()

        with patch('goods.views.create_invalid_excel', return_value=fake_file_path), patch('goods.views.send_invalid_excel_email') as mock_email:
            response = self.client.get(reverse('import_products'))

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(Product.objects.count(), 0)
        self.assertNotIn('preview_data', self.client.session)
        mock_email.assert_called_once_with(self.user.email, fake_file_path)


    def test_import_products_imports_only_valid_rows(self):
        preview_data = [
            {
                'row_number': 2,
                'name': 'Samsung Mobile',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Samsung Android mobile',
                'price': 25000,
                'errors': [],
                'valid': True
            },
            {
                'row_number': 3,
                'name': '',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 65000,
                'errors': ['Invalid Name'],
                'valid': False
            }
        ]

        self.save_preview_data(preview_data)

        fake_file_path = MagicMock()

        with patch('goods.views.create_invalid_excel', return_value=fake_file_path), patch('goods.views.send_invalid_excel_email') as mock_email:
            response = self.client.get(reverse('import_products'))

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Samsung Mobile').exists())
        self.assertFalse(Product.objects.filter(user_id=self.user, shop_name='Laptop Store').exists())
        mock_email.assert_called_once()


    def test_editing_one_preview_row_does_not_update_another_row(self):
        preview_data = [
            {
                'row_number': 2,
                'name': '',
                'shop_name': 'Mobile Store',
                'category': 'Electronics',
                'description': 'Android mobile',
                'price': 25000,
                'errors': ['Invalid Name'],
                'valid': False
            },
            {
                'row_number': 3,
                'name': 'Laptop',
                'shop_name': 'Laptop Store',
                'category': 'Electronics',
                'description': 'Gaming laptop',
                'price': 'invalid',
                'errors': ['Invalid Price'],
                'valid': False
            }
        ]

        self.save_preview_data(preview_data)

        fake_file_path = MagicMock()

        with patch('goods.views.create_invalid_excel', return_value=fake_file_path), patch('goods.views.send_invalid_excel_email') as mock_email:
            response = self.client.post(reverse('preview'), {'total_rows': '2', 'row_number0': '2', 'name0': 'Corrected Mobile', 'category0': 'Electronics', 'shop_name0': 'Mobile Store', 'description0': 'Android mobile', 'price0': '25000'})

        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Product.objects.filter(user_id=self.user, name='Corrected Mobile').exists())
        self.assertFalse(Product.objects.filter(user_id=self.user, name='Laptop').exists())
        self.assertEqual(Product.objects.filter(user_id=self.user).count(), 1)
        mock_email.assert_called_once()