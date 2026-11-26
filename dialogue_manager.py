"""Dialogue Manager (Table 3.1): finite-state machine for the structured lesson.

Lesson stages (Section 3.4): warm-up -> guided practice -> consolidation -> wrap-up.
- warm-up: one easy question.
- guided practice: adaptive exercises chosen by the Adaptive Engine.
- consolidation: review of the words missed during the lesson (at most 3).
- wrap-up: session summary written back to the User Profile Service.
Open dialogue (word translation, free conversation) is available at any stage and does not
change the stage; the generative component (LLM) handles it.
"""

STAGES = ["warmup", "guided_practice", "consolidation", "wrapup"]
STAGE_TITLES = {"warmup": "Warm-up", "guided_practice": "Guided practice",
                "consolidation": "Consolidation", "wrapup": "Wrap-up"}


class DialogueManager:
    def __init__(self, state=None, warmup_items=1, guided_items=6, consolidation_max=3):
        self.warmup_items = warmup_items
        self.guided_items = guided_items
        self.consolidation_max = consolidation_max
        self.state = state or {"stage": "warmup",
                               "done": {"warmup": 0, "guided_practice": 0, "consolidation": 0},
                               "failed": [], "recent": []}

    @property
    def stage(self):
        return self.state["stage"]

    def targets(self):
        return {"warmup": self.warmup_items, "guided_practice": self.guided_items,
                "consolidation": min(self.consolidation_max, len(self.state["failed"]))}

    def record(self, correct, french=None):
        """Register one finished exercise and move to the next stage if its quota is reached."""
        st = self.state["stage"]
        if st == "wrapup":
            return st
        self.state["done"][st] += 1
        if not correct and french and french not in self.state["failed"]:
            self.state["failed"].append(french)
        self._advance()
        return self.state["stage"]

    def _advance(self):
        st = self.state["stage"]
        done = self.state["done"]
        if st == "warmup" and done["warmup"] >= self.warmup_items:
            self.state["stage"] = "guided_practice"
        elif st == "guided_practice" and done["guided_practice"] >= self.guided_items:
            self.state["stage"] = "consolidation" if self.state["failed"] else "wrapup"
        elif st == "consolidation" and done["consolidation"] >= self.targets()["consolidation"]:
            self.state["stage"] = "wrapup"

    def next_review_word(self):
        """Next missed word to review during consolidation (or None)."""
        i = self.state["done"]["consolidation"]
        queue = self.state["failed"][:self.consolidation_max]
        return queue[i] if i < len(queue) else None

    def progress(self):
        return {"stage": self.stage, "stage_title": STAGE_TITLES[self.stage],
                "stage_index": STAGES.index(self.stage), "n_stages": len(STAGES),
                "done": dict(self.state["done"]), "targets": self.targets()}

    def to_dict(self):
        return self.state
