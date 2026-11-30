from django import template

from ..models import TAILLE_EQUIPE, Team

register = template.Library()


@register.inclusion_tag("teams/includes/ajout_fiche.html", takes_context=True)
def ajout_equipe(context, pokemon):
    """Formulaire « Ajouter à une équipe » de la fiche Pokémon."""
    equipes = []
    for equipe in Team.objects.prefetch_related("membres"):
        ids = equipe.pokemon_ids()
        equipes.append({
            "equipe": equipe,
            "complete": len(ids) >= TAILLE_EQUIPE,
            "deja": pokemon.id in ids,
            "nb": len(ids),
        })
    return {
        "pokemon": pokemon,
        "equipes": equipes,
        "taille_equipe": TAILLE_EQUIPE,
        "request": context.get("request"),
    }
