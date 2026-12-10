"""Import departments from the HR directory CSV (FR-17). Safe to repeat."""

import csv
import io

from django.db import IntegrityError, transaction

import audit
from accounts.models import Department, User
from grants import rules

COLUMNS = ["email", "department_code", "department_name"]


@transaction.atomic
def import_departments(actor, text):
    """Returns {"updated_users", "changed_departments", "skipped": [{"line", "reason"}]}."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if [name.strip() for name in reader.fieldnames or []] != COLUMNS:
        raise rules.RuleViolation("bad_header", f"The first line must be: {','.join(COLUMNS)}")
    reader.fieldnames = COLUMNS
    result = {"updated_users": 0, "changed_departments": 0, "skipped": []}
    for row in reader:
        reason = _apply(actor, row, result)
        if reason:
            result["skipped"].append({"line": reader.line_num, "reason": reason})
    return result


def _apply(actor, row, result):
    """Apply one row; the returned text says why it was skipped."""
    email, code, name = ((row[column] or "").strip() for column in COLUMNS)
    if not (email and code and name) or None in row:
        return "the row needs exactly three values"
    if len(code) > 20 or len(name) > 200:
        return "department code or name is too long"
    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        return f"unknown user {email}"
    try:
        with transaction.atomic():
            department = Department.objects.filter(code=code).first()
            if department is None:
                department = Department.objects.create(code=code, name=name)
                _changed(actor, department, "department.created", result)
            elif department.name != name:
                department.name = name
                department.save(update_fields=["name"])
                _changed(actor, department, "department.renamed", result)
    except IntegrityError:
        return f"another department is already called {name}"
    if user.department_id != department.pk:
        user.department = department
        user.save(update_fields=["department"])
        audit.record(actor, "user.department_changed", user, {"department": code})
        result["updated_users"] += 1
    return None


def _changed(actor, department, action, result):
    audit.record(actor, action, department, {"code": department.code, "name": department.name})
    result["changed_departments"] += 1
