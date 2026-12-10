from django.urls import path

from . import views

app_name = "collection"
urlpatterns = [
    path("", views.index, name="index"),
    path("catalog/", views.search, name="search"),
    path("catalog/<int:igdb_id>/add/", views.add, name="add"),
    path("entries/<int:pk>/", views.detail, name="detail"),
    path("entries/<int:pk>/edit/", views.edit, name="edit"),
    path("entries/<int:pk>/delete/", views.delete, name="delete"),
    path("entries/<int:pk>/status/", views.update_status, name="status"),
]
