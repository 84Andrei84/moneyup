from django.contrib import admin

from .models import Collect, Payment


@admin.register(Collect)
class CollectAdmin(admin.ModelAdmin):
    list_display = ("name", "author", "occasion", "target_amount", "created_at")
    list_filter = ("occasion",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("collect", "payer", "amount", "created_at")
