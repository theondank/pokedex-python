from django import forms

from .models import Team

class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ["name"] # obligatoire par défaut (blank=False sur le modèle)
        labels = {"name": "Nom de l'équipe"}