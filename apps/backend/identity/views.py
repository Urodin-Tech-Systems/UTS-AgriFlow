from urllib.parse import urlencode

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from core.audit import record_audit
from core.tenancy import user_context
from identity.models import AuthToken, AuthTokenPurpose, User, normalize_email_address
from identity.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    TokenSerializer,
)
from identity.services import (
    flush_user_sessions,
    invalidate_user_tokens,
    send_password_reset_email,
    send_verification_email,
)
from identity.throttling import auth_attempt_allowed


def _client_ip(request):
    return request.META.get("REMOTE_ADDR", "unknown")


def _user_dict(user):
    return {
        "id": str(user.pk),
        "email": user.email,
        "full_name": user.full_name,
        "email_verified": user.email_verified_at is not None,
        "date_joined": user.date_joined.isoformat(),
    }


def _audit_global(action, actor=None, metadata=None, target_id=""):
    with user_context(actor.pk if actor else None):
        record_audit(
            action,
            actor=actor,
            organisation=None,
            target_type="user",
            target_id=target_id,
            metadata=metadata or {},
        )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    get_token(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(request=RegisterSerializer, responses={201: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    invitation_token = data.get("invitation_token")
    if not auth_attempt_allowed("register", _client_ip(request), data["email"], 10):
        return Response({"detail": "Too many attempts."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    if invitation_token:
        from organizations.services import validate_invitation_for_email

        validate_invitation_for_email(data["email"], invitation_token)
    if User.objects.filter(email=data["email"]).exists():
        return Response(
            {"email": ["An account with this email already exists."]},
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = User.objects.create_user(
        email=data["email"], password=data["password"], full_name=data.get("full_name", "")
    )
    next_path = (
        "/accept-invitation?" + urlencode({"token": invitation_token, "email": data["email"]})
        if invitation_token
        else None
    )
    send_verification_email(user, next_path=next_path)
    _audit_global("auth.registered", actor=user, target_id=str(user.pk))
    result = _user_dict(user)
    result["invitation_pending"] = bool(invitation_token)
    return Response(result, status=status.HTTP_201_CREATED)


@extend_schema(request=LoginSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    if not auth_attempt_allowed("login", _client_ip(request), data["email"], 10):
        return Response({"detail": "Too many attempts."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    user = authenticate(request, username=data["email"], password=data["password"])
    if user is None or not user.is_active:
        existing = User.objects.filter(email=data["email"]).first()
        _audit_global(
            "auth.login_failed",
            actor=existing,
            metadata={"email_domain": data["email"].split("@")[-1] if "@" in data["email"] else ""},
            target_id=str(existing.pk) if existing else "",
        )
        return Response(
            {"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED
        )
    login(request, user)
    _audit_global("auth.login", actor=user, target_id=str(user.pk))
    return Response(_user_dict(user))


@extend_schema(request=None, responses={204: None})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    user = request.user
    _audit_global("auth.logout", actor=user, target_id=str(user.pk))
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(request=ProfileUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    if request.method == "PATCH":
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.full_name = serializer.validated_data.get("full_name", request.user.full_name)
        request.user.save(update_fields=["full_name", "updated_at"])
    return Response(_user_dict(request.user))


@extend_schema(request=TokenSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
def verify_email(request):
    if not auth_attempt_allowed("verify-email", _client_ip(request), "", 20):
        return Response({"detail": "Too many attempts."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    serializer = TokenSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    token = AuthToken.consume(
        serializer.validated_data["token"], AuthTokenPurpose.EMAIL_VERIFICATION
    )
    if token is None:
        return Response({"detail": "Invalid or expired token."}, status=status.HTTP_400_BAD_REQUEST)
    token.user.email_verified_at = timezone.now()
    token.user.save(update_fields=["email_verified_at", "updated_at"])
    _audit_global("auth.email_verified", actor=token.user, target_id=str(token.user.pk))
    return Response({"detail": "Email verified."})


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def resend_verification(request):
    if not auth_attempt_allowed("resend-verification", _client_ip(request), request.user.email, 5):
        return Response({"detail": "Too many attempts."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    if not request.user.is_verified:
        send_verification_email(request.user)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(request=PasswordResetRequestSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_request(request):
    serializer = PasswordResetRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = normalize_email_address(serializer.validated_data["email"])
    if auth_attempt_allowed("password-reset", _client_ip(request), email, 5):
        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            send_password_reset_email(user)
            _audit_global("auth.password_reset_requested", actor=user, target_id=str(user.pk))
    # Enumeration-safe: identical response whether or not the account exists.
    return Response({"detail": "If an account exists for that email, a reset token has been sent."})


@extend_schema(request=PasswordResetConfirmSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm(request):
    if not auth_attempt_allowed("password-reset-confirm", _client_ip(request), "", 10):
        return Response({"detail": "Too many attempts."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    token = AuthToken.consume(serializer.validated_data["token"], AuthTokenPurpose.PASSWORD_RESET)
    if token is None:
        return Response({"detail": "Invalid or expired token."}, status=status.HTTP_400_BAD_REQUEST)
    user = token.user
    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password", "updated_at"])
    invalidate_user_tokens(user)
    flush_user_sessions(user)
    _audit_global("auth.password_reset_completed", actor=user, target_id=str(user.pk))
    return Response({"detail": "Password updated."})


@extend_schema(request=ChangePasswordSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    serializer = ChangePasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = request.user
    if not user.check_password(serializer.validated_data["current_password"]):
        return Response(
            {"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST
        )
    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password", "updated_at"])
    flush_user_sessions(user, keep_session_key=request.session.session_key)
    _audit_global("auth.password_changed", actor=user, target_id=str(user.pk))
    return Response({"detail": "Password updated."})
