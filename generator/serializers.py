from rest_framework import serializers

from .services import MAX_COUNT, MAX_LENGTH, MIN_LENGTH, PasswordPolicy, PasswordPolicyError


class GenerateRequestSerializer(serializers.Serializer):
    length = serializers.IntegerField(min_value=MIN_LENGTH, max_value=MAX_LENGTH, default=16)
    uppercase = serializers.BooleanField(default=True)
    lowercase = serializers.BooleanField(default=True)
    digits = serializers.BooleanField(default=True)
    special = serializers.BooleanField(default=True)
    exclude_ambiguous = serializers.BooleanField(default=False)
    count = serializers.IntegerField(min_value=1, max_value=MAX_COUNT, default=1)

    def validate(self, attrs):
        policy = PasswordPolicy(**{k: v for k, v in attrs.items() if k != "count"})
        try:
            policy.validate()
        except PasswordPolicyError as exc:
            raise serializers.ValidationError({"non_field_errors": [str(exc)]}) from exc
        attrs["policy"] = policy
        return attrs


class StrengthSerializer(serializers.Serializer):
    entropy_bits = serializers.FloatField()
    level = serializers.ChoiceField(choices=["weak", "medium", "strong", "very_strong"])
    label = serializers.CharField()
    score = serializers.IntegerField()


class GenerateResponseSerializer(serializers.Serializer):
    passwords = serializers.ListField(child=serializers.CharField())
    pool_size = serializers.IntegerField()
    strength = StrengthSerializer()
