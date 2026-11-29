from django.contrib import admin

from .models import Team, TeamMember

class TeamMemberInline(admin.TabularInline):
    model = TeamMember
    max_num = 5
    extra = 0


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ["name", "created_at"]
    inlines = [TeamMemberInline]