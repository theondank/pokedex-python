from django.shortcuts import render
from django.core.paginator import Paginator
from django.db.models import Prefetch

from .models import Pokemon, PokemonType

POKEMONS_PAR_PAGE = 24


def liste(request):
    pokemons = Pokemon.objects.order_by("id").prefetch_related(
        Prefetch(
            "pokemontype_set",
            queryset=PokemonType.objects.select_related("type").order_by("slot"),
            to_attr="types_ordonnes",
        )
    )
    page = Paginator(pokemons, POKEMONS_PAR_PAGE).get_page(request.GET.get("page"))
    return render(request, "pokedex/liste.html", {"page": page})
