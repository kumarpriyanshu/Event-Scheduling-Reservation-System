from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status


class AuthApiTests(APITestCase):
    def test_register_and_jwt_login(self):
        # Register
        r = self.client.post('/api/auth/register/', {"username": "newuser", "email": "n@u.com", "password": "pass1234"}, format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)

        # Token obtain
        t = self.client.post(reverse('token_obtain_pair'), {"username": "newuser", "password": "pass1234"}, format='json')
        self.assertEqual(t.status_code, status.HTTP_200_OK)
        access = t.data['access']

        # Me endpoint
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        me = self.client.get('/api/auth/me/')
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data['username'], 'newuser')

from django.test import TestCase

# Create your tests here.
