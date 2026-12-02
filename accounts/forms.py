from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from applicants.models import ApplicantProfile, Education, StudyGoal

User = get_user_model()

INPUT_CLASS = 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-[#1261a0] focus:border-[#1261a0] focus:outline-none text-sm'


class CustomUserCreationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            'class': INPUT_CLASS,
            'placeholder': 'First name',
            'autocomplete': 'given-name',
        })
    )
    last_name = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            'class': INPUT_CLASS,
            'placeholder': 'Last name',
            'autocomplete': 'family-name',
        })
    )
    email = forms.EmailField(
        max_length=150,
        required=True,
        widget=forms.EmailInput(attrs={
            'class': INPUT_CLASS,
            'placeholder': 'name@example.com',
            'autocomplete': 'email',
        })
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ('password1', 'password2'):
            if field_name in self.fields:
                self.fields[field_name].widget.attrs.update({
                    'class': INPUT_CLASS,
                    'placeholder': '••••••••',
                    'autocomplete': 'new-password',
                })

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email'].strip().lower()
        user.email = email
        user.username = email
        if commit:
            user.save()
        return user


class CustomAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-[#1261a0] focus:border-[#1261a0] focus:outline-none text-sm',
            'placeholder': 'name@example.com',
            'autocomplete': 'email'
        })
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-[#1261a0] focus:border-[#1261a0] focus:outline-none text-sm',
            'placeholder': '••••••••',
            'autocomplete': 'current-password'
        })
    )

    def clean_username(self):
        username = self.cleaned_data.get('username', '')
        return username.strip().lower()



from django.conf import settings

class CustomPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        label="Account Email",
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-[#1261a0] focus:border-[#1261a0] focus:outline-none text-sm',
            'placeholder': 'name@example.com',
            'autocomplete': 'email'
        })
    )

    def save(self, **kwargs):
        email = self.cleaned_data.get('email', '')
        matching_users = list(self.get_users(email))
        if getattr(settings, 'DEBUG', False) and not matching_users:
            print("\n" + "=" * 70)
            print(f"  [LEAPATLAS DEV WARNING] Password reset requested for: '{email}'")
            print(f"  NO MATCHING ACTIVE USER FOUND in database with this email!")
            print(f"  Existing user emails in DB: {[u.email for u in User.objects.all()]}")
            print(f"  Django suppresses email dispatch when no user matches.")
            print("=" * 70 + "\n")
        return super().save(**kwargs)

    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email, html_email_template_name=None):
        import logging
        logger = logging.getLogger(__name__)
        try:
            super().send_mail(
                subject_template_name,
                email_template_name,
                context,
                from_email,
                to_email,
                html_email_template_name=html_email_template_name
            )
        except Exception as e:
            logger.error(f"Failed to dispatch password reset email to {to_email}: {e}", exc_info=True)
            if getattr(settings, 'DEBUG', False):
                print(f"  [LEAPATLAS DEV EMAIL ERROR] Password reset email could not be sent: {e}")

        if getattr(settings, 'DEBUG', False):
            protocol = context.get('protocol', 'http')
            domain = context.get('domain', '127.0.0.1:8000')
            uid = context.get('uid', '')
            token = context.get('token', '')
            reset_url = f"{protocol}://{domain}/password-reset-confirm/{uid}/{token}/"
            print("\n" + "=" * 70)
            print(f"  [LEAPATLAS DEV] PASSWORD RESET LINK GENERATED FOR: {to_email}")
            print(f"  CLICKABLE RESET URL:")
            print(f"  --> {reset_url}")
            print("=" * 70 + "\n")


class CustomSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        input_classes = 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-[#1261a0] focus:border-[#1261a0] focus:outline-none text-sm'
        if 'new_password1' in self.fields:
            self.fields['new_password1'].widget.attrs.update({
                'class': input_classes,
                'placeholder': 'Enter new password (min. 8 characters)'
            })
        if 'new_password2' in self.fields:
            self.fields['new_password2'].widget.attrs.update({
                'class': input_classes,
                'placeholder': 'Re-enter new password to confirm'
            })
