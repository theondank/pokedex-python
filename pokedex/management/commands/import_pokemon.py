import time
import requests
from django.core.management.base import BaseCommand
from pokedex.models import Type, Ability, Move, Pokemon, PokemonType, PokemonAbility

# Palette officielle alignée sur pokedex/static/pokedex/css/types.css (--type-main)
TYPE_COLORS = {
    "normal": "#a4624a",
    "fire": "#de0000",
    "water": "#224a6d",
    "electric": "#f6ac29",
    "grass": "#73ac31",
    "ice": "#41a4e6",
    "fighting": "#9c6a6a",
    "poison": "#62416a",
    "ground": "#4a3910",
    "flying": "#cd6ab4",
    "psychic": "#6a319c",
    "bug": "#6ad531",
    "rock": "#8b7341",
    "ghost": "#5a4a9c",
    "dragon": "#7383d5",
    "dark": "#29314a",
    "steel": "#7b94a4",
    "fairy": "#ee6a7b",
}


def get_french_name(names_list, fallback):
    for entry in names_list:
        if entry["language"]["name"] == "fr":
            return entry["name"]
    return fallback.replace("-", " ").capitalize()


class Command(BaseCommand):
    help = "Importe les Pokémon depuis PokéAPI (251 par défaut)"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = requests.Session()
        self.moves_cache = {}
        self.abilities_cache = {}

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=251,
            help="Nombre de Pokémon à importer (défaut: 251)",
        )

    def fetch_json(self, url, retries=3, timeout=10):
        """Effectue un GET avec timeout et retry simple en cas d'erreur réseau."""
        for attempt in range(1, retries + 1):
            try:
                response = self.session.get(url, timeout=timeout)
                if response.status_code == 200:
                    return response.json()
                self.stdout.write(
                    self.style.WARNING(f"HTTP {response.status_code} sur {url} (essai {attempt}/{retries})")
                )
            except requests.RequestException as exc:
                self.stdout.write(
                    self.style.WARNING(f"Erreur réseau sur {url} (essai {attempt}/{retries}) : {exc}")
                )
            if attempt < retries:
                time.sleep(1)
        return None

    def handle(self, *args, **options):
        start_time = time.time()
        limit = options["limit"]

        self.stdout.write("1/2 - Importation des 18 types...")
        self.import_types()

        self.stdout.write(f"2/2 - Importation des {limit} premiers Pokémon...")
        for poke_id in range(1, limit + 1):
            self.import_pokemon(poke_id, limit)

        elapsed = round(time.time() - start_time, 1)
        self.stdout.write(self.style.SUCCESS(f"Importation terminée avec succès en {elapsed}s !"))

    def import_types(self):
        # Supprime tout type hors des 18 officiels (ex: stellar / #19)
        Type.objects.filter(id__gt=18).delete()

        # Importe strictement les 18 types officiels (IDs 1 à 18)
        for t_id in range(1, 19):
            type_data = self.fetch_json(f"https://pokeapi.co/api/v2/type/{t_id}/")
            if not type_data:
                continue
            nom = type_data["name"]
            nom_fr = get_french_name(type_data["names"], nom)
            couleur = TYPE_COLORS.get(nom, "#FFFFFF")

            Type.objects.update_or_create(
                id=t_id,
                defaults={"nom": nom, "nom_fr": nom_fr, "couleur": couleur},
            )

    def import_pokemon(self, poke_id, total):
        poke_data = self.fetch_json(f"https://pokeapi.co/api/v2/pokemon/{poke_id}/")
        species_data = self.fetch_json(f"https://pokeapi.co/api/v2/pokemon-species/{poke_id}/")

        if not poke_data or not species_data:
            self.stdout.write(self.style.ERROR(f"[{poke_id}/{total}] Échec de récupération pour #{poke_id}"))
            return

        stats = {s["stat"]["name"]: s["base_stat"] for s in poke_data["stats"]}
        nom = poke_data["name"]
        nom_fr = get_french_name(species_data["names"], nom)

        description_fr = ""
        for entry in species_data["flavor_text_entries"]:
            if entry["language"]["name"] == "fr":
                description_fr = entry["flavor_text"].replace("\n", " ").replace("\f", " ")
                break

        # Extraction fiable de la génération depuis l'URL (ex: ".../generation/2/" -> 2)
        gen_url = species_data.get("generation", {}).get("url", "")
        generation = int(gen_url.rstrip("/").split("/")[-1]) if gen_url else 1

        sprites = poke_data["sprites"]
        artwork = sprites.get("other", {}).get("official-artwork", {}).get("front_default")

        pokemon, _ = Pokemon.objects.update_or_create(
            id=poke_id,
            defaults={
                "nom": nom,
                "nom_fr": nom_fr,
                "taille": poke_data["height"] / 10,
                "poids": poke_data["weight"] / 10,
                "hp": stats.get("hp", 0),
                "attack": stats.get("attack", 0),
                "defense": stats.get("defense", 0),
                "sp_attack": stats.get("special-attack", 0),
                "sp_defense": stats.get("special-defense", 0),
                "speed": stats.get("speed", 0),
                "sprite": sprites.get("front_default") or "",
                "sprite_shiny": sprites.get("front_shiny"),
                "artwork": artwork,
                "description_fr": description_fr,
                "generation": generation,
            },
        )

        # Types (slot 1 / slot 2)
        PokemonType.objects.filter(pokemon=pokemon).delete()
        for t_info in poke_data["types"]:
            type_obj = Type.objects.filter(nom=t_info["type"]["name"]).first()
            if type_obj:
                PokemonType.objects.create(pokemon=pokemon, type=type_obj, slot=t_info["slot"])

        # Talents (Abilities) avec cache
        PokemonAbility.objects.filter(pokemon=pokemon).delete()
        for a_info in poke_data["abilities"]:
            a_nom = a_info["ability"]["name"]
            if a_nom not in self.abilities_cache:
                a_data = self.fetch_json(a_info["ability"]["url"])
                a_fr = get_french_name(a_data["names"], a_nom) if a_data else a_nom.capitalize()
                ability_obj, _ = Ability.objects.update_or_create(
                    nom=a_nom, defaults={"nom_fr": a_fr}
                )
                self.abilities_cache[a_nom] = ability_obj
            PokemonAbility.objects.create(
                pokemon=pokemon,
                ability=self.abilities_cache[a_nom],
                is_hidden=a_info["is_hidden"],
            )

        # 4 attaques max par Pokémon avec cache
        pokemon.moves.clear()
        for m_info in poke_data["moves"][:4]:
            m_nom = m_info["move"]["name"]
            if m_nom not in self.moves_cache:
                move_obj = Move.objects.filter(nom=m_nom).first()
                if not move_obj:
                    m_data = self.fetch_json(m_info["move"]["url"])
                    if m_data:
                        m_fr = get_french_name(m_data["names"], m_nom)
                        m_type = Type.objects.filter(nom=m_data["type"]["name"]).first()
                        move_obj, _ = Move.objects.update_or_create(
                            nom=m_nom,
                            defaults={
                                "nom_fr": m_fr,
                                "puissance": m_data["power"],
                                "type": m_type,
                            },
                        )
                self.moves_cache[m_nom] = move_obj
            if self.moves_cache[m_nom]:
                pokemon.moves.add(self.moves_cache[m_nom])

        self.stdout.write(f"[{poke_id}/{total}] #{poke_id:03d} {nom_fr} importé")