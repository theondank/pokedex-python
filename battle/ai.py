import random

from .engine import base_damage, effectiveness

NOVICE = 1
STRATEGE = 2
NOVICE_SWITCH_CHANCE = 1 / 8
SWITCH_MARGIN = 0.5


def expected_damage(attacker, defender, move, chart):
    return base_damage(attacker, defender, move) * effectiveness(move["type"], defender.types, chart)


def best_multiplier(attacker, defender, chart):
    return max(effectiveness(move["type"], defender.types, chart) for move in attacker.moves)


def matchup(fighter, opponent, chart):
    dealt = max(expected_damage(fighter, opponent, move, chart) for move in fighter.moves)
    taken = max(expected_damage(opponent, fighter, move, chart) for move in opponent.moves)
    return dealt / max(opponent.hp, 1) - taken / max(fighter.hp, 1)


def choose_action(battle, side, level, rng=None):
    rng = rng or random.Random()
    me, opponent = battle.active(side), battle.active(1 - side)
    options = battle.switch_options(side)

    if level == NOVICE:
        if options and rng.random() < NOVICE_SWITCH_CHANCE:
            return {"type": "switch", "index": rng.choice(options)}
        return {"type": "move", "index": rng.randrange(len(me.moves))}

    in_danger = best_multiplier(opponent, me, battle.chart) >= 2 and best_multiplier(me, opponent, battle.chart) <= 1
    if options and in_danger and not battle.sides[side]["switched"]:
        fighters = battle.sides[side]["fighters"]
        best = max(options, key=lambda i: matchup(fighters[i], opponent, battle.chart))
        if matchup(fighters[best], opponent, battle.chart) > matchup(me, opponent, battle.chart) + SWITCH_MARGIN:
            return {"type": "switch", "index": best}

    scores = [expected_damage(me, opponent, move, battle.chart) for move in me.moves]
    return {"type": "move", "index": scores.index(max(scores))}


def choose_replacement(battle, side, level, rng=None):
    rng = rng or random.Random()
    options = battle.switch_options(side)
    if level == NOVICE:
        return rng.choice(options)
    fighters = battle.sides[side]["fighters"]
    opponent = battle.active(1 - side)
    return max(options, key=lambda i: matchup(fighters[i], opponent, battle.chart))
