from django.urls import path

from . import views

app_name = "collection"
urlpatterns = [
    path("", views.index, name="index"),
    path("catalog/", views.search, name="search"),
    path("catalog/<int:igdb_id>/add/", views.add, name="add"),
]
