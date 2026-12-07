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
    collected_amount = serializers.IntegerField(read_only=True)
    count_donators = serializers.IntegerField(read_only=True)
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


class PaymentCreateSerializer(serializers.ModelSerializer):
    """Платёж для создания."""

    class Meta:
        model = Payment
        fields = ("amount",)


class CollectShortSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField(read_only=True)
    total_amount = serializers.IntegerField(read_only=True)
    unique_donators = serializers.IntegerField(read_only=True)

    class Meta:
        model = Collect
        fields = ("id", "name", "occasion", "author",
                  "total_amount", "unique_donators")
