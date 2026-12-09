from django.utils import timezone

from rest_framework import serializers

from .models import Collect, Payment


class PaymentReadSerializer(serializers.ModelSerializer):
    """Платёж в составе списка платежей сбора."""

    payer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Payment
        fields = ("payer", "amount", "created_at")


class CollectReadSerializer(serializers.ModelSerializer):
    """Сбор для чтения: с вычисляемыми полями и платежами."""

    author = serializers.StringRelatedField(read_only=True)
    occasion = serializers.CharField(source="get_occasion_display", read_only=True)
    collected_amount = serializers.IntegerField(
        source="collected_sum", read_only=True,
    )
    count_donators = serializers.IntegerField(
        source="donators_count", read_only=True,
    )
    payments = PaymentReadSerializer(many=True, read_only=True)

    class Meta:
        model = Collect
        fields = (
            "id",
            "author",
            "name",
            "occasion",
            "description",
            "cover",
            "end_datetime",
            "target_amount",
            "collected_amount",
            "count_donators",
            "payments",
            "created_at",
        )


class CollectWriteSerializer(serializers.ModelSerializer):
    """Сбор для создания и редактирования."""

    class Meta:
        model = Collect
        fields = (
            "name",
            "occasion",
            "description",
            "cover",
            "end_datetime",
            "target_amount",
        )

    def create(self, validated_data):
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data)

    def validate_end_datetime(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError(
                "Дата окончания должна быть в будущем.",
            )
        return value

    def validate_target_amount(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError(
                "Целевая сумма должна быть больше нуля.",
            )
        return value


class PaymentCreateSerializer(serializers.ModelSerializer):
    """Платёж для создания."""

    class Meta:
        model = Payment
        fields = ("amount",)

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Сумма платежа должна быть больше нуля.",
            )
        return value


class CollectShortSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField(read_only=True)
    total_amount = serializers.IntegerField(read_only=True)
    unique_donators = serializers.IntegerField(read_only=True)

    class Meta:
        model = Collect
        fields = (
            "id",
            "name",
            "occasion",
            "author",
            "total_amount",
            "unique_donators",
        )
