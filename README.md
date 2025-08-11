# Activities Platform (Django + DRF)

An API backend for creating events (workshops, consultations, sports, etc.), managing capacity, and allowing users to reserve slots safely under concurrency.

## Model Schema

```mermaid
classDiagram
    class User
    class Event {
      +id: int
      +creator: User [FK]
      +title: str
      +description: text
      +start_time: datetime
      +end_time: datetime
      +capacity: int
      +created_at: datetime
      +updated_at: datetime
      +reserved_count(): int
      +available_slots(): int
    }
    class Reservation {
      +id: int
      +event: Event [FK]
      +user: User [FK]
      +created_at: datetime
    }

    User <|.. Event : creator
    Event "1" o-- "*" Reservation : reservations
    User "1" o-- "*" Reservation : reservations
```

- `Event` belongs to a creator (`auth.User`).
- `Reservation` links users to events and is unique per (event, user).

## API Endpoints

- Auth
  - POST `/api/auth/register/` — Register new user. Public.
  - POST `/api/auth/token/` — Obtain JWT pair. Public.
  - POST `/api/auth/token/refresh/` — Refresh access token. Public.
  - GET `/api/auth/me/` — Current user profile. JWT required.
- Events
  - GET `/api/events/` — List events. Public.
  - POST `/api/events/` — Create event. JWT required.
  - GET `/api/events/{id}/` — Event details. Public.
  - PATCH/PUT `/api/events/{id}/` — Update event. Owner only.
  - DELETE `/api/events/{id}/` — Delete event. Owner only.
  - POST `/api/events/{id}/reserve/` — Reserve a slot. JWT required.
  - DELETE `/api/events/{id}/cancel/` — Cancel own reservation. JWT required.
  - GET `/api/events/{id}/attendees/` — List reservations. Owner only.
- My reservations
  - GET `/api/my/reservations/` — List current user’s reservations. JWT required.

Error responses use standard HTTP codes (400, 401, 403, 404) with `{ "detail": "..." }` payloads.

## Setup & Run

- Requirements
  - Python 3.10+

- Install
  ```bash
  pip3 install -r requirements.txt  # if provided
  # or install main deps directly
  pip3 install django djangorestframework djangorestframework-simplejwt drf-spectacular
  ```

- Migrate and run
  ```bash
  python3 manage.py migrate
  python3 manage.py runserver
  ```

- Swagger/OpenAPI docs
  - Schema: `/api/schema/`
  - Swagger UI: `/api/docs/`
  - Redoc: `/api/redoc/`

## Testing

Run unit tests:
```bash
python3 manage.py test
```



## Design Choices

- Data modeling
  - `Event` stores scheduling and capacity; `Reservation` is a join with unique constraint `(event, user)` to prevent duplicates.
  - Creator ownership enforced via custom permission (`IsOwnerOrReadOnly`).
- Concurrency handling
  - `Reservation.create_reservation_safely()` uses `transaction.atomic()` and `select_for_update()` on the `Event` row, then checks duplicates and capacity under the lock before creating the reservation. This prevents overbooking under concurrent requests on databases supporting row locks.
- Error management
  - Validation errors return 400 with field-level messages (e.g., capacity > 0, end after start).
  - Business rule violations return clear 400 messages (full event, duplicate booking).
  - Unauthorized/forbidden actions return 401/403 respectively.

## Notes

- Default permissions allow read to unauthenticated clients and write to authenticated clients, with owner-only modifications on events.
- JWT tokens are configured with short-lived access and refresh tokens.


