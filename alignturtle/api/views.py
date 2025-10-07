# api/views.py

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, PermissionDenied
# --- Import what we need for manual protection ---
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from .models import Movie, Show, Booking
from .serializers import MovieSerializer, ShowSerializer, BookingSerializer, UserSerializer
import re
from .utils import get_user_from_token
from rest_framework.views import APIView


class TokenVerificationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        token_to_check = request.data.get("token")
        if not token_to_check:
            return Response({"error": "Token not provided"}, status=400)
        user = get_user_from_token(token_to_check)
        if user:
            return Response({"message": f"Token is valid for user: {user.username}"})
        else:
            return Response({"message": "Token is invalid or expired."}, status=401)


class RegisterView(generics.CreateAPIView):
    """Register a new user. (Public)"""
    serializer_class = UserSerializer
    permission_classes = [AllowAny]


# --- Movie and Show Management Views ---

class MovieListCreate(generics.ListCreateAPIView):
    """List all movies (for any authenticated user) or create a new movie (admin only)."""
    queryset = Movie.objects.all().order_by('title')
    serializer_class = MovieSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['title']
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAuthenticated()]
        return [IsAdminUser()]


class MovieDetail(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a movie instance. (Admin only)"""
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line
    permission_classes = [IsAdminUser]


class ShowListCreate(generics.ListCreateAPIView):
    """List or create shows for a movie. (Admin only)"""
    serializer_class = ShowSerializer
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        movie_id = self.kwargs['movie_id']
        return Show.objects.filter(movie_id=movie_id).order_by('date_time')

    def perform_create(self, serializer):
        movie = get_object_or_404(Movie, id=self.kwargs['movie_id'])
        serializer.save(movie=movie)


# --- User-Facing Views ---

class MovieShowList(generics.ListAPIView):
    """List all available shows for a given movie. (For any authenticated user)"""
    serializer_class = ShowSerializer
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        movie_id = self.kwargs['movie_id']
        return Show.objects.filter(movie_id=movie_id).order_by('date_time')


class BookShowView(generics.CreateAPIView):
    """Book a seat for a specific show. (For any authenticated user)"""
    serializer_class = BookingSerializer
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        show = get_object_or_404(Show, id=self.kwargs['show_id'])
        seat_number = self.request.data.get('seat_number')
        if not seat_number or not re.match(r'^[A-Z]\d{1,2}$', seat_number):
            raise ValidationError("Seat number must be in a valid format (e.g., 'A1', 'C12').")
        with transaction.atomic():
            show_for_update = Show.objects.select_for_update().get(id=show.id)
            active_bookings = show_for_update.bookings.filter(status=Booking.BookingStatus.BOOKED).count()
            if active_bookings >= show_for_update.total_seats:
                raise ValidationError("This show is fully booked.")
            if show_for_update.bookings.filter(seat_number=seat_number, status=Booking.BookingStatus.BOOKED).exists():
                raise ValidationError(f"Seat {seat_number} is already booked for this show.")
            serializer.save(user=self.request.user, show=show)


class MyBookingsListView(generics.ListAPIView):
    """List all bookings for the currently logged-in user."""
    serializer_class = BookingSerializer
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).order_by('-created_at')


class CancelBookingView(generics.GenericAPIView):
    """Cancel a specific booking via a POST request."""
    serializer_class = BookingSerializer
    authentication_classes = [JWTAuthentication]  # <-- FIX: Added this line
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        booking_id = self.kwargs['booking_id']
        booking = get_object_or_404(Booking, id=booking_id)
        if booking.user != request.user:
            raise PermissionDenied("You do not have permission to cancel this booking.")
        if booking.status == Booking.BookingStatus.CANCELLED:
            return Response({"detail": "This booking has already been cancelled."}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = Booking.BookingStatus.CANCELLED
        booking.save()
        serializer = self.get_serializer(booking)
        return Response(serializer.data, status=status.HTTP_200_OK)