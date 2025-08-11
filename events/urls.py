from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    path('', views.event_list_view, name='event_list'),
    path('events/create/', views.event_create_view, name='event_create'),
    path('events/<int:pk>/', views.event_detail_view, name='event_detail'),
    path('events/<int:pk>/edit/', views.event_update_view, name='event_update'),
    path('events/<int:pk>/delete/', views.event_delete_view, name='event_delete'),
    path('events/<int:pk>/reserve/', views.reserve_event_view, name='event_reserve'),
    path('events/<int:pk>/cancel/', views.cancel_reservation_view, name='reservation_cancel'),
]


