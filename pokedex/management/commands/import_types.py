import requests
from django.core.management.base import BaseCommand
from pokedex.models import Type, TypeEffectiveness

# Palette officielle du projet (alignée avec types.css)
TYPE_COLORS = {
    "normal": "#b7b7b7",
    "fire": "#de0000",
    "water": "#1650f2",
    "electric": "#f6c913",
    "grass": "#1da14b",
    "ice": "#268ce1",
    "fighting": "#e57600",
    "poison": "#703cc8",
    "ground": "#6e3e12",
    "flying": "#71a1ee",
    "psychic": "#f6416f",
    "bug": "#6d8c0f",
    "rock": "#aa986e",
    "ghost": "#4b2c4e",
    "dragon": "#5648cd",
    "dark": "#232325",
    "steel": "#45687a",
    "fairy": "#ee8de8",
}

EXCLUDED_TYPES = {"stellar", "unknown", "shadow"}


class Command(BaseCommand):
    help = "Importe les 18 types Pokémon avec leur nom FR et leurs relations de dégâts (DATA-3)"

    def handle(self, *args, **options):
        self.stdout.write("Récupération des 18 types depuis PokéAPI...")

        types_data = {}

        # 1. Import des 18 types officiels via /type/{id} (IDs 1 à 18)
        for type_id in range(1, 19):
            url = f"https://pokeapi.co/api/v2/type/{type_id}/"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()

            nom_en = data["name"]
            if nom_en in EXCLUDED_TYPES:
                continue

            # Récupération du nom français dans la liste `names`
            nom_fr = next(
                (entry["name"] for entry in data["names"] if entry["language"]["name"] == "fr"),
                nom_en.capitalize(),
            )

            couleur = TYPE_COLORS.get(nom_en, "#FFFFFF")

            type_obj, _ = Type.objects.update_or_create(
                id=type_id,
                defaults={
                    "nom": nom_en,
                    "nom_fr": nom_fr,
                    "couleur": couleur,
                },
            )
            types_data[nom_en] = (type_obj, data["damage_relations"])
            self.stdout.write(f"  ✓ Type #{type_id} : {nom_fr} ({nom_en})")

        # 2. Import des relations de dégâts (une fois que tous les 18 types existent en base)
        self.stdout.write("\nEnregistrement des relations de dégâts (TypeEffectiveness)...")
        TypeEffectiveness.objects.all().delete()

        relations_map = [
            ("double_damage_to", 2.0),
            ("half_damage_to", 0.5),
            ("no_damage_to", 0.0),
        ]

        count = 0
        for attacking_name, (attacking_obj, damage_relations) in types_data.items():
            for relation_key, multiplier in relations_map:
                for target in damage_relations.get(relation_key, []):
                    target_name = target["name"]
                    if target_name in types_data:
                        defending_obj = types_data[target_name][0]
                        TypeEffectiveness.objects.create(
                            attacking_type=attacking_obj,
                            defending_type=defending_obj,
                            multiplier=multiplier,
                        )
                        count += 1

        self.stdout.write(
            self.style.SUCCESS(f"\nImport terminé : {len(types_data)} types et {count} relations enregistrés !")
        )