from django.urls import path
from .views import *
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('register/',register,name='register'),
    path("validate-registration-email/",validate_registration_email,name="validate_registration_email"),
    path('',userlogin,name='login'),
    path('dashboard/', dashboard, name='dashboard'),
    path('update-profile/', update_profile, name='update_profile'),
    path('upload/', upload_excel, name='upload'),
    path('preview/', preview_page, name='preview'),
    path('import/', import_products, name='import_products'),
    path('logout/', logout_view, name='logout'),
    path('profile/', home, name='profile'),
    path('delete/<int:product_id>/', delete_product, name='delete_product'),
    path('update/<int:product_id>/', update_product, name='update_product'),
    path('change-password/', change_password, name='change_password'),
    path('import-products/', import_products, name='import_products'),
    path('download-template',download_template,name="download_template"),
    path('save-row/', save_single_row, name='save_single_row'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)