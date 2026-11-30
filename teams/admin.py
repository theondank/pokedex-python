from django.contrib import admin

from .models import TAILLE_EQUIPE, Team, TeamMember


class TeamMemberInline(admin.TabularInline):
    model = TeamMember
    max_num = TAILLE_EQUIPE
    extra = 0
    raw_id_fields = ["pokemon"]


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ["nom", "cree_le"]
    search_fields = ["nom"]
    inlines = [TeamMemberInline]
