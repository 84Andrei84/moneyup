from django.db.models import Count, Sum, Value
from django.db.models.functions import Coalesce

from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from collects.models import Collect, Subscription
from collects.serializers import CollectShortSerializer

from .models import User
from .serializers import (
    MyCollectsSerializer,
    PaymentShortSerializer,
    UserCreateSerializer,
    UserMeSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    """Регистрация и личный кабинет."""

    queryset = User.objects.all()

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserMeSerializer

    def get_permissions(self):
        if self.action == "create":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_object(self):
        return self.request.user

    @action(detail=False, methods=["get", "patch"])
    def me(self, request):
        """Профиль текущего пользователя: просмотр и частичное редактирование."""
        if request.method == "GET":
            serializer = UserMeSerializer(request.user)
            return Response(serializer.data)
        serializer = UserMeSerializer(
            request.user, data=request.data, partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def my_collects(self, request):
        user = request.user
        owns = user.collects.all()
        participated = Collect.objects.filter(
            payments__payer=user,
        ).exclude(pk__in=owns.values("pk")).distinct()
        serializer = MyCollectsSerializer(
            {"owns": owns, "participated": participated},
            context={"request": request},
        )
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def my_payments(self, request):
        payments = request.user.payments.select_related("collect")
        serializer = PaymentShortSerializer(payments, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def my_subscriptions(self, request):
        """Сборы, на которые подписан текущий пользователь."""
        collect_ids = Subscription.objects.filter(
            user=request.user,
        ).values_list("collect_id", flat=True)
        collects = (
            Collect.objects.filter(id__in=collect_ids)
            .annotate(
                total_amount=Coalesce(Sum("payments__amount"), Value(0)),
                unique_donators=Count("payments__payer", distinct=True),
            )
        )
        serializer = CollectShortSerializer(collects, many=True)
        return Response(serializer.data)
