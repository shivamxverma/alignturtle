# your_app/serializers.py

from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Movie, Show, Booking

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']
        extra_kwargs = {
            'password': {'write_only': True},
        }

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password']
        )
        return user

# 1. CREATE a new, simple serializer just for nesting
class UserSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']

class MovieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Movie
        fields = ['id', 'title', 'duration_minutes']

class ShowSerializer(serializers.ModelSerializer):
    movie = MovieSerializer(read_only=True)
    movie_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Show
        fields = ['id', 'movie', 'movie_id', 'screen_name', 'date_time', 'total_seats']

class BookingSerializer(serializers.ModelSerializer):
    # 2. USE the new simple serializer here
    user = UserSimpleSerializer(read_only=True) # <-- CORRECTED
    show = ShowSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = ['id', 'show', 'user', 'seat_number', 'status', 'created_at']
        read_only_fields = ['user', 'created_at', 'status']