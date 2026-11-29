from django.urls import path

from . import views

app_name = "pokedex"

urlpatterns = [
    path("", views.liste, name="liste"),
    path("pokemon/<int:pokemon_id>/", views.fiche, name="fiche"),
    path("api/search", views.recherche_api, name="recherche_api"),
    
]
