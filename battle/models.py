from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

MAX_MEMBERS = 5

class Team(models.Model):
    name = models.CharField("nom", max_length=50)
    created_at = models.DateTimeField("date de création", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
    
    def is_full(self):
        return self.members.count() >= MAX_MEMBERS
    
    def free_position(self):
        """Première position libre entre 1 et 5, ou None si l'équipe est pleine."""
        taken = set(self.members.values_list("position", flat=True))
        return next((p for p in range(1, MAX_MEMBERS + 1) if p not in taken), None)
    
    def add_pokemon(self, data):
        """Point d'entrée unique pour ajouter un Pokémon (fiche, éditeur, aléatoire).
        data = dict renvoyé par services.get_pokemon()."""
        position = self.free_position()
        if position is None:
            raise ValidationError("Cette équipe a déjà 5 Pokémon.")
        if self.members.filter(pokemon_id=data["id"]).exists():
            raise ValidationError(f"{data['name']} est déjà dans cette équipe.")
        return TeamMember.objects.create(
            team=self,
            position=position,
            pokemon_id=data["id"],
            name=data["name"],
            sprite=data["sprite"],
            types=data["types"],
            total_stats=data["total_stats"],
        )
    
    def slots(self):
        """5 cases : le membre, ou None si l'emplacement est vide (TEAM-4)."""
        by_pos = {m.position: m for m in self.members.all()}
        return [by_pos.get(p) for p in range(1, MAX_MEMBERS + 1)]
    
    def total_stats(self):
        return sum(m.total_stats for m in self.members.all())
    
class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    position = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(MAX_MEMBERS)]
    )
    # Identifiant du Pokémon dans l'API + cache pour l'affichage et le combat
    pokemon_id = models.PositiveIntegerField()
    name = models.CharField(max_length=50)
    sprite = models.URLField(blank=True)
    types = models.JSONField(default=list) # ex. ["fire", "flying"]
    total_stats = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["team", "position"], name="unique_team_position"),
            models.UniqueConstraint(fields=["team", "pokemon_id"], name="unique_team_pokemon"),
        ]

    def __str__(self):
        return f"{self.team} #{self.position} : {self.name}"
    
    def clean(self):
        if not self.pk and self.team.members.count() >= MAX_MEMBERS:
            raise ValidationError("Une équipe ne peut pas avoir plus de 5 Pokémon.")