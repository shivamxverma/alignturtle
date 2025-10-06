from rest_framework import generics, status
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.response import Response
from django.db import transaction, DatabaseError
from django.core.exceptions import ObjectDoesNotExist
from .models import Movie, Show, Booking
from .serializers import MovieSerializer, ShowSerializer, BookingSerializer, UserSerializer
from rest_framework.permissions import IsAuthenticated, AllowAny
import time
import re

class RegisterView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        try:
            serializer.save()
        except Exception as e:
            raise ValidationError(f"Failed to create user: {str(e)}")

class MovieListCreate(generics.ListCreateAPIView):
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        try:
            serializer.save()
        except Exception as e:
            raise ValidationError(f"Failed to create movie: {str(e)}")

class MovieDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_update(self, serializer):
        try:
            serializer.save()
        except Exception as e:
            raise ValidationError(f"Failed to update movie: {str(e)}")
             
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except Exception as e:
            raise ValidationError(f"Failed to delete movie: {str(e)}")

class ShowListCreate(generics.ListCreateAPIView):
    queryset = Show.objects.all()
    serializer_class = ShowSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        movie_id = self.kwargs.get('movie_id')
        if movie_id:
            return Show.objects.filter(movie_id=movie_id)
        return Show.objects.all()

    def perform_create(self, serializer):
        try:
            movie_id = self.kwargs.get('movie_id')
            if not Movie.objects.filter(id=movie_id).exists():
                raise ValidationError("Invalid movie ID")
            serializer.save(movie_id=movie_id)
        except Exception as e:
            raise ValidationError(f"Failed to create show: {str(e)}")

class ShowDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Show.objects.all()
    serializer_class = ShowSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        movie_id = self.kwargs.get('movie_id')
        if movie_id:
            return Show.objects.filter(movie_id=movie_id)
        return Show.objects.all()

    def perform_update(self, serializer):
        try:
            serializer.save()
        except Exception as e:
            raise ValidationError(f"Failed to update show: {str(e)}")
             
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except Exception as e:
            raise ValidationError(f"Failed to delete show: {str(e)}")

class BookingListCreate(generics.ListCreateAPIView):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        max_retries = 3
        retry_delay = 0.1

        for attempt in range(max_retries):
            try:
                with transaction.atomic():
                    show_id = self.kwargs.get('show_id')
                    try:
                        show = Show.objects.select_for_update().get(id=show_id)
                    except ObjectDoesNotExist:
                        raise ValidationError("Show does not exist")

                    seat_number = serializer.validated_data.get('seat_number')
                    if not re.match(r'^[A-Z]\d+$', seat_number):
                        raise ValidationError("Seat number must be in format like 'A1' or 'B12'")

                    if Booking.objects.filter(show=show, seat_number=seat_number, is_active=True).exists():
                        raise ValidationError(f"Seat {seat_number} is already booked")

                    active_bookings = Booking.objects.filter(show=show, is_active=True).count()
                    if active_bookings >= show.total_seats:
                        raise ValidationError("Show is fully booked")

                    serializer.save(user=self.request.user, show=show)
                    return
            except DatabaseError as e:
                if attempt == max_retries - 1:
                    raise ValidationError(f"Failed to book seat after {max_retries} attempts: {str(e)}")
                time.sleep(retry_delay)
            except ValidationError as e:
                raise
            except Exception as e:
                raise ValidationError(f"Failed to create booking: {str(e)}")

class BookingDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        try:
            if self.get_object().user != self.request.user:
                raise PermissionDenied("You can only update your own bookings")
            serializer.save()
        except Exception as e:
            raise ValidationError(f"Failed to update booking: {str(e)}")

    def perform_destroy(self, instance):
        try:
            if instance.user != self.request.user:
                raise PermissionDenied("You can only cancel your own bookings")
            with transaction.atomic():
                instance.is_active = False
                instance.save()
        except Exception as e:
            raise ValidationError(f"Failed to cancel booking: {str(e)}")