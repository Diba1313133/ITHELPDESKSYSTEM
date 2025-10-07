
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.exceptions import ValidationError
from .models import Ticket, TicketAttachment, TicketComment

CustomUser = get_user_model()

class ClientProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Display Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
        }

CustomUser = get_user_model()
class ClientRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    class Meta:
        model = CustomUser  # or your custom user model
        fields = ['username', 'email', 'password1', 'password2']  # add other fields as needed

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Display Name (e.g. John Doe)'
        self.fields['username'].widget.attrs['placeholder'] = 'Enter your display name'

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "client"   # Force client role
        if commit:
            user.save()
        return user


# ---- Staff Creation (only admin can use this) ----
class StaffCreateForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = CustomUser
        fields = ("username", "email", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "staff"   # Force staff role
        if commit:
            user.save()
        return user


# ---- Ticket Creation ----
class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["category", "title", "description"]
        widgets = {
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter ticket title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your issue in detail'
            })
        }


# ---- Ticket Update (only staff/admin) ----
class TicketUpdateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["title", "category", "status", "assigned_to"]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-control'
            })
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        # Only show staff users in assignment dropdown
        self.fields['assigned_to'].queryset = CustomUser.objects.filter(role="staff")
        self.fields['assigned_to'].empty_label = "Select staff member"


# ---- Ticket Attachment ----
class TicketAttachmentForm(forms.ModelForm):
    class Meta:
        model = TicketAttachment
        fields = ["file"]
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.txt,.jpg,.jpeg,.png,.gif'
            })
        }

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Check file size
            if file.size > getattr(settings, 'MAX_UPLOAD_SIZE', 5 * 1024 * 1024):
                raise ValidationError(f"File size must be under {getattr(settings, 'MAX_UPLOAD_SIZE', 5 * 1024 * 1024) // (1024 * 1024)}MB")
            
            # Check file type
            allowed_types = getattr(settings, 'ALLOWED_FILE_TYPES', [
                'image/jpeg', 'image/png', 'image/gif', 'application/pdf', 
                'text/plain', 'application/msword', 
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            ])
            
            if hasattr(file, 'content_type') and file.content_type not in allowed_types:
                raise ValidationError("File type not allowed. Please upload PDF, Word, text, or image files only.")
            
            # Check file extension
            import os
            ext = os.path.splitext(file.name)[1].lower()
            allowed_extensions = ['.pdf', '.doc', '.docx', '.txt', '.jpg', '.jpeg', '.png', '.gif']
            if ext not in allowed_extensions:
                raise ValidationError("File extension not allowed.")
        
        return file


# ---- Ticket Comment ----
class TicketCommentForm(forms.ModelForm):
    class Meta:
        model = TicketComment
        fields = ["content"]
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Write a comment..."
                }
            ),
        }
