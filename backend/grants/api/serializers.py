from rest_framework import serializers

from grants import clock
from grants.models import Assignment, Call, PiReview, Proposal


class CallInput(serializers.Serializer):
    """Types only; the rules are in grants.rules."""

    title = serializers.CharField(max_length=200)
    description = serializers.CharField(max_length=5000, required=False, allow_blank=True)
    deadline = serializers.DateField()
    budget_cap = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_fund = serializers.DecimalField(max_digits=12, decimal_places=2)


class CallOutput(serializers.ModelSerializer):
    is_open = serializers.SerializerMethodField()

    class Meta:
        model = Call
        fields = [
            "id",
            "title",
            "description",
            "deadline",
            "budget_cap",
            "total_fund",
            "max_coinvestigators",
            "decided",
            "is_open",
        ]

    def get_is_open(self, call):
        return not call.decided and clock.today() <= call.deadline


class ProposalInput(serializers.Serializer):
    title = serializers.CharField(max_length=300)
    abstract = serializers.CharField(max_length=5000)
    requested_budget = serializers.DecimalField(max_digits=12, decimal_places=2)
    coinvestigators = serializers.ListField(child=serializers.IntegerField(), required=False)


class PersonOutput(serializers.Serializer):
    id = serializers.IntegerField()
    full_name = serializers.CharField()
    department = serializers.CharField(source="department.name")


class ProposalOutput(serializers.ModelSerializer):
    """Seen by the PI team too, so it must never carry anything about reviewers."""

    call_title = serializers.CharField(source="call.title")
    pi = PersonOutput()
    coinvestigators = serializers.SerializerMethodField()
    is_mine = serializers.SerializerMethodField()
    is_coinvestigator = serializers.SerializerMethodField()
    has_attachment = serializers.BooleanField(source="attachment", read_only=True)

    class Meta:
        model = Proposal
        fields = [
            "has_attachment",
            "id",
            "call",
            "call_title",
            "title",
            "abstract",
            "requested_budget",
            "state",
            "awarded_amount",
            "return_reason",
            "submitted_at",
            "pi",
            "coinvestigators",
            "is_mine",
            "is_coinvestigator",
        ]

    def get_coinvestigators(self, proposal):
        return PersonOutput([c.user for c in proposal.coinvestigators.all()], many=True).data

    def get_is_mine(self, proposal):
        return proposal.pi_id == self.context["request"].user.pk

    def get_is_coinvestigator(self, proposal):
        user = self.context["request"].user.pk
        return any(c.user_id == user for c in proposal.coinvestigators.all())


class ReturnInput(serializers.Serializer):
    reason = serializers.CharField(max_length=2000, allow_blank=True, required=False, default="")


class AssignInput(serializers.Serializer):
    reviewer = serializers.IntegerField()


class AssignmentForOfficer(serializers.ModelSerializer):
    """Names the reviewer, so it is for the research officer only."""

    reviewer = serializers.CharField(source="reviewer.full_name")

    class Meta:
        model = Assignment
        fields = ["id", "reviewer", "due_date", "status"]


class ReviewInput(serializers.Serializer):
    merit = serializers.IntegerField()
    feasibility = serializers.IntegerField()
    impact = serializers.IntegerField()
    comment = serializers.CharField(max_length=5000, allow_blank=True)


class ReviewTask(serializers.ModelSerializer):
    """What a reviewer sees: their own work and the proposal, nothing about other reviewers."""

    proposal_title = serializers.CharField(source="proposal.title")
    has_attachment = serializers.SerializerMethodField()

    def get_has_attachment(self, assignment):
        return bool(assignment.proposal.attachment)

    abstract = serializers.CharField(source="proposal.abstract")
    requested_budget = serializers.DecimalField(
        source="proposal.requested_budget", max_digits=12, decimal_places=2
    )

    class Meta:
        model = Assignment
        fields = [
            "id",
            "proposal",
            "has_attachment",
            "proposal_title",
            "abstract",
            "requested_budget",
            "due_date",
            "status",
            "merit",
            "feasibility",
            "impact",
            "comment",
        ]


class DecisionInput(serializers.Serializer):
    awards = serializers.DictField(
        child=serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0),
        required=False,
    )

    def validate_awards(self, awards):
        try:
            return {int(key): amount for key, amount in awards.items()}
        except ValueError as error:
            raise serializers.ValidationError("Keys must be proposal ids.") from error


class PiReviewOutput(serializers.ModelSerializer):
    """Exactly these five fields (AC-11.3)."""

    class Meta:
        model = PiReview
        fields = ["review_number", "merit", "feasibility", "impact", "comment"]


class ImportInput(serializers.Serializer):
    csv = serializers.CharField(max_length=1_000_000, trim_whitespace=False)
