from django.urls import path
from .views import (
    RegisterView,
    MovieListCreate, MovieDetail,
    ShowListCreate, MovieShowList,
    BookShowView, MyBookingsListView, CancelBookingView,
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('signup/', RegisterView.as_view(), name='signup'),
    path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('movies/', MovieListCreate.as_view(), name='movie-list-create'),
    path('movies/<uuid:pk>/', MovieDetail.as_view(), name='movie-detail'),
    path('movies/<uuid:movie_id>/shows/manage/', ShowListCreate.as_view(), name='show-list-create-admin'),

    path('movies/<uuid:movie_id>/shows/', MovieShowList.as_view(), name='movie-show-list'),
    path('shows/<uuid:show_id>/book/', BookShowView.as_view(), name='book-show'),
    path('my-bookings/', MyBookingsListView.as_view(), name='my-bookings'),
    path('bookings/<uuid:booking_id>/cancel/', CancelBookingView.as_view(), name='cancel-booking'),
]