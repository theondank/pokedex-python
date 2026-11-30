from django import forms

from .models import Team


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ["nom"]
        labels = {"nom": "Nom de l'équipe"}
        widgets = {"nom": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"})}

    def clean_nom(self):
        return self.cleaned_data["nom"].strip()
