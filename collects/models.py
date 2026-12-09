from django.conf import settings
from django.core.cache import cache
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from collects.tasks import send_collect_created_email, send_payment_email


class Collect(models.Model):
    """Групповой сбор."""

    class Occasion(models.TextChoices):
        BIRTHDAY = "birthday", "День рождения"
        WEDDING = "wedding", "Свадьба"
        CHRISTMAS_TREE = "christmas_tree", "Сбор на ёлку"
        CHARITY = "charity", "Благотворительность"
        OTHER = "other", "Другое"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="collects",
        verbose_name="Автор",
    )
    name = models.CharField("Название", max_length=100)
    occasion = models.CharField(
        "Повод",
        max_length=20,
        choices=Occasion.choices,
        default=Occasion.OTHER,
    )
    description = models.TextField("Описание")
    cover = models.ImageField(
        "Обложка",
        upload_to="covers/",
        null=True,
        blank=True,
    )
    end_datetime = models.DateTimeField("Дата и время окончания")
    target_amount = models.PositiveIntegerField(
        "Целевая сумма",
        null=True,
        blank=True,
        help_text="Оставьте пустым, если суммы нет",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        verbose_name = "Сбор"
        verbose_name_plural = "Сборы"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def collected_amount(self):
        return sum(p.amount for p in self.payments.all())

    @property
    def count_donators(self):
        return self.payments.values("payer").distinct().count()


class Payment(models.Model):
    """Платёж в рамках сбора."""

    collect = models.ForeignKey(
        Collect,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Сбор",
    )
    payer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Плативший",
    )
    amount = models.PositiveIntegerField("Сумма")
    created_at = models.DateTimeField("Дата платежа", auto_now_add=True)

    class Meta:
        verbose_name = "Платёж"
        verbose_name_plural = "Платежи"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.payer} — {self.amount} ₽ к «{self.collect}»"


class Subscription(models.Model):
    """Подписка пользователя на чужой сбор."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="Подписчик",
    )
    collect = models.ForeignKey(
        Collect,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="Сбор",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        constraints = [
            models.UniqueConstraint(
                fields=("user", "collect"),
                name="unique_subscription",
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.collect}"


@receiver(post_save, sender=Payment)
def clear_top_cache(sender, instance, **kwargs):
    """Новый платёж меняет топ — кэш сбрасываем."""
    cache.delete("top_collects")


@receiver(post_delete, sender=Payment)
def clear_top_cache_on_delete(sender, instance, **kwargs):
    """Удаление платежа тоже меняет топ — кэш сбрасываем."""
    cache.delete("top_collects")


@receiver(post_delete, sender=Collect)
def delete_cover_file(sender, instance, **kwargs):
    """Удаляем файл обложки с диска вместе с записью."""
    if instance.cover:
        instance.cover.delete(save=False)


@receiver(post_save, sender=Collect)
def notify_author_about_collect(sender, instance, created, **kwargs):
    if created:
        send_collect_created_email.delay(instance.pk)


@receiver(post_save, sender=Payment)
def notify_donor_about_payment(sender, instance, created, **kwargs):
    if created:
        send_payment_email.delay(instance.pk)
