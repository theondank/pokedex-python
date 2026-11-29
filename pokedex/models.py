from django.db import models


class Type(models.Model):
    id = models.IntegerField(primary_key=True)
    nom = models.CharField(max_length=50)          # Nom anglais (ex: "fire")
    nom_fr = models.CharField(max_length=50)       # Nom français (ex: "Feu")
    couleur = models.CharField(max_length=7, default="#FFFFFF") # Code hexadécimal (ex: "#F08030")

    def __str__(self):
        return self.nom_fr


class Ability(models.Model):
    nom = models.CharField(max_length=100)
    nom_fr = models.CharField(max_length=100)

    def __str__(self):
        return self.nom_fr


class Move(models.Model):
    nom = models.CharField(max_length=100)
    nom_fr = models.CharField(max_length=100)
    puissance = models.IntegerField(null=True, blank=True) # Ex: 40 pour Charge
    type = models.ForeignKey(Type, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.nom_fr


class Pokemon(models.Model):
    id = models.IntegerField(primary_key=True) # ID PokéAPI (de 1 à 251)
    nom = models.CharField(max_length=100)
    nom_fr = models.CharField(max_length=100)
    taille = models.FloatField() # En mètres ou décimètres
    poids = models.FloatField()  # En kg ou hectogrammes
    
    # Les 6 statistiques
    hp = models.IntegerField()
    attack = models.IntegerField()
    defense = models.IntegerField()
    sp_attack = models.IntegerField()
    sp_defense = models.IntegerField()
    speed = models.IntegerField()
    
    # Les images (URLs)
    sprite = models.URLField(max_length=255)
    sprite_shiny = models.URLField(max_length=255, null=True, blank=True)
    artwork = models.URLField(max_length=255, null=True, blank=True)
    
    description_fr = models.TextField(blank=True)
    generation = models.IntegerField(default=1)
    
    # Relations (Many-to-Many : un Pokémon a plusieurs types/talents, et vice-versa)
    types = models.ManyToManyField(Type, through='PokemonType')
    abilities = models.ManyToManyField(Ability, through='PokemonAbility')
    moves = models.ManyToManyField(Move, blank=True)

    def __str__(self):
        return f"#{self.id} - {self.nom_fr}"


# Tables intermédiaires pour gérer l'ordre des types (slot 1 / slot 2) et is_hidden
class PokemonType(models.Model):
    pokemon = models.ForeignKey(Pokemon, on_delete=models.CASCADE)
    type = models.ForeignKey(Type, on_delete=models.CASCADE)
    slot = models.IntegerField() # 1 pour le type principal, 2 pour le secondaire

    class Meta:
        ordering = ['slot']


class PokemonAbility(models.Model):
    pokemon = models.ForeignKey(Pokemon, on_delete=models.CASCADE)
    ability = models.ForeignKey(Ability, on_delete=models.CASCADE)
    is_hidden = models.BooleanField(default=False)


class TypeEffectiveness(models.Model):
    attacking_type = models.ForeignKey(
        Type, on_delete=models.CASCADE, related_name='attacking_relations'
    )
    defending_type = models.ForeignKey(
        Type, on_delete=models.CASCADE, related_name='defending_relations'
    )
    multiplier = models.FloatField()  # 2.0 (double), 0.5 (half), 0.0 (no_damage)

    class Meta:
        unique_together = ('attacking_type', 'defending_type')

    def __str__(self):
        return f"{self.attacking_type.nom_fr} -> {self.defending_type.nom_fr} (x{self.multiplier})"