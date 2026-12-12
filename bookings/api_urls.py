from rest_framework.routers import DefaultRouter

from .api_views import BookingViewSet

router = DefaultRouter()
router.register("", BookingViewSet, basename="booking")

urlpatterns = router.urls
