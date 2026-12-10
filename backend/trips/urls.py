from django.urls import path

from . import views


urlpatterns = [
    path("health/", views.health_check, name="health-check"),
    path("cities/", views.city_search, name="city-search"),
    path("routes/", views.route_search, name="route-search"),
    path("trip/", views.trip, name="trip"),
]