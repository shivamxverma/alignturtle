# Movie Ticket Booking API

This is a backend system for a movie ticket booking application built with Django and Django REST Framework. It provides a complete API for user authentication, movie and show management, and seat booking functionalities.

---
## Features

* **JWT Authentication:** Secure user signup and login using JSON Web Tokens.
* **Movie & Show Management:** Admin-only endpoints to add, update, and delete movies and their showtimes.
* **Seat Booking:** Authenticated users can book available seats for a specific show.
* **Booking Management:** Users can view their own bookings and cancel them.
* **Robust Booking Logic:** Prevents double-booking of seats and overbooking of shows.
* **Search & Pagination:** Movie lists are searchable by title and paginated for efficiency.
* **API Documentation:** Integrated Swagger UI for interactive API documentation and testing.

---
## API Endpoints

| Method | Endpoint                             | Description                                  | Authentication |
| :----- | :----------------------------------- | :------------------------------------------- | :------------- |
| `POST` | `/api/signup/`                       | Register a new user.                         | Public         |
| `POST` | `/api/login/`                        | Authenticate and receive JWT tokens.         | Public         |
| `GET`  | `/api/movies/`                       | List all movies (paginated & searchable).    | User           |
| `POST` | `/api/movies/`                       | Create a new movie.                          | Admin          |
| `GET`  | `/api/movies/<id>/shows/`            | List all shows for a movie.                  | User           |
| `POST` | `/api/shows/<id>/book/`              | Book a seat for a show.                      | User           |
| `GET`  | `/api/my-bookings/`                  | List all bookings for the logged-in user.    | User           |
| `POST` | `/api/bookings/<id>/cancel/`         | Cancel a booking.                            | User           |
| `GET`  | `/swagger/`                          | Interactive API documentation.               | Public         |

---
## Setup and Installation

Follow these steps to run the project locally.

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/shivamxverma/alignturtle.git
    cd alignturtle
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    # For macOS/Linux
    python3 -m venv venv
    source venv/bin/activate

    # For Windows
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run database migrations:**
    ```bash
    python manage.py migrate
    ```

5.  **Create a superuser (for admin access):**
    ```bash
    python manage.py createsuperuser
    ```

6.  **Run the development server:**
    ```bash
    python manage.py runserver
    ```
    The API will be available at `http://127.0.0.1:8000/`.

---
## How to Use

1.  Register a new user via the `/api/signup/` endpoint.
2.  Log in via `/api/login/` to get an `access` token.
3.  For all protected endpoints, include the token in the request header:
    `Authorization: Bearer <your_access_token>`