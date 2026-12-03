"""Staff-only JSON for the QA dashboard (same data as /admin/trivia/qaimport/)."""
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from . import qa_dashboard


class CanViewQaDashboard(BasePermission):
    message = "Only staff with access to the QA dashboard can see this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_active and user.is_staff and user.has_perm("trivia.view_qaimport"))


class QaSummaryView(APIView):
    permission_classes = [CanViewQaDashboard]

    def get(self, request):
        return Response(qa_dashboard.api_payload())
