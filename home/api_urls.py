from rest_framework.routers import DefaultRouter

from .api_views import DestinationViewSet, EnquiryViewSet

router = DefaultRouter()
router.register("destinations", DestinationViewSet)
router.register("enquiries", EnquiryViewSet)

urlpatterns = router.urls
