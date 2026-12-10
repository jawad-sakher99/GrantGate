"""Pure rule checks: values in, RuleViolation out. No database access."""

from decimal import ROUND_HALF_UP, Decimal


class RuleViolation(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def check_new_call(deadline, budget_cap, total_fund, today):
    if deadline <= today:
        raise RuleViolation("deadline_not_future", "The deadline must be after today.")
    if budget_cap <= 0:
        raise RuleViolation("cap_not_positive", "The budget cap must be more than zero.")
    if total_fund < budget_cap:
        raise RuleViolation("fund_below_cap", "The total fund cannot be less than the budget cap.")


def check_call_open(deadline, decided, today):
    if decided or today > deadline:
        raise RuleViolation("call_closed", "This call is closed.", 409)


MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024


def check_attachment(name, size, head):
    """head: the first bytes of the file; the name alone proves nothing."""
    if not name.lower().endswith(".pdf") or not head.startswith(b"%PDF-"):
        raise RuleViolation("not_a_pdf", "The attachment must be a PDF file.")
    if size > MAX_ATTACHMENT_BYTES:
        raise RuleViolation("file_too_large", "The attachment cannot be larger than 5 MB.")


def check_can_attach(state):
    if state not in ("submitted", "returned"):
        raise RuleViolation(
            "invalid_state", "A file can be attached only before the proposal is accepted.", 409
        )


def check_budget(requested, cap):
    if requested <= 0:
        raise RuleViolation("budget_not_positive", "The budget must be more than zero.")
    if requested > cap:
        raise RuleViolation("budget_over_cap", f"The budget cannot be more than the cap of {cap}.")


def check_coinvestigators(pi_id, ids, maximum):
    if len(ids) != len(set(ids)):
        raise RuleViolation("duplicate_coinvestigator", "A co-investigator is listed twice.")
    if pi_id in ids:
        raise RuleViolation("pi_as_coinvestigator", "The PI cannot also be a co-investigator.")
    if len(ids) > maximum:
        raise RuleViolation(
            "too_many_coinvestigators", f"At most {maximum} co-investigators are allowed."
        )


# Withdrawal (FR-13) is not built, so nothing leads to "withdrawn".
TRANSITIONS = {
    "submitted": {"under_review", "returned"},
    "returned": {"submitted"},
    "under_review": {"reviewed"},
    "reviewed": {"awarded", "declined"},
}


def check_transition(state, target):
    if target not in TRANSITIONS.get(state, ()):
        raise RuleViolation(
            "invalid_state",
            f"A proposal that is {state.replace('_', ' ')} cannot become "
            f"{target.replace('_', ' ')}.",
            409,
        )


def check_return_reason(reason):
    if not reason.strip():
        raise RuleViolation("reason_required", "Give the reason for returning the proposal.")


def reviewer_problem(
    *,
    reviewer_id,
    reviewer_department,
    pi_id,
    pi_department,
    coinvestigator_ids,
    already_assigned,
    load,
    load_limit,
):
    """(code, reason) when this reviewer cannot take this proposal, else None."""
    if reviewer_id == pi_id:
        return "reviewer_is_pi", "is the PI"
    if reviewer_id in coinvestigator_ids:
        return "reviewer_is_coinvestigator", "co-investigator"
    if reviewer_department == pi_department:
        return "same_department", "same department as PI"
    if already_assigned:
        return "already_assigned", "already assigned"
    if load >= load_limit:
        return "load_limit", "load limit reached"
    return None


def check_reviewer_count(active, maximum):
    if active >= maximum:
        raise RuleViolation("enough_reviewers", f"A proposal has at most {maximum} reviewers.", 409)


def check_scores(*scores):
    if any(not 1 <= score <= 10 for score in scores):
        raise RuleViolation("score_out_of_range", "Each score must be from 1 to 10.")


MIN_COMMENT = 50  # also in the assignment_submitted_is_complete constraint


def check_comment(comment):
    if len(comment) < MIN_COMMENT:
        raise RuleViolation(
            "comment_too_short", f"The comment needs at least {MIN_COMMENT} characters."
        )


def average_score(scores):
    """Mean of all scores, merit, feasibility and impact weighted equally, to 2 decimals."""
    return (Decimal(sum(scores)) / len(scores)).quantize(Decimal("0.01"), ROUND_HALF_UP)


def check_awards(amounts, reviewed, *, min_average, total_fund):
    """amounts: {id: award}. reviewed: {id: (requested budget, average)}. 0 means declined."""
    for pk, amount in amounts.items():
        if pk not in reviewed:
            raise RuleViolation(
                "not_reviewed", "Only reviewed proposals of this call can be awarded."
            )
        requested, average = reviewed[pk]
        if amount < 0:
            raise RuleViolation("negative_award", "An award cannot be negative.")
        if amount > requested:
            raise RuleViolation(
                "award_over_budget",
                f"An award of {amount} is more than the requested budget of {requested}.",
            )
        if amount and average < min_average:
            raise RuleViolation(
                "not_eligible", f"An average below {min_average} cannot be awarded."
            )
    total = sum(amounts.values())
    if total > total_fund:
        raise RuleViolation(
            "over_fund",
            f"The awards total {total}, more than the fund of {total_fund}. Nothing was changed.",
        )
