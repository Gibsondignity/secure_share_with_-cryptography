from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile

class CustomUserCreationForm(UserCreationForm):
    phone = forms.CharField(max_length=15, required=True)
    security_question1 = forms.CharField(max_length=100, required=True)
    security_answer1 = forms.CharField(max_length=100, required=True)
    security_question2 = forms.CharField(max_length=100, required=True)
    security_answer2 = forms.CharField(max_length=100, required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2',
                  'phone', 'security_question1', 'security_answer1',
                  'security_question2', 'security_answer2']

    def save(self, commit=True):
        user = super().save(commit)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile = user.profile
            profile.phone = self.cleaned_data['phone']
            profile.security_question1 = self.cleaned_data['security_question1']
            profile.security_answer1 = self.cleaned_data['security_answer1']
            profile.security_question2 = self.cleaned_data['security_question2']
            profile.security_answer2 = self.cleaned_data['security_answer2']
            profile.save()
        return user
