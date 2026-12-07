from django.contrib import admin

from .models import Collect, Payment, Subscription


@admin.register(Collect)
class CollectAdmin(admin.ModelAdmin):
    list_display = ("name", "author", "occasion", "target_amount", "created_at")
    list_filter = ("occasion",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("collect", "payer", "amount", "created_at")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "collect", "created_at")
    search_fields = ("user__username", "collect__name")
