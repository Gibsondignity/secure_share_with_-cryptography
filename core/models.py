from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

from django.contrib.auth.models import User
from django.db import models
import os

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15)
    security_question1 = models.CharField(max_length=100, null=True)
    security_answer1 = models.CharField(max_length=100, null=True)
    security_question2 = models.CharField(max_length=100, null=True)
    security_answer2 = models.CharField(max_length=100, null=True)
    
    # Add for E2E encryption
    public_key = models.BinaryField(null=True, blank=True)
    private_key_encrypted = models.BinaryField(null=True, blank=True)  # Encrypted with password

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Folder(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='folders')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('owner', 'name', 'parent')  # Prevent duplicate names in same folder

    def __str__(self):
        return f"{self.name} ({self.owner.username})"
    
    def get_full_path(self):
        """Returns full path like 'Documents/Reports/Q3'"""
        components = []
        folder = self
        while folder:
            components.append(folder.name)
            folder = folder.parent
        return '/'.join(reversed(components))


def encrypted_file_upload_path(instance, filename):
    return f"encrypted/{instance.owner.username}/{filename}.enc"


# models.py
class EncryptedFile(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_files', null=True)
    folder = models.ForeignKey(Folder, on_delete=models.SET_NULL, null=True, blank=True, related_name='files')
    file_name = models.CharField(max_length=255, null=True, blank=True)
    file_size = models.BigIntegerField(null=True, blank=True)  # Store original file size
    encrypted_file = models.FileField(upload_to='encrypted/', null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Encrypted')
    fernet_key = models.BinaryField(null=True, blank=True)  # ← Add this field
    shared_with = models.ManyToManyField(User, related_name='shared_files', blank=True, null=True)

    def __str__(self):
        return self.file_name


class FileShare(models.Model):
    file = models.ForeignKey(EncryptedFile, on_delete=models.CASCADE, related_name='shares', null=True)
    shared_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='files_shared', null=True)
    shared_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='files_received', null=True)
    shared_at = models.DateTimeField(auto_now_add=True)
    is_downloaded = models.BooleanField(default=False)
    encryption_key = models.BinaryField(null=True, blank=True)  # Encrypted Fernet key for recipient
    can_download = models.BooleanField(default=True)  # Optional: allow revoking download
    revoked = models.BooleanField(default=False)

    class Meta:
        unique_together = ('file', 'shared_to')  # One share per user

    def __str__(self):
        return f"{self.file.file_name} → {self.shared_to.username}"


class FileAnalytics(models.Model):
    file = models.OneToOneField(EncryptedFile, on_delete=models.CASCADE, related_name='analytics', null=True)
    downloads = models.IntegerField(default=0)
    last_accessed = models.DateTimeField(null=True, blank=True)
    access_count = models.IntegerField(default=0)

    def __str__(self):
        return f"Analytics for {self.file.file_name}"
