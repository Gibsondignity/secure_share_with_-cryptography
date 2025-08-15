from django.contrib import admin

# Register your models here.
admin.site.site_header = "Secure File Storage Admin"
admin.site.site_title = "Secure File Storage Admin Portal"
admin.site.index_title = "Welcome to Secure File Storage Admin Portal"
from .models import Profile, Folder, EncryptedFile
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'security_question1', 'security_question2')
    search_fields = ('user__username', 'phone')