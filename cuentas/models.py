from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """Usuario personalizado de Ferreteria Lupe."""
    rol = models.CharField(max_length=20, default='cliente')

    def __str__(self):
        return f"{self.username} ({self.rol})"
