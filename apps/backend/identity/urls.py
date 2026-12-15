from django.urls import path

from identity import views

urlpatterns = [
    path("auth/csrf", views.csrf, name="auth-csrf"),
    path("auth/register", views.register, name="auth-register"),
    path("auth/login", views.login_view, name="auth-login"),
    path("auth/logout", views.logout_view, name="auth-logout"),
    path("auth/me", views.me, name="auth-me"),
    path("auth/verify-email", views.verify_email, name="auth-verify-email"),
    path("auth/resend-verification", views.resend_verification, name="auth-resend-verification"),
    path("auth/password-reset", views.password_reset_request, name="auth-password-reset"),
    path(
        "auth/password-reset/confirm",
        views.password_reset_confirm,
        name="auth-password-reset-confirm",
    ),
    path("auth/change-password", views.change_password, name="auth-change-password"),
]
