from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import TeamForm
from .models import Team, TeamMember
from .services import PokemonAPIError, create_random_team, get_pokemon

# ---------- TEAM-2 : créer / renommer / supprimer ----------
class TeamCreateView(CreateView):
    model = Team
    form_class = TeamForm
    template_name = "battle/team_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Équipe créée.")
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse("battle:team_edit", args=[self.object.pk])

class TeamRenameView(UpdateView):
    model = Team
    form_class = TeamForm
    template_name = "battle/team_form.html"
    success_url = reverse_lazy("battle:team_list")

    def form_valid(self, form):
        messages.success(self.request, "Équipe renommée.")
        return super().form_valid(form)
    
class TeamDeleteView(DeleteView):
    """GET = page de confirmation, POST = suppression."""
    model = Team
    template_name = "battle/team_confirm_delete.html"
    success_url = reverse_lazy("battle:team_list")

    def form_valid(self, form):
        messages.success(self.request, f"Équipe « {self.object.name} » supprimée.")
        return super().form_valid(form)

# ---------- TEAM-3 : éditeur, ajout, retrait ----------
def team_editor(request, pk):
    team = get_object_or_404(Team, pk=pk)
    q = request.GET.get("q", "").strip()
    result = None
    if q:
        try:
            result = get_pokemon(q)
        except PokemonAPIError as e:
            messages.error(request, str(e))
    return render(request, "battle/team_editor.html", {"team": team, "q": q, "result": result})

@require_POST
def add_member(request):
    """Utilisée par l'éditeur ET par la fiche Pokémon."""
    team = get_object_or_404(Team, pk=request.POST.get("team"))
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = reverse("battle:team_edit", args=[team.pk])

    if team.is_full(): # on évite un appel API inutile
        messages.error(request, f"« {team.name} » a déjà 5 Pokémon. Retire-en un d'abord.")
        return redirect(next_url)
    try:
        data = get_pokemon(request.POST.get("pokemon", ""))
        team.add_pokemon(data)
        messages.success(request, f"{data['name'].capitalize()} ajouté à « {team.name} ».")
    except PokemonAPIError as e:
        messages.error(request, str(e))
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect(next_url)

@require_POST
def remove_member(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    team_pk = member.team_id
    member.delete()
    messages.info(request, f"{member.name.capitalize()} retiré de l'équipe.")
    return redirect("battle:team_edit", pk=team_pk)

# ---------- TEAM-4 : liste des équipes (/equipes/) ----------
class TeamListView(ListView):
    model = Team
    template_name = "battle/team_list.html"
    context_object_name = "teams"

    def get_queryset(self):
        return Team.objects.prefetch_related("members")

# ---------- TEAM-5 : équipe aléatoire ----------
@require_POST
def random_team(request):
    try:
        team = create_random_team()
        messages.success(request, f"« {team.name} » générée !")
    except PokemonAPIError as e:
        messages.error(request, str(e))
    return redirect("battle:team_list")