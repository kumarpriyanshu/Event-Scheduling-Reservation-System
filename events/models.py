from django.conf import settings
from django.db import models, transaction
from django.db.models import F
from django.utils import timezone


class Event(models.Model):
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_events')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_time']

    def __str__(self) -> str:
        return f"{self.title} ({self.start_time:%Y-%m-%d %H:%M})"

    @property
    def reserved_count(self) -> int:
        return self.reservations.count()

    @property
    def available_slots(self) -> int:
        return max(0, self.capacity - self.reservations.count())


class Reservation(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reservations')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reservations')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('event', 'user')
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.user} -> {self.event}"

    @staticmethod
    def create_reservation_safely(event_id: int, user_id: int) -> 'Reservation':
        """Concurrency-safe booking using SELECT ... FOR UPDATE.

        Prevents overbooking and duplicate reservations under race conditions.
        """
        with transaction.atomic():
            # Lock the event row for update to prevent concurrent capacity checks
            locked_event = Event.objects.select_for_update().get(id=event_id)

            # Prevent duplicate reservation
            if Reservation.objects.filter(event_id=event_id, user_id=user_id).exists():
                raise ValueError('You have already reserved this event.')

            # Capacity check under the lock
            current_reserved = Reservation.objects.filter(event_id=event_id).count()
            if current_reserved >= locked_event.capacity:
                raise ValueError('This event is already full.')

            reservation = Reservation.objects.create(event_id=event_id, user_id=user_id)
            return reservation

