import random

LEVEL = 50
STAB = 1.5
CRIT_CHANCE = 1 / 16
CRIT_MULTIPLIER = 1.5
RANDOM_MIN = 0.85
SPECIAL_TYPES = {"fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark", "fairy"}
SIDES = (0, 1)
LOG_TURNS = 12


def category(move_type):
    return "special" if move_type in SPECIAL_TYPES else "physical"


def effectiveness(move_type, defender_types, chart):
    multiplier = 1
    for defender_type in defender_types:
        multiplier *= chart.get(f"{move_type}:{defender_type}", 1)
    return multiplier


def level_stats(base):
    stats = {
        name: base[name] * 2 * LEVEL // 100 + 5
        for name in ("attack", "defense", "sp_attack", "sp_defense", "speed")
    }
    max_hp = base["hp"] * 2 * LEVEL // 100 + LEVEL + 10
    return stats, max_hp


def attack_ratio(attacker, defender, move):
    if move["category"] == "physical":
        return attacker.stats["attack"] / defender.stats["defense"]
    return attacker.stats["sp_attack"] / defender.stats["sp_defense"]


def base_damage(attacker, defender, move):
    damage = (2 * LEVEL / 5 + 2) * move["power"] * attack_ratio(attacker, defender, move) / 50 + 2
    if move["type"] in attacker.types:
        damage *= STAB
    return damage


def damage(attacker, defender, move, chart, rng):
    multiplier = effectiveness(move["type"], defender.types, chart)
    if multiplier == 0:
        return 0, 0, False
    critical = rng.random() < CRIT_CHANCE
    amount = base_damage(attacker, defender, move) * multiplier * rng.uniform(RANDOM_MIN, 1)
    if critical:
        amount *= CRIT_MULTIPLIER
    return max(1, int(amount)), multiplier, critical


class Fighter:
    def __init__(self, data):
        self.id = data["id"]
        self.name = data["name"]
        self.types = data["types"]
        self.type_labels = data["type_labels"]
        self.sprite = data["sprite"]
        self.sprite_back = data["sprite_back"]
        self.stats = data["stats"]
        self.max_hp = data["max_hp"]
        self.hp = data.get("hp", self.max_hp)
        self.moves = data["moves"]

    @property
    def is_ko(self):
        return self.hp <= 0

    def to_dict(self):
        return dict(vars(self))

    def public(self):
        return {
            "id": self.id,
            "name": self.name,
            "types": self.types,
            "sprite": self.sprite,
            "sprite_back": self.sprite_back,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "level": LEVEL,
        }


class Battle:
    def __init__(self, sides, chart, rng=None, phase="choice", turn=0, pending=None, winner_index=None, log=None):
        self.sides = sides
        self.chart = chart
        self.rng = rng or random.Random()
        self.phase = phase
        self.turn = turn
        self.pending = pending or [None, None]
        self.winner_index = winner_index
        self.log = log or []

    @classmethod
    def new(cls, teams, chart, rng=None):
        sides = [
            {
                "name": team["name"],
                "controller": team["controller"],
                "level": team.get("level", 2),
                "you": team.get("you", False),
                "active": 0,
                "switched": False,
                "fighters": [Fighter(data) for data in team["fighters"]],
            }
            for team in teams
        ]
        battle = cls(sides, chart, rng)
        events = battle._send(1) + battle._send(0)
        battle._record(events)
        return battle, events

    @classmethod
    def from_dict(cls, data, chart, rng=None):
        sides = [{**side, "fighters": [Fighter(f) for f in side["fighters"]]} for side in data["sides"]]
        return cls(sides, chart, rng, data["phase"], data["turn"], data["pending"], data["winner"], data["log"])

    def to_dict(self):
        return {
            "sides": [{**side, "fighters": [f.to_dict() for f in side["fighters"]]} for side in self.sides],
            "phase": self.phase,
            "turn": self.turn,
            "pending": self.pending,
            "winner": self.winner_index,
            "log": self.log,
        }

    def active(self, side):
        return self.sides[side]["fighters"][self.sides[side]["active"]]

    def alive(self, side):
        return [i for i, fighter in enumerate(self.sides[side]["fighters"]) if not fighter.is_ko]

    def switch_options(self, side):
        return [i for i in self.alive(side) if i != self.sides[side]["active"]]

    def is_over(self):
        return self.phase == "over"

    def winner(self):
        return self.sides[self.winner_index] if self.winner_index is not None else None

    def waiting_for(self):
        if self.phase == "choice":
            return next(
                (s for s in SIDES if self.sides[s]["controller"] == "human" and self.pending[s] is None),
                None,
            )
        if self.phase == "replace":
            return next((s for s in SIDES if self.active(s).is_ko), None)
        return None

    def needs_replacement(self, side):
        return self.phase == "replace" and self.active(side).is_ko

    def ready(self):
        return self.phase == "choice" and all(action is not None for action in self.pending)

    def choose_action(self, side, action):
        if self.phase != "choice" or self.pending[side] is not None:
            raise ValueError("Ce camp ne peut pas choisir d'action maintenant.")
        kind, index = action.get("type"), action.get("index")
        if kind == "move" and index in range(len(self.active(side).moves)):
            self.pending[side] = {"type": "move", "index": index}
        elif kind == "switch" and index in self.switch_options(side):
            self.pending[side] = {"type": "switch", "index": index}
        else:
            raise ValueError("Action invalide.")

    def play_turn(self):
        if not self.ready():
            raise ValueError("Les deux camps n'ont pas encore choisi.")
        self.turn += 1
        actions, self.pending = self.pending, [None, None]
        events = []
        for side in SIDES:
            self.sides[side]["switched"] = False
        for side in self._by_speed():
            if actions[side]["type"] == "switch":
                events += self._switch(side, actions[side]["index"])
                self.sides[side]["switched"] = True
        for side in self._by_speed():
            if actions[side]["type"] == "move" and not self.active(side).is_ko:
                events += self._attack(side, actions[side]["index"])
        for side in SIDES:
            if not self.alive(side):
                return self._finish(1 - side, events)
        self.phase = "replace" if any(self.active(s).is_ko for s in SIDES) else "choice"
        self._record(events)
        return events

    def replace(self, side, index):
        if not self.needs_replacement(side) or index not in self.switch_options(side):
            raise ValueError("Remplacement invalide.")
        events = self._switch(side, index)
        if not any(self.active(s).is_ko for s in SIDES):
            self.phase = "choice"
        self._record(events)
        return events

    def forfeit(self, side):
        if self.is_over():
            raise ValueError("Le combat est déjà terminé.")
        if self.sides[side]["you"]:
            text = "Tu abandonnes le combat."
        else:
            text = f"{self.sides[side]['name']} abandonne le combat."
        return self._finish(1 - side, [{"kind": "text", "text": text}])

    def _by_speed(self):
        return sorted(SIDES, key=lambda s: (-self.active(s).stats["speed"], self.rng.random()))

    def _attack(self, side, index):
        attacker, defender = self.active(side), self.active(1 - side)
        move = attacker.moves[index]
        events = [{
            "kind": "move",
            "side": side,
            "move_type": move["type"],
            "category": move["category"],
            "text": f"{attacker.name} utilise {move['name']} !",
        }]
        amount, multiplier, critical = damage(attacker, defender, move, self.chart, self.rng)
        if multiplier == 0:
            events.append({"kind": "text", "text": f"Ça n'affecte pas {defender.name}…"})
            return events
        before = defender.hp
        defender.hp = max(0, defender.hp - amount)
        events.append({
            "kind": "hit",
            "side": 1 - side,
            "before": before,
            "hp": defender.hp,
            "max_hp": defender.max_hp,
            "effectiveness": multiplier,
            "critical": critical,
            "note": f"{defender.name} perd {before - defender.hp} PV.",
        })
        if critical:
            events.append({"kind": "text", "tone": "critique", "text": "Coup critique !"})
        if multiplier > 1:
            events.append({"kind": "text", "tone": "super", "text": "C'est super efficace !"})
        elif multiplier < 1:
            events.append({"kind": "text", "tone": "faible", "text": "Ce n'est pas très efficace…"})
        if defender.is_ko:
            events.append({"kind": "faint", "side": 1 - side, "text": f"{defender.name} est K.O. !"})
        return events

    def _switch(self, side, index):
        events = []
        current = self.active(side)
        if not current.is_ko:
            if self.sides[side]["you"]:
                text = f"{current.name}, reviens !"
            else:
                text = f"{self.sides[side]['name']} rappelle {current.name}."
            events.append({"kind": "recall", "side": side, "text": text})
        self.sides[side]["active"] = index
        return events + self._send(side)

    def _send(self, side):
        fighter = self.active(side)
        if self.sides[side]["you"]:
            text = f"{fighter.name}, en avant !"
        else:
            text = f"{self.sides[side]['name']} envoie {fighter.name} !"
        return [{"kind": "send", "side": side, "fighter": fighter.public(), "text": text}]

    def _finish(self, winner, events):
        self.phase = "over"
        self.winner_index = winner
        self.pending = [None, None]
        loser = 1 - winner
        if self.sides[winner]["you"]:
            text = "Tu remportes le combat !"
        elif self.sides[loser]["you"]:
            text = f"{self.sides[winner]['name']} remporte le combat…"
        else:
            text = f"{self.sides[winner]['name']} remporte le combat !"
        events.append({"kind": "end", "winner": winner, "text": text})
        self._record(events)
        return events

    def _record(self, events):
        lines = [line for event in events for line in (event.get("text"), event.get("note")) if line]
        if self.log and self.log[-1]["turn"] == self.turn:
            self.log[-1]["lines"] += lines
        else:
            self.log.append({"turn": self.turn, "lines": lines})
        self.log = self.log[-LOG_TURNS:]
