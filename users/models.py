from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Пользователь с датой рождения."""

    birth_date = models.DateField("Дата рождения", null=True, blank=True)

    def __str__(self):
        return self.username
