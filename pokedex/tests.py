from django.test import SimpleTestCase
from pokedex.models import Pokemon
from pokedex.views import gabarit, REPERE_POIDS_MAX

class GabaritPokemonTest(SimpleTestCase) :

    def test_taille_petit_pokemon_vs_humain(self):
        
        # ARRANGE 
        unPokemon = Pokemon(taille = 0.4, poids = 5.0)
        
        hauteur_pokemon= 20
        hauteur_humain= 85
        
        
        # ACT 
        result =  gabarit(unPokemon)
        
        # ASSERT 
        self.assertEqual(result["hauteur_pokemon"], hauteur_pokemon)
        self.assertEqual(result["hauteur_humain"], hauteur_humain)
        
    def test_graduations_petit_pokemon_vs_humain(self):
        
        # ARRANGE  
        unPokemon= Pokemon(taille = 0.4, poids = 5.0)
        traits=5
        libelle="2"
        
        # ACT 
        result = gabarit(unPokemon)
        
        #ASSERT
        self.assertEqual(len(result["graduations"]), traits)
        self.assertEqual(result["graduations"][-1]["libelle"], libelle)
    
    def test_limite_4_metres_pas_de_50cm(self):
        
        # ARRANGE
        unPokemon=Pokemon(taille=4.0, poids = 5.0)
        traits=9
        libelle="4"
        
        # ACT
        result = gabarit(unPokemon)

        # ASSERT
        self.assertEqual(len(result["graduations"]), traits)
        self.assertEqual(result["graduations"][-1]["libelle"], libelle)
        
    
    def test_limite_8_metres_pas_de_1m(self):
        
        # ARRANGE
        unPokemon=Pokemon(taille=8.0, poids = 5.0)
        traits=9
        libelle="8"

        # ACT
        result = gabarit(unPokemon)

        # ASSERT
        self.assertEqual(len(result["graduations"]), traits)
        self.assertEqual(result["graduations"][-1]["libelle"], libelle)

    def test_au_dessus_de_4_metres_pas_de_1m(self):

        # ARRANGE
        unPokemon=Pokemon(taille=4.1, poids = 5.0)
        traits=6
        libelle="5"

        # ACT
        result = gabarit(unPokemon)

        # ASSERT
        self.assertEqual(len(result["graduations"]), traits)
        self.assertEqual(result["graduations"][-1]["libelle"], libelle)

    def test_au_dessus_de_8_metres_pas_de_2m(self):

        # ARRANGE
        unPokemon=Pokemon(taille=8.1, poids = 5.0)
        traits=6
        libelle="10"

        # ACT
        result = gabarit(unPokemon)

        # ASSERT
        self.assertEqual(len(result["graduations"]), traits)
        self.assertEqual(result["graduations"][-1]["libelle"], libelle)
        
    
    def test_phrase_selon_poids(self):
        
        # ARRANGE
        pokemon_1kg = Pokemon(taille=1.0, poids=1)
        # ACT
        result = gabarit(pokemon_1kg)
        # ASSERT
        self.assertEqual(result["poids_repere"], "Plus léger qu'une bouteille d'eau d'un litre", "poids 1 kg")

        # ARRANGE
        pokemon_1_1kg = Pokemon(taille=1.0, poids=1.1)
        # ACT
        result = gabarit(pokemon_1_1kg)
        # ASSERT
        self.assertEqual(result["poids_repere"], "Environ le poids d'un chat domestique", "poids 1,1 kg")

        # ARRANGE
        pokemon_350kg = Pokemon(taille=1.0, poids=350)
        # ACT
        result = gabarit(pokemon_350kg)
        # ASSERT
        self.assertEqual(result["poids_repere"], "Environ le poids d'un piano droit", "poids 350 kg")

        # ARRANGE
        pokemon_350_1kg = Pokemon(taille=1.0, poids=350.1)
        # ACT
        result = gabarit(pokemon_350_1kg)
        # ASSERT
        self.assertEqual(result["poids_repere"], REPERE_POIDS_MAX, "poids 350,1 kg")
        
        

        
       
