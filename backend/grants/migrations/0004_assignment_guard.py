"""ADR-03: rules a CHECK cannot express, because they read other tables."""

from django.db import migrations

FORWARD = """
CREATE FUNCTION grants_assignment_guard() RETURNS trigger AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM grants_coinvestigator c
               WHERE c.proposal_id = NEW.proposal_id AND c.user_id = NEW.reviewer_id) THEN
        RAISE EXCEPTION 'a co-investigator cannot review the proposal'
            USING ERRCODE = 'check_violation';
    END IF;
    -- The copied columns must be true, or the CHECK constraints prove nothing.
    IF NOT EXISTS (SELECT 1 FROM grants_proposal p
                   WHERE p.id = NEW.proposal_id AND p.pi_id = NEW.pi_id
                     AND p.pi_department_id = NEW.pi_department_id)
       OR NOT EXISTS (SELECT 1 FROM accounts_user u
                      WHERE u.id = NEW.reviewer_id
                        AND u.department_id = NEW.reviewer_department_id) THEN
        RAISE EXCEPTION 'assignment copies do not match the proposal and reviewer'
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Only when these columns are written, so a later department transfer
-- does not block saving a review. Save assignments with update_fields.
CREATE TRIGGER grants_assignment_guard
BEFORE INSERT OR UPDATE OF proposal_id, reviewer_id, pi_id, pi_department_id,
    reviewer_department_id ON grants_assignment
FOR EACH ROW EXECUTE FUNCTION grants_assignment_guard();
"""

BACKWARD = """
DROP TRIGGER grants_assignment_guard ON grants_assignment;
DROP FUNCTION grants_assignment_guard();
"""


class Migration(migrations.Migration):
    dependencies = [("grants", "0003_assignment")]
    operations = [migrations.RunSQL(FORWARD, BACKWARD)]
