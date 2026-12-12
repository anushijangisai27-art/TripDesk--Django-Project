from django.urls import path
from home import views

urlpatterns = [
    path("", views.index, name="home"),
    path("destinations/", views.index, name="destinations"),
    path("destinations/<slug:slug>/", views.destination_detail, name="destination_detail"),
    path("destinations/<slug:slug>/reviews/", views.submit_review, name="submit_review"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("services/", views.services, name="services"),
]