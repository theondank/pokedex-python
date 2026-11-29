import random

import requests
from django.db import transaction

from .models import MAX_MEMBERS, Team

API_URL = "https://pokeapi.co/api/v2/pokemon"
MAX_POKEMON_ID = 151 # 151 = 1re génération ; 1025 pour toutes

class PokemonAPIError(Exception):
    """Pokémon introuvable ou API injoignable (message affichable tel quel)."""

def get_pokemon(id_or_name):
    """Renvoie un dict {id, name, sprite, types, total_stats} depuis PokeAPI."""
    key = str(id_or_name).strip().lower()
    if not key:
        raise PokemonAPIError("Indique un nom ou un numéro de Pokémon.")
    try:
        response = requests.get(f"{API_URL}/{key}", timeout=5)
    except requests.RequestException:
        raise PokemonAPIError("L'API Pokémon est injoignable, réessaie plus tard.")
    if response.status_code == 404:
        raise PokemonAPIError(f"Aucun Pokémon trouvé pour « {id_or_name} ».")
    response.raise_for_status()
    d = response.json()
    return {
        "id": d["id"],
        "name": d["name"],
        "sprite": d["sprites"]["front_default"] or "",
        "types": [t["type"]["name"] for t in d["types"]],
        "total_stats": sum(s["base_stat"] for s in d["stats"]),
    }

def create_random_team(name=None):
    """TEAM-5 : équipe de 5 Pokémon tirés au hasard, sans doublon.
    Réutilisable par l'IA dans la partie Fight."""
    ids = random.sample(range(1, MAX_POKEMON_ID + 1), MAX_MEMBERS)
    pokemons = [get_pokemon(pid) for pid in ids] # appels API AVANT d'écrire en base
    with transaction.atomic():
        team = Team.objects.create(name=name or f"Équipe aléatoire #{random.randint(100,
999)}")
        for data in pokemons:
            team.add_pokemon(data)
    return team