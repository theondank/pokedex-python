from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from teams.models import Team

from . import ai
from .engine import SIDES, Battle, effectiveness
from .roster import TEAM_SIZE, build_team, preview_team, random_team_ids, type_chart

BATTLE_KEY = "combat"
SETUP_KEY = "combat_preparation"
SELECTION_URL = "battle:selection"
ARENA_URL = "battle:arene"
MODES = ("ia", "duo")
LEVELS = {ai.NOVICE: "Novice", ai.STRATEGE: "Stratège"}
CATEGORY_LABELS = {"physical": "Physique", "special": "Spéciale"}
EFFECT_LABELS = [
    (4, "×4", "super", "Super efficace"),
    (2, "×2", "super", "Super efficace"),
    (1, "", "", ""),
    (0.5, "×½", "faible", "Peu efficace"),
    (0.25, "×¼", "faible", "Peu efficace"),
    (0, "×0", "nul", "Aucun effet"),
]


def is_fetch(request):
    return request.headers.get("x-requested-with") == "fetch"


SIDE_KEYS = (("j1", "j2"), ("j2", "j1"))


def new_setup():
    team_1 = random_team_ids()
    return {
        "j1": team_1, "j2": random_team_ids(exclude=team_1),
        "source_j1": None, "source_j2": None,
        "mode": "ia", "niveau": ai.STRATEGE,
    }


def saved_teams():
    """FIGHT-3 : équipes enregistrées. Seules les complètes (5 Pokémon) peuvent combattre."""
    teams = []
    for team in Team.objects.prefetch_related("membres"):
        ids = team.pokemon_ids()
        teams.append({"pk": team.pk, "nom": team.nom, "nb": len(ids), "complete": len(ids) == TEAM_SIZE, "ids": ids})
    return teams


def use_random(setup, key, other):
    setup[key] = random_team_ids(exclude=setup[other])
    setup[f"source_{key}"] = None


def current_setup(request, teams):
    """Préparation gardée en session, recalée sur les équipes enregistrées (modifiées ou supprimées entre-temps)."""
    setup = request.session.get(SETUP_KEY) or new_setup()
    complete = {t["pk"]: t["ids"] for t in teams if t["complete"]}
    for key, other in SIDE_KEYS:
        source = setup.get(f"source_{key}")
        if source is not None:
            if source in complete:
                setup[key] = complete[source]
            else:
                use_random(setup, key, other)
        elif len(preview_team(setup[key])) != TEAM_SIZE:
            use_random(setup, key, other)
    return setup


def apply_choices(post, setup, teams):
    """Applique la liste « Équipe » de chaque camp : tirage au hasard ou équipe enregistrée complète."""
    complete = {str(t["pk"]): t for t in teams if t["complete"]}
    for key, other in SIDE_KEYS:
        choice = post.get(f"equipe_{key}")
        if choice is None:
            continue
        if choice in complete:
            setup[key] = complete[choice]["ids"]
            setup[f"source_{key}"] = complete[choice]["pk"]
        elif setup.get(f"source_{key}") is not None:
            use_random(setup, key, other)


def side_names(setup):
    if setup["mode"] == "duo":
        return ["Joueur 1", "Joueur 2"]
    return ["Toi", "L'IA"]


def start_battle(request, setup):
    duo = setup["mode"] == "duo"
    names = side_names(setup)
    teams = [
        {
            "name": names[side],
            "controller": "human" if side == 0 or duo else "ai",
            "level": setup["niveau"],
            "you": side == 0 and not duo,
            "fighters": build_team(setup[key]),
        }
        for side, key in enumerate(("j1", "j2"))
    ]
    battle, intro = Battle.new(teams, type_chart())
    request.session[BATTLE_KEY] = {"battle": battle.to_dict(), "config": setup, "intro": intro}


def load_battle(request):
    state = request.session.get(BATTLE_KEY)
    if not state:
        return None, None
    return Battle.from_dict(state["battle"], type_chart()), state


def selection(request):
    teams = saved_teams()
    setup = current_setup(request, teams)
    if request.method == "POST":
        setup["mode"] = request.POST.get("mode") if request.POST.get("mode") in MODES else "ia"
        setup["niveau"] = ai.NOVICE if request.POST.get("niveau") == str(ai.NOVICE) else ai.STRATEGE
        apply_choices(request.POST, setup, teams)
        redraw = request.POST.get("tirer")
        if redraw in ("j1", "j2"):
            use_random(setup, redraw, "j2" if redraw == "j1" else "j1")
        request.session[SETUP_KEY] = setup
        if redraw or request.POST.get("choisir"):
            return redirect(SELECTION_URL)
        start_battle(request, setup)
        return redirect(ARENA_URL)

    request.session[SETUP_KEY] = setup
    battle, _ = load_battle(request)
    return render(request, "battle/selection.html", {
        "setup": setup,
        "equipes": [
            {
                "cle": key,
                "titres": titles,
                "source": setup.get(f"source_{key}"),
                "pokemons": preview_team(setup[key]),
            }
            for key, titles in (("j1", ("Ton équipe", "Joueur 1")), ("j2", ("Équipe de l'IA", "Joueur 2")))
        ],
        "equipes_enregistrees": teams,
        "taille_equipe": TEAM_SIZE,
        "niveaux": LEVELS,
        "en_cours": battle is not None and not battle.is_over(),
    })


def hp_view(fighter):
    percent = round(fighter.hp * 100 / fighter.max_hp)
    if fighter.hp > 0:
        percent = max(percent, 1)
    if percent > 50:
        level = "haut"
    elif percent > 20:
        level = "moyen"
    else:
        level = "bas"
    return {"pourcentage": percent, "niveau": level}


def effect_view(multiplier):
    return next(
        {"symbole": symbol, "classe": css, "libelle": label}
        for value, symbol, css, label in EFFECT_LABELS
        if multiplier >= value
    )


def camp_view(battle, side, duo):
    data = battle.sides[side]
    fighter = battle.active(side)
    team = [
        {
            "index": i,
            "fighter": member,
            "type": member.types[0],
            "pv": hp_view(member),
            "actif": i == data["active"],
            "dispo": i in battle.switch_options(side),
        }
        for i, member in enumerate(data["fighters"])
    ]
    return {
        "index": side,
        "role": "joueur" if side == 0 else "adverse",
        "nom": data["name"],
        "fighter": fighter,
        "type": fighter.types[0],
        "pv": hp_view(fighter),
        "chiffres": side == 0 or duo,
        "equipe": team,
        "restants": len(battle.alive(side)),
    }


def prompt(battle, waiting, duo):
    if battle.is_over():
        return battle.log[-1]["lines"][-1]
    if battle.phase == "replace":
        question = "choisis le Pokémon à envoyer."
    else:
        question = f"que doit faire {battle.active(waiting).name} ?"
    if duo:
        return f"Joueur {waiting + 1} : {question}"
    return question[0].upper() + question[1:]


def arena_context(battle, config):
    duo = config["mode"] == "duo"
    waiting = battle.waiting_for()
    camps = [camp_view(battle, side, duo) for side in SIDES]
    moves = []
    if waiting is not None and battle.phase == "choice":
        opponent = battle.active(1 - waiting)
        moves = [
            {
                "index": i,
                "move": move,
                "categorie": CATEGORY_LABELS[move["category"]],
                "effet": effect_view(effectiveness(move["type"], opponent.types, battle.chart)),
            }
            for i, move in enumerate(battle.active(waiting).moves)
        ]
    winner = battle.winner_index
    return {
        "battle": battle,
        "duo": duo,
        "attente": waiting,
        "camps": camps,
        "camp_attente": camps[waiting] if waiting is not None else None,
        "attaques": moves,
        "invite": prompt(battle, waiting, duo),
        "sous_titre": "Joueur 1 contre Joueur 2" if duo else f"Toi contre l'IA ({LEVELS[config['niveau']]})",
        "journal": list(reversed(battle.log)),
        "vainqueur": camps[winner] if winner is not None else None,
        "victoire": winner == 0 and not duo,
        "ko_infliges": TEAM_SIZE - camps[1 - winner]["restants"] if winner is not None else 0,
    }


def arene(request):
    battle, state = load_battle(request)
    if battle is None:
        return redirect(SELECTION_URL)
    intro = state["intro"] if battle.turn == 0 and battle.phase == "choice" else []
    return render(request, "battle/arene.html", {**arena_context(battle, state["config"]), "intro": intro})


def read_action(post):
    for kind in ("move", "switch"):
        if kind in post:
            return {"type": kind, "index": int(post[kind])}
    raise ValueError("Aucune action reçue.")


def resolve(battle, post):
    side = battle.waiting_for()
    if side is None:
        raise ValueError("Aucun joueur n'a la main.")
    if "forfeit" in post:
        return battle.forfeit(side)
    if battle.phase == "replace":
        return battle.replace(side, int(post.get("switch", -1)))

    battle.choose_action(side, read_action(post))
    for other in SIDES:
        if battle.sides[other]["controller"] == "ai" and battle.pending[other] is None:
            battle.choose_action(other, ai.choose_action(battle, other, battle.sides[other]["level"]))
    if not battle.ready():
        return []
    events = battle.play_turn()
    for other in SIDES:
        if battle.sides[other]["controller"] == "ai" and battle.needs_replacement(other):
            events += battle.replace(other, ai.choose_replacement(battle, other, battle.sides[other]["level"]))
    return events


@require_POST
def action(request):
    battle, state = load_battle(request)
    if battle is None:
        if is_fetch(request):
            return JsonResponse({"erreur": "Aucun combat en cours."}, status=404)
        return redirect(SELECTION_URL)
    try:
        events = resolve(battle, request.POST)
    except (ValueError, TypeError):
        if is_fetch(request):
            return JsonResponse({"erreur": "Cette action n'est pas possible maintenant."}, status=400)
        return redirect(ARENA_URL)

    state["battle"] = battle.to_dict()
    request.session[BATTLE_KEY] = state
    if not is_fetch(request):
        return redirect(ARENA_URL)
    html = render_to_string("battle/includes/arene.html", arena_context(battle, state["config"]), request)
    return JsonResponse({"events": events, "html": html})


@require_POST
def rejouer(request):
    state = request.session.get(BATTLE_KEY)
    if not state:
        return redirect(SELECTION_URL)
    start_battle(request, state["config"])
    return redirect(ARENA_URL)
