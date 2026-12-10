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
