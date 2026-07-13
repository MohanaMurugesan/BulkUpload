# goods/forms.py

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class RegistrationForm(forms.Form):

    name = forms.CharField(
        max_length=150,
        required=True,
    )

    email = forms.EmailField(
        required=True,
    )

    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput,
    )

    confirm_password = forms.CharField(
        required=True,
        widget=forms.PasswordInput,
    )

    def clean_email(self):

        email = self.cleaned_data["email"].strip().lower()

        if not email.endswith(("@gmail.com","@inessconsulting.com")):
            raise forms.ValidationError(
                "Only Gmail addresses ending with @gmail.com or @inessconsulting.com are accepted."
            )

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        username = email.split("@", 1)[0]

        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email

    def clean_password(self):

        password = self.cleaned_data["password"]

        # Uses Django's configured password validators
        validate_password(password)

        return password

    def clean(self):

        cleaned_data = super().clean()

        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password:

            if password != confirm_password:

                self.add_error(
                    "confirm_password",
                    "Password and confirm password do not match."
                )

        return cleaned_data

    def save(self):

        email = self.cleaned_data["email"]
        name = self.cleaned_data["name"]
        password = self.cleaned_data["password"]

        username = email.split("@", 1)[0]

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=name,
        )

        return user