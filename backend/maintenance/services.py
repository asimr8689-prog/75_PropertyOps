from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import MaintenanceRequest

S = MaintenanceRequest.Status

# Allowed status moves. Anything not listed is rejected, so a request cannot jump
# straight from "open" to "resolved" without being assigned or worked on.
ALLOWED_TRANSITIONS = {
    S.OPEN: {S.ASSIGNED, S.IN_PROGRESS, S.CLOSED},
    S.ASSIGNED: {S.IN_PROGRESS, S.OPEN, S.RESOLVED},
    S.IN_PROGRESS: {S.ASSIGNED, S.RESOLVED},
    S.RESOLVED: {S.IN_PROGRESS, S.CLOSED},
    S.CLOSED: set(),
}


def change_status(request_obj, new_status):
    current = request_obj.status
    if new_status == current:
        return request_obj
    if new_status not in ALLOWED_TRANSITIONS.get(current, set()):
        raise ValidationError({"status": f"Cannot move a request from '{current}' to '{new_status}'."})
    request_obj.status = new_status
    if new_status == S.RESOLVED:
        request_obj.resolved_at = timezone.now()
    elif current == S.RESOLVED:
        request_obj.resolved_at = None
    request_obj.save(update_fields=["status", "resolved_at", "updated_at"])
    return request_obj


def assign_request(request_obj, user):
    if user is None:
        raise ValidationError({"assigned_to": "Choose a user to assign."})
    if user.is_management is False:
        raise ValidationError({"assigned_to": "Requests can only be assigned to management users."})
    request_obj.assigned_to = user
    request_obj.save(update_fields=["assigned_to", "updated_at"])
    if request_obj.status == S.OPEN:
        change_status(request_obj, S.ASSIGNED)
    return request_obj
