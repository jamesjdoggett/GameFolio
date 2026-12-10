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
    path("entries/<int:pk>/cover/", views.cover_image, name="cover_image"),
    path("entries/<int:pk>/cover/edit/", views.cover_edit, name="cover_edit"),
    path("entries/<int:pk>/cover/remove/", views.cover_remove, name="cover_remove"),
    path("wishlist/", views.wishlist, name="wishlist"),
    path("wishlist/games/<int:igdb_id>/add/", views.wishlist_add, name="wishlist_add"),
    path("wishlist/<int:pk>/remove/", views.wishlist_remove, name="wishlist_remove"),
    path("wishlist/<int:pk>/move/", views.wishlist_move, name="wishlist_move"),
    path("sharing/", views.sharing, name="sharing"),
    path("sharing/enable/", views.sharing_enable, name="sharing_enable"),
    path("sharing/disable/", views.sharing_disable, name="sharing_disable"),
    path("share/<slug:token>/", views.shared_collection, name="shared"),
]
