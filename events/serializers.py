from django.utils import timezone
from rest_framework import serializers

from .models import Event, Reservation


class EventSerializer(serializers.ModelSerializer):
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    reserved_count = serializers.IntegerField(read_only=True)
    available_slots = serializers.IntegerField(read_only=True)

    class Meta:
        model = Event
        fields = [
            'id',
            'creator',
            'creator_username',
            'title',
            'description',
            'start_time',
            'end_time',
            'capacity',
            'reserved_count',
            'available_slots',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['creator', 'created_at', 'updated_at']

    def validate(self, attrs):
        start = attrs.get('start_time', getattr(self.instance, 'start_time', None))
        end = attrs.get('end_time', getattr(self.instance, 'end_time', None))
        capacity = attrs.get('capacity', getattr(self.instance, 'capacity', None))
        if start and end and end <= start:
            raise serializers.ValidationError({'end_time': 'End time must be after start time.'})
        if capacity is not None and capacity <= 0:
            raise serializers.ValidationError({'capacity': 'Capacity must be greater than zero.'})
        return attrs

    def create(self, validated_data):
        request = self.context['request']
        validated_data['creator'] = request.user
        return super().create(validated_data)


class ReservationSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Reservation
        fields = ['id', 'event', 'user', 'user_username', 'created_at']
        read_only_fields = ['user', 'created_at']

