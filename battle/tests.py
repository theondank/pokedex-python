import json
import random

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from pokedex.models import Pokemon, PokemonType, Type, TypeEffectiveness
from teams.models import Team, TeamMember

from . import ai
from .engine import Battle, Fighter, damage, effectiveness, level_stats

CHART = {"water:fire": 2, "fire:water": 0.5, "electric:ground": 0, "fire:grass": 2, "grass:fire": 0.5}


class FixedRandom(random.Random):
    def random(self):
        return 0.99

    def uniform(self, a, b):
        return b


def fighter(name, types, move_type="normal", power=80, hp=100, speed=100):
    stats, _ = level_stats({"hp": hp, "attack": 100, "defense": 100, "sp_attack": 100, "sp_defense": 100, "speed": speed})
    return {
        "id": 1,
        "name": name,
        "types": types,
        "type_labels": types,
        "sprite": "",
        "sprite_back": "",
        "stats": stats,
        "max_hp": 160,
        "moves": [{"name": "Attaque", "type": move_type, "type_label": move_type, "power": power, "category": "special"}],
    }


def team(name, *fighters, controller="human"):
    return {"name": name, "controller": controller, "level": ai.STRATEGE, "fighters": list(fighters)}


class DamageTests(SimpleTestCase):
    def test_effectiveness_multiplies_both_types(self):
        self.assertEqual(effectiveness("water", ["fire", "grass"], CHART), 2)
        self.assertEqual(effectiveness("electric", ["ground", "fire"], CHART), 0)
        self.assertEqual(effectiveness("normal", ["fire"], CHART), 1)

    def test_super_effective_doubles_damage(self):
        rng = FixedRandom()
        attacker = Fighter(fighter("Eau", ["water"], "water"))
        neutral, _, _ = damage(attacker, Fighter(fighter("Normal", ["normal"])), attacker.moves[0], CHART, rng)
        double, multiplier, _ = damage(attacker, Fighter(fighter("Feu", ["fire"])), attacker.moves[0], CHART, rng)
        self.assertEqual(multiplier, 2)
        self.assertAlmostEqual(double / neutral, 2, delta=0.05)

    def test_immunity_deals_no_damage(self):
        attacker = Fighter(fighter("Électrik", ["electric"], "electric"))
        amount, multiplier, _ = damage(attacker, Fighter(fighter("Sol", ["ground"])), attacker.moves[0], CHART, FixedRandom())
        self.assertEqual((amount, multiplier), (0, 0))


class BattleTests(SimpleTestCase):
    def new_battle(self, power=80, opponent_hp=100):
        teams = [
            team("Joueur 1", fighter("Rapide", ["water"], "water", power=power, speed=120)),
            team("Joueur 2", fighter("Lent", ["fire"], hp=opponent_hp, speed=50), fighter("Relais", ["fire"], speed=50)),
        ]
        battle, _ = Battle.new(teams, CHART, FixedRandom())
        return battle

    def play(self, battle):
        battle.choose_action(0, {"type": "move", "index": 0})
        battle.choose_action(1, {"type": "move", "index": 0})
        return battle.play_turn()

    def test_fastest_attacks_first(self):
        events = self.play(self.new_battle())
        moves = [e for e in events if e["kind"] == "move"]
        self.assertEqual(moves[0]["text"], "Rapide utilise Attaque !")
        self.assertIn("C'est super efficace !", [e.get("text") for e in events])

    def test_ko_asks_for_replacement_and_skips_attack(self):
        battle = self.new_battle(power=250, opponent_hp=10)
        events = self.play(battle)
        self.assertEqual([e["kind"] for e in events if e["kind"] in ("move", "faint")], ["move", "faint"])
        self.assertEqual(battle.phase, "replace")
        self.assertEqual(battle.waiting_for(), 1)
        battle.replace(1, 1)
        self.assertEqual(battle.phase, "choice")
        self.assertEqual(battle.active(1).name, "Relais")

    def test_battle_ends_when_a_team_has_no_pokemon_left(self):
        battle = self.new_battle(power=250, opponent_hp=10)
        self.play(battle)
        battle.replace(1, 1)
        events = self.play(battle)
        self.assertTrue(battle.is_over())
        self.assertEqual(battle.winner()["name"], "Joueur 1")
        self.assertEqual(events[-1]["kind"], "end")

    def test_invalid_action_is_refused(self):
        battle = self.new_battle()
        with self.assertRaises(ValueError):
            battle.choose_action(0, {"type": "switch", "index": 0})
        with self.assertRaises(ValueError):
            battle.play_turn()

    def test_state_survives_a_json_round_trip(self):
        battle = self.new_battle()
        self.play(battle)
        restored = Battle.from_dict(json.loads(json.dumps(battle.to_dict())), CHART)
        self.assertEqual(restored.to_dict(), battle.to_dict())


class AiTests(SimpleTestCase):
    def test_strategist_picks_the_best_multiplier(self):
        player = fighter("Feu", ["fire"])
        computer = fighter("Eau", ["water"])
        computer["moves"] = [
            {"name": "Charge", "type": "normal", "type_label": "", "power": 80, "category": "physical"},
            {"name": "Surf", "type": "water", "type_label": "", "power": 80, "category": "special"},
        ]
        battle, _ = Battle.new([team("J1", player), team("IA", computer, controller="ai")], CHART)
        self.assertEqual(ai.choose_action(battle, 1, ai.STRATEGE), {"type": "move", "index": 1})


class LancerUnCombatTests(TestCase):
    """FIGHT-3 : choisir une équipe enregistrée ou un tirage au hasard."""

    @classmethod
    def setUpTestData(cls):
        feu = Type.objects.create(id=10, nom="fire", nom_fr="Feu")
        eau = Type.objects.create(id=11, nom="water", nom_fr="Eau")
        TypeEffectiveness.objects.create(attacking_type=eau, defending_type=feu, multiplier=2)
        for numero in range(1, 13):
            pokemon = Pokemon.objects.create(
                id=numero, nom=f"poke{numero}", nom_fr=f"Poké{numero}", taille=1, poids=10,
                hp=60, attack=60, defense=60, sp_attack=60, sp_defense=60, speed=50 + numero,
                sprite="https://example.com/s.png",
            )
            PokemonType.objects.create(pokemon=pokemon, type=feu if numero % 2 else eau, slot=1)
        cls.complete = Team.objects.create(nom="Complète")
        for position, numero in enumerate(range(1, 6), start=1):
            TeamMember.objects.create(team=cls.complete, pokemon_id=numero, position=position)
        cls.incomplete = Team.objects.create(nom="Incomplète")
        TeamMember.objects.create(team=cls.incomplete, pokemon_id=6, position=1)

    def setUp(self):
        self.url = reverse("battle:selection")

    def test_la_page_liste_les_equipes_et_grise_les_incompletes(self):
        reponse = self.client.get(self.url)
        self.assertContains(reponse, f'<option value="{self.complete.pk}">Complète</option>', html=True)
        self.assertContains(reponse, "Incomplète (1/5, incomplète)")
        self.assertContains(reponse, f'value="{self.incomplete.pk}" disabled')

    def test_choisir_une_equipe_complete(self):
        self.client.get(self.url)
        self.client.post(self.url, {"equipe_j1": self.complete.pk, "choisir": "j1"})
        setup = self.client.session["combat_preparation"]
        self.assertEqual(setup["j1"], [1, 2, 3, 4, 5])
        self.assertEqual(setup["source_j1"], self.complete.pk)

    def test_equipe_incomplete_refusee(self):
        self.client.get(self.url)
        self.client.post(self.url, {"equipe_j1": self.incomplete.pk, "choisir": "j1"})
        self.assertIsNone(self.client.session["combat_preparation"]["source_j1"])

    def test_meme_equipe_des_deux_cotes_jusqu_a_l_arene(self):
        self.client.get(self.url)
        reponse = self.client.post(self.url, {
            "mode": "duo", "equipe_j1": self.complete.pk, "equipe_j2": self.complete.pk, "lancer": "1",
        })
        self.assertRedirects(reponse, reverse("battle:arene"))
        combat = self.client.session["combat"]["battle"]
        self.assertEqual(json.dumps(combat, ensure_ascii=False).count('"Poké1"'), 2)

    def test_equipe_supprimee_repasse_au_hasard(self):
        self.client.get(self.url)
        self.client.post(self.url, {"equipe_j1": self.complete.pk, "choisir": "j1"})
        self.complete.membres.filter(position=5).delete()
        self.client.get(self.url)
        setup = self.client.session["combat_preparation"]
        self.assertIsNone(setup["source_j1"])
        self.assertEqual(len(setup["j1"]), 5)
