from django.urls import path
from .views import (
    RegisterView,
    MovieListCreate, MovieDetail,
    ShowListCreate, ShowDetail,
    BookingListCreate, BookingDetail
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('api/register/', RegisterView.as_view(), name='register'),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('movies/', MovieListCreate.as_view(), name='movie-list-create'),
    path('movies/<int:pk>/', MovieDetail.as_view(), name='movie-detail'),
    path('movies/<int:movie_id>/shows/', ShowListCreate.as_view(), name='show-list-create'),
    path('movies/<int:movie_id>/shows/<int:pk>/', ShowDetail.as_view(), name='show-detail'),
    path('shows/<int:show_id>/book/', BookingListCreate.as_view(), name='booking-list-create'),
    path('my-bookings/', BookingListCreate.as_view(), name='my-bookings'),
    path('bookings/<int:pk>/cancel/', BookingDetail.as_view(), name='booking-detail'),
]