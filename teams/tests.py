from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from pokedex.models import Pokemon, PokemonType, Type

from .models import TAILLE_EQUIPE, Team, TeamMember


def creer_pokemon(numero, type_obj):
    pokemon = Pokemon.objects.create(
        id=numero, nom=f"poke{numero}", nom_fr=f"Poké{numero}", taille=1, poids=10,
        hp=50, attack=50, defense=50, sp_attack=50, sp_defense=50, speed=50,
        sprite="https://example.com/s.png", artwork="https://example.com/a.png",
    )
    PokemonType.objects.create(pokemon=pokemon, type=type_obj, slot=1)
    return pokemon


class EquipeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        feu = Type.objects.create(id=10, nom="fire", nom_fr="Feu")
        cls.pokemons = [creer_pokemon(n, feu) for n in range(1, 8)]

    def setUp(self):
        self.equipe = Team.objects.create(nom="Kanto")

    def test_ajout_prend_la_premiere_case_libre(self):
        self.equipe.ajouter(self.pokemons[0])
        membre = self.equipe.ajouter(self.pokemons[1])
        self.assertEqual(membre.position, 2)

    def test_pas_de_doublon(self):
        self.equipe.ajouter(self.pokemons[0])
        with self.assertRaises(ValidationError):
            self.equipe.ajouter(self.pokemons[0])

    def test_pas_plus_de_cinq(self):
        for pokemon in self.pokemons[:TAILLE_EQUIPE]:
            self.equipe.ajouter(pokemon)
        with self.assertRaises(ValidationError):
            self.equipe.ajouter(self.pokemons[TAILLE_EQUIPE])

    def test_retrait_libere_la_case(self):
        for pokemon in self.pokemons[:3]:
            self.equipe.ajouter(pokemon)
        TeamMember.objects.get(team=self.equipe, position=2).delete()
        self.assertEqual(self.equipe.ajouter(self.pokemons[5]).position, 2)

    def test_equipe_aleatoire(self):
        equipe = Team.aleatoire()
        ids = equipe.pokemon_ids()
        self.assertEqual(len(ids), TAILLE_EQUIPE)
        self.assertEqual(len(set(ids)), TAILLE_EQUIPE)

    def test_pages(self):
        self.equipe.ajouter(self.pokemons[0])
        for url in (
            reverse("teams:liste"),
            reverse("teams:creer"),
            reverse("teams:editer", args=[self.equipe.pk]) + "?q=Poké",
            reverse("teams:renommer", args=[self.equipe.pk]),
            reverse("teams:supprimer", args=[self.equipe.pk]),
            reverse("pokedex:fiche", args=[1]),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_creer_puis_ajouter_depuis_la_fiche(self):
        reponse = self.client.post(reverse("teams:creer"), {"nom": "  Johto  "})
        equipe = Team.objects.get(nom="Johto")
        self.assertRedirects(reponse, reverse("teams:editer", args=[equipe.pk]))
        fiche = reverse("pokedex:fiche", args=[3])
        reponse = self.client.post(reverse("teams:ajouter"), {"team": equipe.pk, "pokemon": 3, "next": fiche})
        self.assertRedirects(reponse, fiche)
        self.assertEqual(equipe.pokemon_ids(), [3])

    def test_next_externe_refuse(self):
        reponse = self.client.post(reverse("teams:ajouter"), {
            "team": self.equipe.pk, "pokemon": 1, "next": "https://exemple.com/",
        })
        self.assertRedirects(reponse, reverse("teams:editer", args=[self.equipe.pk]))

    def test_supprimer(self):
        self.client.post(reverse("teams:supprimer", args=[self.equipe.pk]))
        self.assertFalse(Team.objects.exists())

    def test_editeur_liste_tous_les_pokemon_par_defaut(self):
        reponse = self.client.get(reverse("teams:editer", args=[self.equipe.pk]))
        self.assertEqual(len(reponse.context["resultats"]), len(self.pokemons))
        self.assertContains(reponse, "<html")

    def test_editeur_fragment_live(self):
        url = reverse("teams:editer", args=[self.equipe.pk])
        reponse = self.client.get(url, {"q": "Poké3", "fragment": "1"})
        self.assertNotContains(reponse, "<html")
        self.assertEqual([p.id for p, _ in reponse.context["resultats"]], [3])
        # Après un ajout, on revient sur la liste filtrée, sans le paramètre « fragment »
        self.assertEqual(reponse.context["retour"], url + "?q=Pok%C3%A93")
