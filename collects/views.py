from django.core.cache import cache
from django.db.models import Count, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .models import Collect, Subscription
from .serializers import (
    CollectReadSerializer,
    CollectShortSerializer,
    CollectWriteSerializer,
    PaymentCreateSerializer,
)


class CollectViewSet(viewsets.ModelViewSet):
    """CRUD для сборов."""

    permission_classes = (IsAuthenticatedOrReadOnly,)

    def get_queryset(self):
        qs = Collect.objects.select_related("author").annotate(
            collected_sum=Coalesce(Sum("payments__amount"), Value(0)),
            donators_count=Count("payments__payer", distinct=True),
        ).order_by("-created_at")
        if self.action == "retrieve":
            qs = qs.prefetch_related("payments")
        return qs

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return CollectReadSerializer
        return CollectWriteSerializer

    @action(detail=False)
    def top(self, request):
        """Топ сборов по донаторам и сумме. Кэшируется на 5 минут."""
        data = cache.get("top_collects")
        if data is None:
            top = (
                Collect.objects.annotate(
                    total_amount=Coalesce(Sum("payments__amount"), Value(0)),
                    unique_donators=Count("payments__payer", distinct=True),
                )
                .select_related("author")
                .order_by("-unique_donators", "-total_amount")[:10]
            )
            data = CollectShortSerializer(top, many=True).data
            cache.set("top_collects", data, 60 * 5)
        return Response(data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def subscribe(self, request, pk=None):
        """Подписка текущего пользователя на чужой сбор."""
        collect = self.get_object()
        if collect.author == request.user:
            return Response(
                {"detail": "Нельзя подписаться на свой сбор."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        Subscription.objects.get_or_create(user=request.user, collect=collect)
        return Response(status=status.HTTP_201_CREATED)


class PaymentViewSet(viewsets.ModelViewSet):
    """Платежи в рамках сбора."""

    serializer_class = PaymentCreateSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)

    def get_queryset(self):
        collect = get_object_or_404(Collect, pk=self.kwargs["collect_pk"])
        return collect.payments.select_related("payer")

    def perform_create(self, serializer):
        collect = get_object_or_404(Collect, pk=self.kwargs["collect_pk"])
        serializer.save(payer=self.request.user, collect=collect)
