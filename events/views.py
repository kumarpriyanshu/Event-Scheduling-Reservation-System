from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import EventForm
from .models import Event, Reservation


def event_list_view(request):
    events = Event.objects.all().select_related('creator')
    return render(request, 'events/event_list.html', {"events": events})


def event_detail_view(request, pk: int):
    event = get_object_or_404(Event.objects.select_related('creator'), pk=pk)
    user_reservation = None
    if request.user.is_authenticated:
        user_reservation = Reservation.objects.filter(event=event, user=request.user).first()
    return render(
        request,
        'events/event_detail.html',
        {
            "event": event,
            "available": event.available_slots,
            "user_reservation": user_reservation,
            "attendees": event.reservations.select_related('user'),
        },
    )


@login_required
def event_create_view(request):
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event: Event = form.save(commit=False)
            event.creator = request.user
            event.save()
            messages.success(request, 'Event created.')
            return redirect('events:event_detail', pk=event.pk)
    else:
        form = EventForm()
    return render(request, 'events/event_form.html', {"form": form})


@login_required
def event_update_view(request, pk: int):
    event = get_object_or_404(Event, pk=pk)
    if event.creator != request.user:
        raise Http404()
    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, 'Event updated.')
            return redirect('events:event_detail', pk=event.pk)
    else:
        form = EventForm(instance=event)
    return render(request, 'events/event_form.html', {"form": form, "event": event})


@login_required
def event_delete_view(request, pk: int):
    event = get_object_or_404(Event, pk=pk)
    if event.creator != request.user:
        raise Http404()
    if request.method == 'POST':
        event.delete()
        messages.info(request, 'Event deleted.')
        return redirect('events:event_list')
    return render(request, 'events/event_confirm_delete.html', {"event": event})


@login_required
def reserve_event_view(request, pk: int):
    event = get_object_or_404(Event, pk=pk)
    try:
        Reservation.create_reservation_safely(event_id=event.id, user_id=request.user.id)
        messages.success(request, 'Reservation confirmed!')
    except ValueError as e:
        messages.error(request, str(e))
    return redirect('events:event_detail', pk=pk)


@login_required
def cancel_reservation_view(request, pk: int):
    event = get_object_or_404(Event, pk=pk)
    Reservation.objects.filter(event=event, user=request.user).delete()
    messages.info(request, 'Reservation canceled.')
    return redirect('events:event_detail', pk=pk)

