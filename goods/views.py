from django.shortcuts import render, redirect, get_object_or_404
from .models import *
from django.contrib.auth import authenticate, login, get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import pandas as pd
from .utils import create_invalid_excel
from django.http import Http404,FileResponse
from .tasks import send_invalid_excel_email
from django.db import transaction
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .forms import RegistrationForm

User = get_user_model()


@require_POST
def validate_registration_email(request):

    email = request.POST.get("email", "").strip().lower()

    if not email:
        return JsonResponse({"valid": False,"message": "Email is required."})

    if " " in email:
        return JsonResponse({"valid": False,"message": "Email cannot contain spaces."})

    if not email.endswith(("@gmail.com","@inessconsulting.com")):
        return JsonResponse({"valid": False,"message": "Only @gmail.com and @inessconsulting.com are accepted."})

    username = email.split("@", 1)[0]

    email_exists = User.objects.filter(email__iexact=email).exists()

    username_exists = User.objects.filter(username__iexact=username).exists()

    if email_exists or username_exists:

        return JsonResponse({"valid": False,"message": "An account with this email already exists."})

    return JsonResponse({"valid": True,"message": "Email is available."})


def register(request):

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():

        user = form.save()

        messages.success(
            request,
            f"Account created successfully for <strong>{user.username}</strong>.",extra_tags="register_success"
        )

        return redirect("login")

    return render(request,"register.html",{"form": form})




def userlogin(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            if "@" in username:
                user_obj = User.objects.get(email=username)
            else:
                user_obj = User.objects.get(username=username)

        except User.DoesNotExist:
            LoginHistory.objects.create(
                username=username,
                status="FAILED",
                failure_reason="User does not exist"
            )

            messages.error(
                request,
                "User does not exist",
                extra_tags="inline_error"
            )
            return redirect("login")

        user = authenticate(
            request,
            username=user_obj.username,
            password=password
        )

        if user is None:
            LoginHistory.objects.create(
                user=user_obj,
                username=user_obj.username,
                status="FAILED",
                failure_reason="Invalid Password"
            )

            messages.error(
                request,
                "Invalid Password",
                extra_tags="inline_error"
            )
            return redirect("login")

        login(request, user)

        LoginHistory.objects.create(
            user=user,
            username=user.username,
            status="SUCCESS"
        )

        return redirect(request.GET.get("next", "dashboard"))

    return render(request, "login.html")


@login_required(login_url="login")
def home(request):
    return render(request, "profile.html", {
        "user": request.user
    })


def logout_view(request):
    LoginHistory.objects.filter(
        user=request.user,
        logout_time__isnull=True
    ).update(
        logout_time=timezone.now()
    )

    logout(request)
    return redirect("login")

@login_required(login_url='login')
def update_profile(request):

    if request.method == "POST":

        name = request.POST.get("first_name")

        if name is None or not name.strip():
            messages.error(request, "Invalid Name")
            return redirect("profile")

        user = request.user
        user.first_name = name
        user.save()

        messages.success(request, "Profile updated successfully.")

    return redirect("profile")



@login_required(login_url='login')
def dashboard(request):

    products = Product.objects.filter(user_id=request.user).order_by("-id")

    context = {
        "products": products
    }

    return render(request, "dashboard.html", context)


@login_required(login_url='login')
def delete_product(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    if request.method != "POST":
        messages.error(request, "Invalid request.")
        return redirect("dashboard")

    if product.user_id != request.user:
        messages.error(request, "You are not authorized to delete this product.")
        return redirect("dashboard")

    product.delete()

    messages.success(request, "Product deleted successfully.")

    return redirect("dashboard")


@login_required(login_url='login')
def update_product(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    if request.method == "POST":

        if product.user_id != request.user:
            messages.error(request,"You are not authorized to update this product")
            return redirect("dashboard")

        name = request.POST.get("name")
        category = clean_category(request.POST.get("category"))
        shop_name = request.POST.get("shop_name")
        description = request.POST.get("description")
        price = request.POST.get("price")

        errors = []

        if not name or not name.strip():
            errors.append("Invalid Name")

        if not shop_name or not shop_name.strip():
            errors.append("Invalid Shop Name")

        if not description or not description.strip():
            errors.append("Invalid Description")

        if not price or str(price).strip() == "":
            errors.append("Invalid Price")
            price_value = 0
        else:
            try:
                price_value = float(price)
                if price_value <= 0:
                    errors.append("Price must be greater than zero")
            except:
                errors.append("Invalid Price")
                price_value = 0

        if errors:
            messages.error(request, " ".join(errors))
            return redirect("dashboard")

        product.name = name
        product.category = category
        product.shop_name = shop_name
        product.description = description
        product.price = price_value
        product.save()

        messages.success(request, "Product updated successfully.")

        return redirect("dashboard")

    return redirect("dashboard")




def is_blank(value):

    if value is None:
        return True

    try:
        if pd.isna(value):
            return True
    except:
        pass

    if str(value).strip() == "":
        return True

    return False


def clean_text(value):

    if is_blank(value):
        return ""

    return str(value).strip()

def clean_category(value):
    if value is None:
        return "neutral"

    value = str(value).strip()

    if value == "" or value.lower() in ["none", "nan", "null"]:
        return "neutral"

    return value


def get_preview_counts(preview_data, imported_valid_rows=0):

    invalid_rows = sum(1 for row in preview_data if not row["valid"])
    total_rows = len(preview_data)

    return {
        "products": preview_data,
        "invalid_rows": invalid_rows,
        "valid_rows": 0,
        "total_rows": total_rows,
        "imported_valid_rows": imported_valid_rows,
    }


def validate_preview_row(row_number, name,category,shop_name, description, price):

    errors = []

    name = clean_text(name)
    shop_name = clean_text(shop_name)
    description = clean_text(description)
    category=clean_category(category)

    if not name:
        errors.append("Invalid Name")

    if not shop_name:
        errors.append("Invalid Shop Name")

    if not description:
        errors.append("Invalid Description")

    if is_blank(price):
        errors.append("Invalid Price")
        price_value = price
    else:
        try:
            price_value = float(str(price).strip())

            if price_value <= 0:
                errors.append("Invalid Price")

        except:
            errors.append("Invalid Price")
            price_value = price

    return {
        "row_number": row_number,
        "name": name,
        "shop_name": shop_name,
        "category":category,
        "description": description,
        "price": price_value,
        "errors": errors,
        "valid": len(errors) == 0,
    }


def import_valid_rows(request, valid_rows):

    created_count = 0
    updated_count = 0

    with transaction.atomic():

        for row in valid_rows:

            name = clean_text(row["name"])
            category = clean_category(row["category"])
            shop_name = clean_text(row["shop_name"])
            description = clean_text(row["description"])
            price = row["price"]

            existing_product = Product.objects.filter(
                user_id=request.user,
                name__iexact=name,
                shop_name__iexact=shop_name
            ).first()

            if existing_product:

                existing_product.name = name
                existing_product.category = category
                existing_product.shop_name = shop_name
                existing_product.description = description
                existing_product.price = price

                existing_product.save(update_fields=[
                    "name",
                    "category",
                    "shop_name",
                    "description",
                    "price"
                ])

                updated_count += 1

            else:

                Product.objects.create(
                    user_id=request.user,
                    name=name,
                    category=category,
                    shop_name=shop_name,
                    description=description,
                    price=price
                )

                created_count += 1

    return {
        "created_count": created_count,
        "updated_count": updated_count,
        "total_saved": created_count + updated_count,
    }


def import_preview_data(request, preview_data):

    if not preview_data:
        messages.error(request, "No preview data found.")
        return redirect("dashboard")

    valid_rows = []
    invalid_rows = []

    for row in preview_data:

        if row["valid"]:
            valid_rows.append(row)
        else:
            invalid_rows.append(row)

    imported_count = import_valid_rows(request, valid_rows)

    if invalid_rows:

        file_path = create_invalid_excel(invalid_rows)
        try:
            send_invalid_excel_email(request.user.email, file_path)
        finally:
            file_path.unlink(missing_ok=True)

        request.session.pop("preview_data", None)

        if imported_count["total_saved"] > 0:
            messages.success(
                request,
                f"{imported_count['total_saved']} corrected row(s) imported successfully.<br>"
                f"{len(invalid_rows)} row(s) are still invalid and have been sent to your email."
            )
        else:
            messages.warning(
                request,
                f"No rows were imported.<br>"
                f"{len(invalid_rows)} invalid row(s) have been sent to your email."
            )

        return redirect("dashboard")

    request.session.pop("preview_data", None)

    messages.success(
        request,
        f"All corrected rows imported successfully.<br>"
        f"Total rows imported: {imported_count['total_saved']}"
    )

    return redirect("dashboard")

@login_required(login_url='login')
def upload_excel(request):

    if request.method == "POST" and request.FILES.get("excel_file"):

        excel_file = request.FILES["excel_file"]

        try:
            df = pd.read_excel(excel_file)
            df.columns = df.columns.str.strip(" *").str.lower().str.replace(" ", "_")

        except:
            messages.error(request, "Invalid Excel file.")
            return redirect("dashboard")

        if df.empty:
            messages.error(request, "Uploaded Excel file is empty.")
            return redirect("dashboard")

        required_columns = [
            "name",
            "shop_name",
            "description",
            "price"
        ]

        missing_columns = []

        for col in required_columns:

            if col not in df.columns:
                missing_columns.append(col)

        if missing_columns:
            messages.error(
                request,
                f"Missing Columns : {', '.join(missing_columns)}"
            )
            return redirect("dashboard")
        
        if "category" not in df.columns:
            df["category"] = "neutral"

        valid_rows = []
        invalid_rows = []

        df = df[[
            "name",
            "shop_name",
            "category",
            "description",
            "price"
        ]]

        for index, row in df.iterrows():

            row_number = index + 2

            row_data = validate_preview_row(
                row_number=row_number,
                name=row["name"],
                category=row["category"],
                shop_name=row["shop_name"],
                description=row["description"],
                price=row["price"]
            )

            if row_data["valid"]:
                valid_rows.append(row_data)
            else:
                invalid_rows.append(row_data)

        imported_count = import_valid_rows(request, valid_rows)

        if invalid_rows:

            request.session["preview_data"] = invalid_rows

            messages.success(
                request,
                f"{imported_count['total_saved']} valid row(s) imported successfully."
            )

            messages.error(
                request,
                f"{len(invalid_rows)} invalid row(s) found. Please correct them below."
            )

            return render(
                request,
                "preview.html",
                get_preview_counts(
                    invalid_rows,
                    imported_valid_rows=imported_count['total_saved']
                )
            )

        request.session.pop("preview_data", None)

        messages.success(
            request,
            f"Products imported successfully.<br>"
            f"Total valid rows imported: {imported_count['total_saved']}<br>"
            f"Invalid rows: 0"
        )

        return redirect("dashboard")

    return redirect("dashboard")


@login_required(login_url='login')
def preview_page(request):

    preview_data = request.session.get("preview_data", [])

    if request.method == "POST":

        if not preview_data:
            messages.error(request, "No preview data found.")
            return redirect("dashboard")

        updated_data = []

        total_rows = int(request.POST.get("total_rows", len(preview_data)))

        delete_rows = set()

        for row_index in request.POST.getlist("delete_rows"):

            try:
                delete_rows.add(int(row_index))
            except:
                pass

        for i in range(total_rows):

            if i >= len(preview_data):
                continue

            if i in delete_rows:
                continue

            original_row = preview_data[i]

            if f"name{i}" not in request.POST:
                updated_data.append(original_row)
                continue

            row_number = request.POST.get(
                f"row_number{i}",
                original_row.get("row_number")
            )

            name = request.POST.get(
                f"name{i}",
                original_row.get("name", "")
            )

            category = request.POST.get(
                f"category{i}",
                original_row.get("category", "")
            )

            shop_name = request.POST.get(
                f"shop_name{i}",
                original_row.get("shop_name", "")
            )

            description = request.POST.get(
                f"description{i}",
                original_row.get("description", "")
            )

            price = request.POST.get(
                f"price{i}",
                original_row.get("price", "")
            )

            row_data = validate_preview_row(
                row_number,
                name,
                category,
                shop_name,
                description,
                price
            )

            updated_data.append(row_data)

        return import_preview_data(request, updated_data)

    if not preview_data:
        messages.error(request, "No invalid rows found.")
        return redirect("dashboard")

    return render(
        request,
        "preview.html",
        get_preview_counts(preview_data)
    )


@login_required(login_url='login')
def import_products(request):

    preview_data = request.session.get("preview_data", [])

    if not preview_data:
        messages.error(request, "No preview data found.")
        return redirect("dashboard")

    return import_preview_data(request, preview_data)


@login_required(login_url='login')
@require_POST
def save_single_row(request):
    """
    AJAX endpoint: validates and immediately imports one corrected row.
    Removes it from the session on success so it disappears from the table.
    Returns JSON:
      { "status": "valid" }                        — row imported, remove from table
      { "status": "invalid", "errors": [...] }     — still broken, show updated errors
    """

    preview_data = request.session.get("preview_data", [])

    if not preview_data:
        return JsonResponse({"status": "error", "message": "No preview data in session."}, status=400)

    try:
        row_index = int(request.POST.get("row_index", -1))
    except (ValueError, TypeError):
        return JsonResponse({"status": "error", "message": "Invalid row index."}, status=400)

    if row_index < 0 or row_index >= len(preview_data):
        return JsonResponse({"status": "error", "message": "Row index out of range."}, status=400)

    original_row = preview_data[row_index]

    row_number  = request.POST.get("row_number",  original_row.get("row_number"))
    name        = request.POST.get("name",        original_row.get("name", ""))
    category    = request.POST.get("category",    original_row.get("category", ""))
    shop_name   = request.POST.get("shop_name",   original_row.get("shop_name", ""))
    description = request.POST.get("description", original_row.get("description", ""))
    price       = request.POST.get("price",       original_row.get("price", ""))

    row_data = validate_preview_row(row_number, name, category, shop_name, description, price)

    if row_data["valid"]:
        # Import immediately
        import_valid_rows(request, [row_data])

        # Remove from session
        preview_data.pop(row_index)
        request.session["preview_data"] = preview_data
        request.session.modified = True

        return JsonResponse({"status": "valid"})

    else:
        # Update the session entry with latest values so it stays in sync
        preview_data[row_index] = row_data
        request.session["preview_data"] = preview_data
        request.session.modified = True

        return JsonResponse({"status": "invalid", "errors": row_data["errors"]})


@login_required(login_url='login')
def change_password(request):

    if request.method == "POST":

        current_password = request.POST.get("current_password")
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")

        user = request.user

        if not user.check_password(current_password):
            messages.error(
                request,
                "Current password is incorrect.",
                extra_tags="inline_error"
            )
            return redirect("change_password")

        if new_password != confirm_password:
            messages.error(
                request,
                "New passwords do not match.",
                extra_tags="inline_error"
            )
            return redirect("change_password")

        if len(new_password) < 8:
            messages.error(
                request,
                "New password must be at least 8 characters long.",
                extra_tags="inline_error"
            )
            return redirect("change_password")

        user.set_password(new_password)
        user.save()

        messages.success(request, "Password changed successfully.")

        return redirect("login")

    return render(request, "profile.html")

@login_required(login_url='login')
def download_template(request):
    file_path = (
        settings.RESOURCES_DIR/'template'/'Sample_template.xlsx')
    
    if not file_path.exists():
        raise Http404("Template file not found")
    
    return FileResponse(open(file_path,'rb'), as_attachment = True,filename="Sample_template.xlsx")




