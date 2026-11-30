import random

from django.db.models import Prefetch

from pokedex.models import Pokemon, PokemonType, Type, TypeEffectiveness

from .engine import category, level_stats

TEAM_SIZE = 5
MAX_MOVES = 4
MIN_MOVES = 2
MIN_POWER = 30
STRONG_TOTAL = 450
BASE_STATS = ("hp", "attack", "defense", "sp_attack", "sp_defense", "speed")

TYPE_MOVES = {
    "normal": (("Charge", 40), ("Plaquage", 85)),
    "fire": (("Flammèche", 40), ("Lance-Flammes", 90)),
    "water": (("Pistolet à O", 40), ("Surf", 90)),
    "grass": (("Fouet Lianes", 45), ("Éco-Sphère", 90)),
    "electric": (("Éclair", 40), ("Tonnerre", 90)),
    "ice": (("Poudreuse", 40), ("Laser Glace", 90)),
    "fighting": (("Poing Karaté", 50), ("Aurasphère", 80)),
    "poison": (("Acide", 40), ("Bombe Beurk", 90)),
    "ground": (("Tir de Boue", 55), ("Séisme", 100)),
    "flying": (("Tornade", 40), ("Bec Vrille", 80)),
    "psychic": (("Choc Mental", 50), ("Psyko", 90)),
    "bug": (("Piqûre", 60), ("Plaie Croix", 80)),
    "rock": (("Jet-Pierres", 50), ("Éboulement", 75)),
    "ghost": (("Ombre Portée", 40), ("Ball’Ombre", 80)),
    "dragon": (("Draco-Souffle", 60), ("Draco-Choc", 85)),
    "dark": (("Morsure", 60), ("Mâchouille", 80)),
    "steel": (("Griffe Acier", 50), ("Tête de Fer", 80)),
    "fairy": (("Vent Féérique", 40), ("Pouvoir Lunaire", 95)),
}


def type_chart():
    rows = TypeEffectiveness.objects.values_list("attacking_type__nom", "defending_type__nom", "multiplier")
    return {f"{attacking}:{defending}": multiplier for attacking, defending, multiplier in rows}


def type_labels():
    return dict(Type.objects.values_list("nom", "nom_fr"))


def random_team_ids(exclude=()):
    ids = list(Pokemon.objects.exclude(id__in=exclude).values_list("id", flat=True))
    return random.sample(ids, TEAM_SIZE)


def load_team(ids):
    pokemons = Pokemon.objects.filter(id__in=ids).prefetch_related(
        Prefetch(
            "pokemontype_set",
            queryset=PokemonType.objects.select_related("type").order_by("slot"),
            to_attr="types_ordonnes",
        ),
        "moves__type",
    )
    by_id = {pokemon.id: pokemon for pokemon in pokemons}
    return [by_id[i] for i in ids if i in by_id]


def make_move(name, move_type, power, labels):
    return {
        "name": name,
        "type": move_type,
        "type_label": labels.get(move_type, move_type),
        "power": power,
        "category": category(move_type),
    }


def type_move(move_type, tier, labels):
    name, power = TYPE_MOVES[move_type][tier]
    return make_move(name, move_type, power, labels)


def add_move(chosen, move):
    if len(chosen) < MAX_MOVES and all(m["name"] != move["name"] for m in chosen):
        chosen.append(move)


def pick_moves(pokemon, types, labels):
    tier = 1 if sum(getattr(pokemon, stat) for stat in BASE_STATS) >= STRONG_TOTAL else 0
    types = [t for t in types if t in TYPE_MOVES]
    known = [
        make_move(move.nom_fr, move.type.nom, move.puissance, labels)
        for move in pokemon.moves.all()
        if move.puissance and move.puissance >= MIN_POWER and move.type
    ]
    chosen = []
    for move_type in types:
        same_type = [m for m in known if m["type"] == move_type] + [type_move(move_type, tier, labels)]
        add_move(chosen, max(same_type, key=lambda m: m["power"]))

    rest = [m for m in known if m not in chosen]
    while rest and len(chosen) < MAX_MOVES:
        covered = {m["type"] for m in chosen}
        best = min(rest, key=lambda m, covered=covered: (m["type"] in covered, -m["power"]))
        rest.remove(best)
        add_move(chosen, best)

    fallbacks = [type_move(t, 1 - tier, labels) for t in types] + [type_move("normal", 0, labels)]
    for move in fallbacks:
        if len(chosen) < MIN_MOVES:
            add_move(chosen, move)
    return chosen


def fighter_data(pokemon, labels):
    types = [pt.type.nom for pt in pokemon.types_ordonnes]
    stats, max_hp = level_stats({stat: getattr(pokemon, stat) for stat in BASE_STATS})
    return {
        "id": pokemon.id,
        "name": pokemon.nom_fr,
        "types": types,
        "type_labels": [labels.get(t, t) for t in types],
        "sprite": pokemon.sprite,
        "sprite_back": pokemon.sprite.replace("/sprites/pokemon/", "/sprites/pokemon/back/"),
        "stats": stats,
        "max_hp": max_hp,
        "moves": pick_moves(pokemon, types, labels),
    }


def build_team(ids):
    labels = type_labels()
    return [fighter_data(pokemon, labels) for pokemon in load_team(ids)]


def preview_team(ids):
    labels = type_labels()
    return [
        {
            "id": pokemon.id,
            "name": pokemon.nom_fr,
            "sprite": pokemon.sprite,
            "types": [{"slug": pt.type.nom, "label": labels.get(pt.type.nom)} for pt in pokemon.types_ordonnes],
        }
        for pokemon in load_team(ids)
    ]
