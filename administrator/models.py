from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        RESEPSIONIS = "resepsionis", "Resepsionis"
        CUSTOMER = "customer", "Customer"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )

    nomor_hp = models.CharField(
        max_length=20,
        blank=True,
    )

    alamat = models.TextField(
        blank=True,
    )

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMINISTRATOR

        super().save(*args, **kwargs)

    def __str__(self):
        nama_lengkap = self.get_full_name()

        if nama_lengkap:
            return nama_lengkap

        return self.username