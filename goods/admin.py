from django.contrib import admin
from .models import Product,LoginHistory
from simple_history.admin import SimpleHistoryAdmin

# Register your models here.
@admin.register(Product)
class ProductAdmin(SimpleHistoryAdmin):
    list_display=[
        "name",
        "category",
        "shop_name",
        "description",
        "price"
    ]

    search_fields=[
        "shop_name",
        "category",
        "name"
    ]

    ordering=("-price",)


Product_History = Product.history.model

@admin.register(Product_History)
class ProductChanges(admin.ModelAdmin):
    list_display=[
        "history_date",
        "history_type",
        "history_user",
        "name",
        "category",
        "shop_name",
        "description",
        "price",
    ]

    ordering = ("-history_date",)

@admin.register(LoginHistory)
class LoginDetails(admin.ModelAdmin):
    list_display=[
        "user_id",
        "login_time",
        "logout_time",
    ]

    list_filters=[
        "status",
        "login-time",
    ]

    search_filters=[
        "username",
    ]
