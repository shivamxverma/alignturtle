from django.db import models

class User(models.Model):
    user_uuid = models.CharField(max_length=100, unique=True)
    username = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)
    

class Movie(models.Model):
    movie_uuid = models.CharField(max_length=100, unique=True)
    title = models.CharField(max_length=200)
    duration_minutes = models.IntegerField()
    
    def __str__(self):
        return self.title


class Show(models.Model):
    show_uuid = models.CharField(max_length=100, unique=True)
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    screen_name = models.DateTimeField()
    date_time = models.DateTimeField()
    total_seats = models.IntegerField()
    
class Booking(models.Model):
    booking_uuid = models.CharField(max_length=100, unique=True)
    show = models.ForeignKey(Show, on_delete=models.CASCADE)
    user_name = models.CharField(max_length=100)
    seats_booked = models.IntegerField()
    booking_status = models.CharField(max_length=50)
    booking_time = models.DateTimeField(auto_now_add=True)