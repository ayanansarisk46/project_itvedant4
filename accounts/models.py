from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings

class User(AbstractUser):
    email = models.EmailField(unique=True)

    ROLE_CHOICES = (
        ('user', 'User'),
        ('admin', 'Admin'),
    )

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    is_verified = models.BooleanField(default=False)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

class AuditLog(models.Model):
    ACTION_CHOICES = (
        ('ROLE_CHANGE', 'Role Change'),
        ('STATUS_TOGGLE', 'Status Toggle'),
        ('USER_DELETE', 'User Delete'),
        ('PERMISSION_UPDATE', 'Permission Update'),
    )

    admin = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='performed_actions')
    target_user_email = models.EmailField() # Email is better if user is deleted
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES)
    details = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.admin.email} - {self.action_type} - {self.timestamp}"

class Artwork(models.Model):
    CATEGORY_CHOICES = (
        ('Painting', 'Painting'),
        ('Sculpture', 'Sculpture'),
        ('Digital Art', 'Digital Art'),
        ('Photography', 'Photography'),
        ('Drawing', 'Drawing'),
        ('Other', 'Other'),
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Painting')
    artist_name = models.CharField(max_length=255)
    image = models.ImageField(upload_to='artworks/', null=True, blank=True)
    is_sold = models.BooleanField(default=False)
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title