from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from .models import Movie, Show, Booking
from django.urls import reverse
from django.db import transaction
from datetime import datetime, timedelta, time
import pytz
from concurrent.futures import ThreadPoolExecutor
from rest_framework_simplejwt.tokens import RefreshToken

class AuthAndBookingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', password='testpass', email='test@example.com')
        self.other_user = User.objects.create_user(username='otheruser', password='otherpass', email='other@example.com')
        
        self.movie = Movie.objects.create(title="Test Movie", duration_minutes=120)
        self.show = Show.objects.create(
            movie=self.movie,
            screen_name="Screen 1",
            date=(datetime.now(pytz.UTC) + timedelta(days=1)).date(),
            time=time(14, 0),
            total_seats=3
        )

    def get_access_token(self, username, password):
        response = self.client.post(reverse('token_obtain_pair'), {
            'username': username,
            'password': password
        }, format='json')
        if response.status_code == status.HTTP_200_OK:
            return response.data['access']
        return None

    def test_user_signup(self):
        url = reverse('register')
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'NewPass123!'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(User.objects.get(username='newuser').email, 'newuser@example.com')

    def test_user_signup_duplicate_username(self):
        url = reverse('register')
        data = {
            'username': 'testuser',
            'email': 'newemail@example.com',
            'password': 'NewPass123!'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)

    def test_user_signup_weak_password(self):
        url = reverse('register')
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'weak'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)

    def test_user_login_success(self):
        url = reverse('token_obtain_pair')
        data = {
            'username': 'testuser',
            'password': 'testpass'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertTrue(len(response.data['access']) > 0)
        self.assertTrue(len(response.data['refresh']) > 0)

    def test_user_login_invalid_credentials(self):
        url = reverse('token_obtain_pair')
        data = {
            'username': 'testuser',
            'password': 'wrongpass'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn('detail', response.data)
        self.assertEqual(response.data['detail'], 'No active account found with the given credentials')

    def test_create_booking_valid(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        url = reverse('booking-list-create', kwargs={'show_id': self.show.id})
        data = {'seat_number': 'A1'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(Booking.objects.first().seat_number, 'A1')
        self.assertEqual(Booking.objects.first().user, self.user)
        self.assertTrue(Booking.objects.first().is_active)

    def test_unauthenticated_access_denied(self):
        self.client.credentials()
        url = reverse('booking-list-create', kwargs={'show_id': self.show.id})
        data = {'seat_number': 'A1'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_prevent_double_booking(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        url = reverse('booking-list-create', kwargs={'show_id': self.show.id})
        data = {'seat_number': 'A1'}
        self.client.post(url, data, format='json')
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Seat A1 is already booked", str(response.data))

    def test_prevent_overbooking(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        url = reverse('booking-list-create', kwargs={'show_id': self.show.id})
        for i in range(3):
            self.client.post(url, {'seat_number': f'A{i+1}'}, format='json')
        response = self.client.post(url, {'seat_number': 'A4'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Show is fully booked", str(response.data))

    def test_concurrent_booking_attempts(self):
        url = reverse('booking-list-create', kwargs={'show_id': self.show.id})
        def book_seat(seat_number):
            client = APIClient()
            access_token = self.get_access_token('testuser', 'testpass')
            client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
            return client.post(url, {'seat_number': seat_number}, format='json')

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(book_seat, 'A1') for _ in range(2)]
            results = [f.result() for f in futures]

        success_count = sum(1 for r in results if r.status_code == status.HTTP_201_CREATED)
        failure_count = sum(1 for r in results if r.status_code == status.HTTP_400_BAD_REQUEST)
        self.assertEqual(success_count, 1, "Exactly one booking should succeed")
        self.assertEqual(failure_count, 1, "One booking should fail due to double booking")
        self.assertEqual(Booking.objects.filter(show=self.show, seat_number='A1', is_active=True).count(), 1)

    def test_invalid_seat_number_format(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        url = reverse('booking-list-create', kwargs={'show_id': self.show.id})
        data = {'seat_number': '12A'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Seat number must be in format like 'A1' or 'B12'", str(response.data))

    def test_cancel_booking(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        booking = Booking.objects.create(user=self.user, show=self.show, seat_number='A1', is_active=True)
        url = reverse('booking-detail', kwargs={'pk': booking.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        booking.refresh_from_db()
        self.assertFalse(booking.is_active)

        response = self.client.post(reverse('booking-list-create', kwargs={'show_id': self.show.id}), 
                                 {'seat_number': 'A1'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_cannot_cancel_other_user_booking(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        booking = Booking.objects.create(user=self.other_user, show=self.show, seat_number='A1', is_active=True)
        url = reverse('booking-detail', kwargs={'pk': booking.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("You can only cancel your own bookings", str(response.data))

    def test_user_can_only_see_own_bookings(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.get_access_token("testuser", "testpass")}')
        Booking.objects.create(user=self.user, show=self.show, seat_number='A1', is_active=True)
        Booking.objects.create(user=self.other_user, show=self.show, seat_number='A2', is_active=True)
        url = reverse('my-bookings')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['seat_number'], 'A1')