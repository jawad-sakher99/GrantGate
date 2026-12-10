from rest_framework import serializers

from grants import clock
from grants.models import Call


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
