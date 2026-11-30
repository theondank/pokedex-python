import math

from django.core.paginator import Paginator
from django.db.models import Avg, Case, Count, F, Max, Prefetch, Q, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import Pokemon, PokemonAbility, PokemonType, Type, TypeEffectiveness

SUGGESTIONS_MAX = 8
POKEMONS_PAR_PAGE = 24
PALIERS_SENSIBILITE = {
    "faiblesses": [(4, "×4"), (2, "×2")],
    "resistances": [(0.5, "×½"), (0.25, "×¼")],
    "immunites": [(0, "×0")],
}

STATS = [
    ("hp", "PV"),
    ("attack", "Attaque"),
    ("defense", "Défense"),
    ("sp_attack", "Atq. Spé."),
    ("sp_defense", "Déf. Spé."),
    ("speed", "Vitesse"),
]

ORDRES_TRI = {
    "id": ("id", "Numéro (croissant)"),
    "-id": ("-id", "Numéro (décroissant)"),
    "nom_fr": ("nom_fr", "Nom (A → Z)"),
    "-nom_fr": ("-nom_fr", "Nom (Z → A)"),
    "-total": ("-total_stats", "Stat totale (plus fort)"),
    "total": ("total_stats", "Stat totale (moins fort)"),
}

REGIONS = {1: "Kanto", 2: "Johto"}
TAILLE_HUMAIN = 1.70

REPERES_POIDS = [
    (1, "Plus léger qu'une bouteille d'eau d'un litre"),
    (8, "Environ le poids d'un chat domestique"),
    (25, "Environ le poids d'un enfant de 4 ans"),
    (55, "Environ le poids d'un enfant de 12 ans"),
    (120, "Environ le poids d'un adulte"),
    (350, "Environ le poids d'un piano droit"),
]
REPERE_POIDS_MAX = "Plus lourd qu'un piano droit"


def expression_stat_totale():
    somme = F(STATS[0][0])
    for champ, _ in STATS[1:]:
        somme = somme + F(champ)
    return somme


def prefetch_types():
    return Prefetch(
        "pokemontype_set",
        queryset=PokemonType.objects.select_related("type").order_by("slot"),
        to_attr="types_ordonnes",
    )


def statistiques(pokemon):
    agregats = Pokemon.objects.aggregate(
        nb=Count("id"),
        **{f"moy_{champ}": Avg(champ) for champ, _ in STATS},
        **{f"max_{champ}": Max(champ) for champ, _ in STATS},
        **{
            f"sous_{champ}": Count("id", filter=Q(**{f"{champ}__lt": getattr(pokemon, champ)}))
            for champ, _ in STATS
        },
    )
    nb = agregats["nb"] or 1
    stats = []
    for champ, libelle in STATS:
        valeur = getattr(pokemon, champ)
        moyenne = agregats[f"moy_{champ}"] or 0
        maximum = agregats[f"max_{champ}"] or 1
        stats.append({
            "libelle": libelle,
            "valeur": valeur,
            "maximum": maximum,
            "pourcentage": round(valeur * 100 / maximum),
            "moyenne": round(moyenne),
            "pourcentage_moyenne": round(moyenne * 100 / maximum),
            "depasse": round(agregats[f"sous_{champ}"] * 100 / nb),
            "plus_faible": agregats[f"sous_{champ}"] == 0,
        })
    return stats, nb


def rang_total(total, nb):
    plus_faibles = Pokemon.objects.annotate(
        total_stats=expression_stat_totale()
    ).filter(total_stats__lt=total).count()
    return round(plus_faibles * 100 / nb), plus_faibles == 0


def gabarit(pokemon):
    hauteur_max = max(pokemon.taille, TAILLE_HUMAIN)
    if hauteur_max <= 4:
        pas = 0.5
    elif hauteur_max <= 8:
        pas = 1
    else:
        pas = 2
    plafond = math.ceil(hauteur_max / pas) * pas
    graduations = []
    nb_pas = round(plafond / pas)
    for i in range(nb_pas + 1):
        metres = i * pas
        graduations.append({
            "position": round(metres * 100 / plafond, 2),
            "libelle": f"{metres:g}".replace(".", ","),
        })
    poids_repere = next((texte for maxi, texte in REPERES_POIDS if pokemon.poids <= maxi), REPERE_POIDS_MAX)
    return {
        "hauteur_pokemon": round(pokemon.taille * 100 / plafond, 2),
        "hauteur_humain": round(TAILLE_HUMAIN * 100 / plafond, 2),
        "graduations": graduations,
        "poids_repere": poids_repere,
    }


def filtre_recherche(q):
    filtre = Q(nom_fr__icontains=q) | Q(nom__icontains=q)
    if q.isdecimal():
        filtre |= Q(id=int(q))
    return filtre


def liste(request):
    q = request.GET.get("q", "").strip()
    type_actif = request.GET.get("type", "").strip().lower()
    ordre_actif = request.GET.get("order", "id").strip()

    if ordre_actif not in ORDRES_TRI:
        ordre_actif = "id"

    pokemons = Pokemon.objects.annotate(
        total_stats=expression_stat_totale()
    ).prefetch_related(prefetch_types())

    if q:
        pokemons = pokemons.filter(filtre_recherche(q))

    if type_actif:
        pokemons = pokemons.filter(types__nom__iexact=type_actif).distinct()

    champ_tri = ORDRES_TRI[ordre_actif][0]
    pokemons = pokemons.order_by(champ_tri, "id")

    page = Paginator(pokemons, POKEMONS_PAR_PAGE).get_page(request.GET.get("page"))
    if q and not type_actif and page.paginator.count == 1:
        return redirect("pokedex:fiche", pokemon_id=page.object_list[0].id)

    types = Type.objects.exclude(nom="stellar").order_by("nom_fr")
    options_tri = [{"valeur": cle, "libelle": libelle} for cle, (_, libelle) in ORDRES_TRI.items()]

    return render(request, "pokedex/liste.html", {
        "page": page,
        "q": q,
        "types": types,
        "type_actif": type_actif,
        "ordre_actif": ordre_actif,
        "options_tri": options_tri,
    })


def artwork_shiny(pokemon):
    if pokemon.artwork:
        return pokemon.artwork.replace("/official-artwork/", "/official-artwork/shiny/")
    return pokemon.sprite_shiny


def fiche(request, pokemon_id):
    pokemon = get_object_or_404(
        Pokemon.objects.prefetch_related(
            prefetch_types(),
            Prefetch(
                "pokemonability_set",
                queryset=PokemonAbility.objects.select_related("ability").order_by("is_hidden"),
                to_attr="talents",
            ),
        ),
        pk=pokemon_id,
    )
    precedent = Pokemon.objects.filter(id__lt=pokemon.id).order_by("-id").only("id", "nom_fr").first()
    suivant = Pokemon.objects.filter(id__gt=pokemon.id).order_by("id").only("id", "nom_fr").first()
    stats, nb_pokemons = statistiques(pokemon)
    total = sum(stat["valeur"] for stat in stats)
    total_depasse, total_plus_faible = rang_total(total, nb_pokemons)
    return render(request, "pokedex/fiche.html", {
        "pokemon": pokemon,
        "stats": stats,
        "total": total,
        "total_depasse": total_depasse,
        "total_plus_faible": total_plus_faible,
        "point_fort": max(stats, key=lambda stat: stat["valeur"]),
        "region": REGIONS.get(pokemon.generation, ""),
        "gabarit": gabarit(pokemon),
        "taille_humain": TAILLE_HUMAIN,
        "precedent": precedent,
        "suivant": suivant,
        "artwork_shiny": artwork_shiny(pokemon),
        "sensibilites": sensibilites(pokemon),
    })


def recherche_classee(q):
    """Pokémon correspondant à q : nom exact d'abord, puis début du nom, puis le reste."""
    return (
        Pokemon.objects.filter(filtre_recherche(q))
        .annotate(rang=Case(
            When(nom_fr__iexact=q, then=0),
            When(nom_fr__istartswith=q, then=1),
            default=2,
        ))
        .order_by("rang", "id")
    )


def recherche_api(request):
    q = request.GET.get("q", "").strip()
    if not q:
        return JsonResponse({"resultats": []})
    pokemons = recherche_classee(q).only("id", "nom_fr", "nom", "sprite")[:SUGGESTIONS_MAX]
    resultats = [
        {
            "id": pokemon.id,
            "nom_fr": pokemon.nom_fr,
            "nom": pokemon.nom,
            "sprite": pokemon.sprite,
            "url": reverse("pokedex:fiche", args=[pokemon.id]),
        }
        for pokemon in pokemons
    ]
    return JsonResponse({"resultats": resultats})


def sensibilites(pokemon):
    types_defense = [pt.type for pt in pokemon.types_ordonnes]
    relations = TypeEffectiveness.objects.filter(
        defending_type__in=types_defense
    ).select_related("attacking_type")

    produits = {}
    attaquants = {}
    for relation in relations:
        attaquant = relation.attacking_type
        produits[attaquant.id] = produits.get(attaquant.id, 1) * relation.multiplier
        attaquants[attaquant.id] = attaquant

    resultat = {}
    for nature, paliers in PALIERS_SENSIBILITE.items():
        resultat[nature] = []
        for valeur, libelle in paliers:
            types = [attaquants[i] for i, produit in produits.items() if produit == valeur]
            if types:
                resultat[nature].append((libelle, sorted(types, key=lambda t: t.nom_fr)))
    return resultat
