import random

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import IntegrityError, models, transaction

from pokedex.models import Pokemon

TAILLE_EQUIPE = 5
STATS = ("hp", "attack", "defense", "sp_attack", "sp_defense", "speed")


def total_stats(pokemon):
    return sum(getattr(pokemon, champ) for champ in STATS)


class Team(models.Model):
    nom = models.CharField("nom", max_length=50)
    cree_le = models.DateTimeField("créée le", auto_now_add=True)

    class Meta:
        ordering = ["-cree_le", "-id"]
        verbose_name = "équipe"

    def __str__(self):
        return self.nom

    @classmethod
    def aleatoire(cls):
        """TEAM-5 : 5 Pokémon tirés au hasard dans la base, sans doublon."""
        ids = list(Pokemon.objects.values_list("id", flat=True))
        if len(ids) < TAILLE_EQUIPE:
            raise ValidationError("Pas assez de Pokémon en base : lance d'abord l'import.")
        tirage = random.sample(ids, TAILLE_EQUIPE)
        with transaction.atomic():
            equipe = cls.objects.create(nom=f"Équipe aléatoire n°{random.randint(100, 999)}")
            TeamMember.objects.bulk_create(
                TeamMember(team=equipe, pokemon_id=pokemon_id, position=position)
                for position, pokemon_id in enumerate(tirage, start=1)
            )
        return equipe

    def membres_liste(self):
        # all() profite du prefetch_related fait dans les vues
        return list(self.membres.all())

    def nb_membres(self):
        return len(self.membres_liste())

    def est_complete(self):
        return self.nb_membres() >= TAILLE_EQUIPE

    def emplacements(self):
        """TEAM-4 : 5 cases, le membre ou None si la case est libre."""
        par_position = {m.position: m for m in self.membres_liste()}
        return [par_position.get(p) for p in range(1, TAILLE_EQUIPE + 1)]

    def total_stats(self):
        return sum(total_stats(m.pokemon) for m in self.membres_liste())

    def pokemon_ids(self):
        """Numéros des Pokémon dans l'ordre, pour lancer un combat."""
        return [m.pokemon_id for m in self.membres_liste()]

    def ajouter(self, pokemon):
        """TEAM-3 : point d'entrée unique (éditeur et fiche Pokémon)."""
        prises = dict(self.membres.values_list("pokemon_id", "position"))
        if pokemon.id in prises:
            raise ValidationError(f"{pokemon.nom_fr} est déjà dans « {self.nom} ».")
        libres = [p for p in range(1, TAILLE_EQUIPE + 1) if p not in prises.values()]
        if not libres:
            raise ValidationError(f"« {self.nom} » a déjà {TAILLE_EQUIPE} Pokémon. Retires-en un d'abord.")
        try:
            with transaction.atomic():
                return TeamMember.objects.create(team=self, pokemon=pokemon, position=libres[0])
        except IntegrityError:
            raise ValidationError("L'équipe vient d'être modifiée, réessaie.")


class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="membres", verbose_name="équipe")
    pokemon = models.ForeignKey(Pokemon, on_delete=models.CASCADE, related_name="membres_equipe")
    position = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(TAILLE_EQUIPE)]
    )

    class Meta:
        ordering = ["position"]
        verbose_name = "membre"
        constraints = [
            models.UniqueConstraint(fields=["team", "position"], name="equipe_position_unique"),
            models.UniqueConstraint(fields=["team", "pokemon"], name="equipe_pokemon_unique"),
            models.CheckConstraint(
                condition=models.Q(position__gte=1, position__lte=TAILLE_EQUIPE),
                name="equipe_position_valide",
            ),
        ]

    def __str__(self):
        return f"{self.team} #{self.position} : {self.pokemon.nom_fr}"
