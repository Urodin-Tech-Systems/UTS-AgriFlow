from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """Liveness probe. No tenant or business data is involved."""
    return Response({"status": "ok", "service": "agriflow-api", "version": "0.1.0"})
