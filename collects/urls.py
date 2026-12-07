from rest_framework.routers import DefaultRouter

from .views import CollectViewSet, PaymentViewSet


router = DefaultRouter()
router.register("collects", CollectViewSet, basename="collect")
router.register(
    "collects/(?P<collect_pk>[^/.]+)/payments",
    PaymentViewSet,
    basename="payment",
)

urlpatterns = router.urls
