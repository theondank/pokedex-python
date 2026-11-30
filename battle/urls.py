from django.urls import path

from . import views

app_name = "battle"

urlpatterns = [
    path("combat/", views.selection, name="selection"),
    path("combat/arene/", views.arene, name="arene"),
    path("combat/action/", views.action, name="action"),
    path("combat/rejouer/", views.rejouer, name="rejouer"),
]
