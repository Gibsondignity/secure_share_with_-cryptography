from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile
from .utils import generate_rsa_keys, serialize_public_key, serialize_private_key

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        profile = Profile(user=instance)

        # Generate RSA keys
        private_key, public_key = generate_rsa_keys()

        # Serialize keys
        profile.public_key = serialize_public_key(public_key)
        profile.private_key_encrypted = serialize_private_key(private_key, password=None)  # Later: use user password

        profile.save()



@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()