from django.shortcuts import get_object_or_404
from rest_framework import viewsets

from .models import Collect
from .serializers import (
    CollectReadSerializer,
    CollectWriteSerializer,
    PaymentCreateSerializer,
)


class CollectViewSet(viewsets.ModelViewSet):
    """CRUD для сборов."""

    def get_queryset(self):
        return Collect.objects.prefetch_related("payments")

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return CollectReadSerializer
        return CollectWriteSerializer


class PaymentViewSet(viewsets.ModelViewSet):
    """Платежи в рамках сбора."""

    serializer_class = PaymentCreateSerializer

    def get_queryset(self):
        collect = get_object_or_404(Collect, pk=self.kwargs["collect_pk"])
        return collect.payments.all()

    def perform_create(self, serializer):
        collect = get_object_or_404(Collect, pk=self.kwargs["collect_pk"])
        serializer.save(payer=self.context["request"].user, collect=collect)
