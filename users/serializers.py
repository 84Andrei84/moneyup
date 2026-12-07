from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from collects.models import Collect, Payment

from .models import User


class UserCreateSerializer(serializers.ModelSerializer):
    """Регистрация нового пользователя."""

    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("username", "email", "password", "birth_date")

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserMeSerializer(serializers.ModelSerializer):
    """Личный кабинет: просмотр и редактирование своего профиля."""

    class Meta:
        model = User
        fields = ("id", "username", "email", "birth_date")
        read_only_fields = ("id", "username")


class CollectShortSerializer(serializers.ModelSerializer):
    """Короткая версия сбора для личного кабинета."""

    class Meta:
        model = Collect
        fields = (
            "id",
            "name",
            "occasion",
            "collected_amount",
            "count_donators",
        )


class PaymentShortSerializer(serializers.ModelSerializer):
    """Короткая версия платежа для личного кабинета."""

    collect_name = serializers.CharField(source="collect.name", read_only=True)

    class Meta:
        model = Payment
        fields = ("collect", "collect_name", "amount", "created_at")


class MyCollectsSerializer(serializers.Serializer):
    """Ответ эндпоинта «мои сборы»."""

    owns = CollectShortSerializer(many=True)
    participated = CollectShortSerializer(many=True)
