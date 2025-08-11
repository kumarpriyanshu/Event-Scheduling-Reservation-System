from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from unittest import skipIf
import threading

from .models import Event, Reservation


class EventApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='alice', password='pass1234')
        self.creator = User.objects.create_user(username='bob', password='pass1234')

        # Obtain tokens
        token_resp = self.client.post(reverse('token_obtain_pair'), {"username": "alice", "password": "pass1234"}, format='json')
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        self.alice_access = token_resp.data['access']

        token_resp2 = self.client.post(reverse('token_obtain_pair'), {"username": "bob", "password": "pass1234"}, format='json')
        self.assertEqual(token_resp2.status_code, status.HTTP_200_OK)
        self.bob_access = token_resp2.data['access']

    def auth(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_create_list_detail_event(self):
        # Create
        self.auth(self.bob_access)
        payload = {
            "title": "Yoga",
            "description": "Morning session",
            "start_time": "2030-01-01T09:00:00Z",
            "end_time": "2030-01-01T10:00:00Z",
            "capacity": 5,
        }
        resp = self.client.post('/api/events/', payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        event_id = resp.data['id']

        # List (anon permitted)
        self.client.credentials()
        list_resp = self.client.get('/api/events/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(list_resp.data), 1)

        # Detail
        detail = self.client.get(f'/api/events/{event_id}/')
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data['title'], 'Yoga')

    def test_permissions_update_delete_only_owner(self):
        self.auth(self.bob_access)
        resp = self.client.post('/api/events/', {
            "title": "Run",
            "description": "",
            "start_time": "2030-01-01T09:00:00Z",
            "end_time": "2030-01-01T10:00:00Z",
            "capacity": 3,
        }, format='json')
        event_id = resp.data['id']

        # Alice cannot update
        self.auth(self.alice_access)
        upd = self.client.patch(f'/api/events/{event_id}/', {"title": "Run+"}, format='json')
        self.assertEqual(upd.status_code, status.HTTP_403_FORBIDDEN)

        # Owner can update
        self.auth(self.bob_access)
        upd2 = self.client.patch(f'/api/events/{event_id}/', {"title": "Run+"}, format='json')
        self.assertEqual(upd2.status_code, status.HTTP_200_OK)

        # Non-owner cannot delete
        self.auth(self.alice_access)
        del_resp = self.client.delete(f'/api/events/{event_id}/')
        self.assertEqual(del_resp.status_code, status.HTTP_403_FORBIDDEN)

        # Owner can delete
        self.auth(self.bob_access)
        del_resp2 = self.client.delete(f'/api/events/{event_id}/')
        self.assertEqual(del_resp2.status_code, status.HTTP_204_NO_CONTENT)

    def test_reserve_cancel_duplicate_and_full(self):
        # Create event by bob
        self.auth(self.bob_access)
        event = self.client.post('/api/events/', {
            "title": "Consult",
            "description": "",
            "start_time": "2030-01-01T09:00:00Z",
            "end_time": "2030-01-01T10:00:00Z",
            "capacity": 1,
        }, format='json').data

        event_id = event['id']

        # Alice reserves
        self.auth(self.alice_access)
        r1 = self.client.post(f'/api/events/{event_id}/reserve/')
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)

        # Duplicate prevented
        r2 = self.client.post(f'/api/events/{event_id}/reserve/')
        self.assertEqual(r2.status_code, status.HTTP_400_BAD_REQUEST)

        # Bob cannot reserve now (full)
        self.auth(self.bob_access)
        r3 = self.client.post(f'/api/events/{event_id}/reserve/')
        self.assertEqual(r3.status_code, status.HTTP_400_BAD_REQUEST)

        # Alice cancels
        self.auth(self.alice_access)
        c1 = self.client.delete(f'/api/events/{event_id}/cancel/')
        self.assertEqual(c1.status_code, status.HTTP_204_NO_CONTENT)

        # Now Bob can reserve
        self.auth(self.bob_access)
        r4 = self.client.post(f'/api/events/{event_id}/reserve/')
        self.assertEqual(r4.status_code, status.HTTP_201_CREATED)


@skipIf('sqlite3' in settings.DATABASES['default']['ENGINE'], 'SQLite lacks row-level locking; skip concurrency test')
class ConcurrencyReservationTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.client = APIClient()
        self.creator = User.objects.create_user(username='creator', password='pass1234')
        # Create event directly in DB
        self.event = Event.objects.create(
            creator=self.creator,
            title='High load',
            description='',
            start_time='2030-01-01T00:00:00Z',
            end_time='2030-01-01T01:00:00Z',
            capacity=3,
        )

        # Create N users and token per user
        self.users = []
        self.tokens = []
        for i in range(10):
            u = User.objects.create_user(username=f'u{i}', password='pass1234')
            self.users.append(u)
            token_resp = APIClient().post(reverse('token_obtain_pair'), {"username": u.username, "password": "pass1234"}, format='json')
            self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
            self.tokens.append(token_resp.data['access'])

    def reserve_with_token(self, token, results, idx):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = c.post(f'/api/events/{self.event.id}/reserve/')
        results[idx] = resp.status_code

    def test_concurrent_reservations_do_not_overbook(self):
        results = [None] * len(self.tokens)
        threads = []
        for idx, token in enumerate(self.tokens):
            t = threading.Thread(target=self.reserve_with_token, args=(token, results, idx))
            threads.append(t)
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        created = results.count(status.HTTP_201_CREATED)
        self.assertEqual(created, self.event.capacity)
        self.assertEqual(Reservation.objects.filter(event=self.event).count(), self.event.capacity)

# Create your tests here.
