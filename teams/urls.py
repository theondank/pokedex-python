from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("equipes/", views.liste, name="liste"),
    path("equipes/nouvelle/", views.creer, name="creer"),
    path("equipes/aleatoire/", views.aleatoire, name="aleatoire"),
    path("equipes/ajouter/", views.ajouter, name="ajouter"),
    path("equipes/<int:pk>/", views.editer, name="editer"),
    path("equipes/<int:pk>/renommer/", views.renommer, name="renommer"),
    path("equipes/<int:pk>/supprimer/", views.supprimer, name="supprimer"),
    path("equipes/membres/<int:pk>/retirer/", views.retirer, name="retirer"),
]
