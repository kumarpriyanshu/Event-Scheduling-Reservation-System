from django.contrib import admin

from .models import Event, Reservation


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "start_time", "end_time", "creator", "capacity")
    search_fields = ("title", "description", "creator__username")
    list_filter = ("start_time", "end_time")


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("event", "user", "created_at")
    search_fields = ("event__title", "user__username")
    list_filter = ("created_at",)

