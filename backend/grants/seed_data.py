"""seed-v1: invented, deterministic development data (random seed 36)."""

import random
from datetime import timedelta
from decimal import Decimal

from accounts.models import Department, Role, User
from grants import clock, rules
from grants.models import Call, Proposal, State
from grants.services import assignment, calls, reviews, screening, submission

SEED = 36
DEPARTMENTS = 25
SMALL = (23, 24, 25)  # two people each, so "no eligible reviewer" cases can show
CAP = Decimal("10000")
TOPICS = [
    "water reuse", "solar storage", "soil health", "Arabic text analysis", "road safety",
    "drug delivery", "network security", "heritage preservation", "crop yield", "air quality",
]  # fmt: skip


def accounts():
    """(username, role, department number). The Keycloak realm lists the same people."""
    rng = random.Random(SEED)
    people = [(f"officer{n}", Role.OFFICER, n) for n in (1, 2, 3)]
    people += [("dean1", Role.DEAN, 2), ("admin1", Role.ADMIN, None)]
    # The first eight have fixed departments, so they are predictable when trying the rules.
    numbers = list(range(3, 11))
    ordinary = [n for n in range(1, DEPARTMENTS + 1) if n not in SMALL]
    weights = [1 + (n % 5) * 2 for n in ordinary]  # spread unevenly
    numbers += rng.choices(ordinary, weights, k=200 - len(numbers) - 2 * len(SMALL))
    numbers += [n for n in SMALL for _ in range(2)]
    people += [(f"researcher{i:03}", Role.RESEARCHER, d) for i, d in enumerate(numbers, 1)]
    return people


def load_accounts():
    departments = {
        n: Department.objects.update_or_create(
            code=f"D{n:02}", defaults={"name": f"Department {n:02}"}
        )[0]
        for n in range(1, DEPARTMENTS + 1)
    }
    for name, role, number in accounts():
        email = f"{name}@grantgate.test"
        if not User.objects.filter(email=email).exists():
            User.objects.create_user(
                email,
                full_name=name.capitalize(),
                role=role,
                department=departments.get(number),
            )


class _Builder:
    def __init__(self):
        self.rng = random.Random(SEED)
        self.officer = User.objects.get(email="officer1@grantgate.test")
        self.researchers = list(User.objects.filter(role=Role.RESEARCHER).order_by("email"))
        self.pis = self.researchers[:150]

    def call(self, title, *, opened, deadline, fund):
        """opened and deadline are days relative to today."""
        today = clock.today()
        with clock.travel(timedelta(days=opened)):
            return calls.open_call(
                self.officer,
                title=title,
                description="Invented data for development and demonstration.",
                deadline=today + timedelta(days=deadline),
                budget_cap=CAP,
                total_fund=Decimal(fund),
            )

    def submit(self, call, pi, *, budget=None, coinvestigators=None, day=0):
        if coinvestigators is None:
            others = [u for u in self.researchers if u != pi]
            coinvestigators = [u.pk for u in self.rng.sample(others, self.rng.randint(0, 3))]
        topic = self.rng.choice(TOPICS)
        with clock.travel(timedelta(days=day)):
            return submission.submit(
                pi,
                call,
                title=f"A study of {topic} ({pi.full_name})",
                abstract=f"This invented proposal studies {topic} over twelve months.",
                requested_budget=budget or Decimal(self.rng.randrange(10, 91) * 100),
                coinvestigators=coinvestigators,
            )

    def accept(self, proposal):
        screening.accept(self.officer, proposal.pk)

    def assign(self, proposal, count, *, day=0, first=None, never=None):
        """Give the proposal `count` eligible reviewers, trying `first` before anyone else."""
        pool = [u for u in self.rng.sample(self.researchers, len(self.researchers)) if u != never]
        if first:
            pool.insert(0, first)
        made = []
        with clock.travel(timedelta(days=day)):
            for reviewer in pool:
                if len(made) == count:
                    break
                try:
                    made.append(assignment.assign(self.officer, proposal.pk, reviewer.pk))
                except rules.RuleViolation:
                    continue
        return made

    def review(self, task, scores, *, day=0):
        merit, feasibility, impact = scores
        with clock.travel(timedelta(days=day)):
            reviews.submit_review(
                task.reviewer,
                task.pk,
                merit=merit,
                feasibility=feasibility,
                impact=impact,
                comment="Clear aims and a workable plan; the budget needs a short justification.",
            )

    def scores_for(self, total):
        """Three (merit, feasibility, impact) rows whose nine scores add up to `total`."""
        base, extra = divmod(total, 9)
        nine = [base + (1 if i < extra else 0) for i in range(9)]
        return [nine[0:3], nine[3:6], nine[6:9]]

    def open_call(self):
        call = self.call("Seed call: open", opened=-10, deadline=30, fund=200000)
        # Boundary cases first: budget exactly at the cap, and five co-investigators.
        self.submit(call, self.pis[0], budget=CAP, coinvestigators=[])
        self.submit(call, self.pis[1], coinvestigators=[u.pk for u in self.pis[2:7]])
        for number, pi in enumerate(self.pis[2:60]):
            proposal = self.submit(call, pi)
            if number < 8:
                screening.send_back(self.officer, proposal.pk, "Add a timeline to the abstract.")
            elif number < 28:
                self.accept(proposal)
                self.assign(proposal, number % 4)  # 0 to 3 reviewers
            elif number < 31:  # withdrawing is not built; the rows exist for reports
                Proposal.objects.filter(pk=proposal.pk).update(state=State.WITHDRAWN)

    def call_in_review(self):
        call = self.call("Seed call: reviews in progress", opened=-60, deadline=-6, fund=150000)
        busy, remaining = self.researchers[-1], 4  # ends up with exactly 4 in this call
        for number, pi in enumerate(self.pis[60:110]):
            proposal = self.submit(call, pi, day=-20)
            if number < 4:
                continue  # still submitted
            if number < 8:
                screening.send_back(self.officer, proposal.pk, "The budget is not explained.")
                continue
            self.accept(proposal)
            # Assigned 11 days ago: reminder due today. 20 days ago: already late.
            day = -20 if number < 11 else -11 if number < 15 else -5
            tasks = self.assign(proposal, 3, day=day, first=busy if remaining else None, never=busy)
            remaining -= any(task.reviewer == busy for task in tasks)
            done = 3 if number >= 44 else number % 3
            if day == -20:
                done = 0
            for task, scores in zip(tasks[:done], self.scores_for(63), strict=False):
                self.review(task, scores)

    def call_ready_to_decide(self):
        # Averages 6.0 (54 of 90) and 5.89 (53), then a mix above and below the minimum.
        totals = [54, 53] + [self.rng.randrange(40, 82) for _ in range(34)]
        budgets = [Decimal(self.rng.randrange(20, 91) * 100) for _ in totals]
        eligible = sum(b for b, total in zip(budgets, totals, strict=True) if total >= 54)
        # The eligible proposals ask for exactly 1 more than the fund.
        call = self.call("Seed call: ready to decide", opened=-90, deadline=-30, fund=eligible - 1)
        for pi, total, budget in zip(self.pis[110:146], totals, budgets, strict=True):
            proposal = self.submit(call, pi, budget=budget, day=-45)
            self.accept(proposal)
            tasks = self.assign(proposal, 3, day=-28)
            for task, scores in zip(tasks, self.scores_for(total), strict=True):
                self.review(task, scores, day=-20)
        for number, pi in enumerate(self.pis[146:150]):
            proposal = self.submit(call, pi, day=-45)
            if number < 2:
                screening.send_back(self.officer, proposal.pk, "Out of the scope of this call.")


def load_calls():
    """Three calls and 150 proposals, built through the same services the API uses."""
    if Call.objects.exists():
        return False
    builder = _Builder()
    builder.open_call()
    builder.call_in_review()
    builder.call_ready_to_decide()
    return True
