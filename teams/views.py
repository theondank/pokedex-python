from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from pokedex.models import Pokemon, PokemonType
from pokedex.views import POKEMONS_PAR_PAGE, prefetch_types, recherche_classee

from .forms import TeamForm
from .models import TAILLE_EQUIPE, Team, TeamMember

EDITEUR = "teams:editer"


def equipes_avec_membres():
    """Équipes + membres + Pokémon + types ordonnés, en 4 requêtes."""
    membres = TeamMember.objects.select_related("pokemon").prefetch_related(
        Prefetch(
            "pokemon__pokemontype_set",
            queryset=PokemonType.objects.select_related("type").order_by("slot"),
            to_attr="types_ordonnes",
        )
    )
    return Team.objects.prefetch_related(Prefetch("membres", queryset=membres))


def page_suivante(request, equipe):
    suivante = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(suivante, allowed_hosts={request.get_host()}):
        return suivante
    return reverse(EDITEUR, args=[equipe.pk])


# ---------- TEAM-4 : liste ----------
def liste(request):
    return render(request, "teams/liste.html", {
        "equipes": equipes_avec_membres(),
        "taille_equipe": TAILLE_EQUIPE,
    })


# ---------- TEAM-2 : créer, renommer, supprimer ----------
def creer(request):
    form = TeamForm(request.POST or None)
    if form.is_valid():
        equipe = form.save()
        messages.success(request, f"Équipe « {equipe.nom} » créée. Ajoute-lui des Pokémon.")
        return redirect(EDITEUR, pk=equipe.pk)
    return render(request, "teams/formulaire.html", {"form": form, "equipe": None})


def renommer(request, pk):
    equipe = get_object_or_404(Team, pk=pk)
    form = TeamForm(request.POST or None, instance=equipe)
    if form.is_valid():
        form.save()
        messages.success(request, f"Équipe renommée en « {equipe.nom} ».")
        return redirect(EDITEUR, pk=equipe.pk)
    return render(request, "teams/formulaire.html", {"form": form, "equipe": equipe})


def supprimer(request, pk):
    equipe = get_object_or_404(equipes_avec_membres(), pk=pk)
    if request.method == "POST":
        nom = equipe.nom
        equipe.delete()
        messages.success(request, f"Équipe « {nom} » supprimée.")
        return redirect("teams:liste")
    return render(request, "teams/supprimer.html", {"equipe": equipe})


# ---------- TEAM-3 : éditeur, ajout, retrait ----------
def editer(request, pk):
    """Liste de tous les Pokémon par défaut, filtrée par la recherche (live avec editeur.js)."""
    equipe = get_object_or_404(equipes_avec_membres(), pk=pk)
    q = request.GET.get("q", "").strip()
    pokemons = recherche_classee(q) if q else Pokemon.objects.order_by("id")
    page = Paginator(pokemons.prefetch_related(prefetch_types()), POKEMONS_PAR_PAGE).get_page(
        request.GET.get("page")
    )

    # Paramètres sans « fragment » : pour la pagination et le retour après un ajout
    params = request.GET.copy()
    params.pop("fragment", None)
    retour = request.path + (f"?{params.urlencode()}" if params else "")

    deja = set(equipe.pokemon_ids())
    contexte = {
        "equipe": equipe,
        "q": q,
        "page": page,
        "params": params,
        "retour": retour,
        "resultats": [(p, p.id in deja) for p in page.object_list],
        "taille_equipe": TAILLE_EQUIPE,
    }
    if request.GET.get("fragment"):
        return render(request, "teams/includes/resultats.html", contexte)
    return render(request, "teams/editer.html", contexte)


@require_POST
def ajouter(request):
    """Utilisée par l'éditeur et par la fiche Pokémon."""
    equipe = get_object_or_404(Team, pk=request.POST.get("team") or 0)
    suivante = page_suivante(request, equipe)
    pokemon = Pokemon.objects.filter(pk=request.POST.get("pokemon") or 0).first()
    if pokemon is None:
        messages.error(request, "Pokémon introuvable.")
        return redirect(suivante)
    try:
        equipe.ajouter(pokemon)
        messages.success(request, f"{pokemon.nom_fr} ajouté à « {equipe.nom} ».")
    except ValidationError as erreur:
        messages.error(request, erreur.messages[0])
    return redirect(suivante)


@require_POST
def retirer(request, pk):
    membre = get_object_or_404(TeamMember.objects.select_related("pokemon", "team"), pk=pk)
    membre.delete()
    messages.info(request, f"{membre.pokemon.nom_fr} retiré de « {membre.team.nom} ».")
    return redirect(EDITEUR, pk=membre.team_id)


# ---------- TEAM-5 : équipe aléatoire ----------
@require_POST
def aleatoire(request):
    try:
        equipe = Team.aleatoire()
        messages.success(request, f"« {equipe.nom} » générée.")
    except ValidationError as erreur:
        messages.error(request, erreur.messages[0])
    return redirect("teams:liste")
