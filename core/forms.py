from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import MakeUpClass, Material


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'placeholder': 'Username', 'class': 'form-input', 'autofocus': True}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': '••••••••', 'class': 'form-input'}))


class MakeUpClassForm(forms.ModelForm):
    class Meta:
        model = MakeUpClass
        fields = ['subject', 'date', 'time', 'duration_minutes', 'room', 'max_students', 'description', 'status']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
            'time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-input'}),
            'subject': forms.TextInput(attrs={'class': 'form-input'}),
            'room': forms.TextInput(attrs={'class': 'form-input'}),
            'duration_minutes': forms.NumberInput(attrs={'class': 'form-input'}),
            'max_students': forms.NumberInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'status': forms.Select(attrs={'class': 'form-input'}),
        }


class AttendanceCodeForm(forms.Form):
    code = forms.CharField(
        max_length=8, min_length=8,
        widget=forms.TextInput(attrs={
            'placeholder': 'XXXXXXXX',
            'class': 'form-input code-input',
            'style': 'text-transform:uppercase;letter-spacing:6px;font-size:1.5rem;text-align:center;',
            'autofocus': True,
        })
    )


class RegistrationApplyForm(forms.Form):
    reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional: reason for attending...', 'class': 'form-input'})
    )


class MaterialUploadForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ['title', 'file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Lecture Notes - Chapter 3'}),
            'file': forms.FileInput(attrs={'class': 'form-input'}),
        }
