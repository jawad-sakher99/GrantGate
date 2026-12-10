"""E-mail wording. A failure is logged without addresses and never undoes the action."""

import logging

from django.core.mail import send_mail

log = logging.getLogger("grants.email")


def send(to, subject, body):
    """True when the message was handed to the mail server."""
    try:
        send_mail(subject, body, None, [to])
    except Exception as error:  # the SMTP error text may contain the address, so log its type only
        log.error("e-mail not sent: %s", type(error).__name__)
        return False
    return True


def review_requested(assignment):
    send(
        assignment.reviewer.email,
        "Review request: " + assignment.proposal.title,
        f'You have been asked to review the proposal "{assignment.proposal.title}".\n'
        f"Please submit your review by {assignment.due_date}.",
    )


def review_reminder(assignment):
    return send(
        assignment.reviewer.email,
        "Review reminder: " + assignment.proposal.title,
        f'Your review of "{assignment.proposal.title}" is due on {assignment.due_date}.',
    )


def review_overdue(assignment, officer_email):
    return send(
        officer_email,
        "Overdue review: " + assignment.proposal.title,
        f'The review of "{assignment.proposal.title}" by {assignment.reviewer.full_name} '
        f"was due on {assignment.due_date} and has not been submitted.",
    )


def decision_made(proposal):
    if proposal.state == "awarded":
        outcome = f"was awarded {proposal.awarded_amount}"
    elif proposal.state == "declined":
        outcome = "was declined"
    else:
        outcome = "was not considered, because it had not been accepted for review"
    return send(
        proposal.pi.email,
        "Decision on your proposal: " + proposal.title,
        f'Your proposal "{proposal.title}" {outcome}. Sign in to GrantGate for details.',
    )
