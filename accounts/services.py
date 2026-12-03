from django.db import transaction


def delete_user_account(acting_user, target_user):
    """
    Permanently delete ``target_user`` and all cascading records (no soft delete).

    Returns ``(deleted: bool, message: str)`` after enforcing staff,
    self-deletion, and superuser protection checks.
    """
    if not getattr(acting_user, 'is_staff', False):
        return False, "Staff privileges required to delete user accounts."

    if target_user.pk == acting_user.pk:
        return False, "Security protection: You cannot delete your own account."

    if target_user.is_superuser and not acting_user.is_superuser:
        return False, "Security protection: Only a superuser can delete another superuser account."

    deleted_email = target_user.email
    with transaction.atomic():
        target_user.delete()

    return True, f"Permanently deleted user account '{deleted_email}'."
