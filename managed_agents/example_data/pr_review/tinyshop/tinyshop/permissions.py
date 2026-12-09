"""Who may do what."""

from tinyshop.models import Order, User

STAFF_ROLES = ("staff", "admin")


def is_staff(user: User) -> bool:
    return user.role in STAFF_ROLES


def can_view(viewer: User, order: Order) -> bool:
    if is_staff(viewer):
        return True
    return viewer.role == "customer" and order.customer_id == viewer.user_id


def require_staff(user: User) -> None:
    if not is_staff(user):
        raise PermissionError("staff only")
