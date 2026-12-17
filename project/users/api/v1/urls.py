from django.urls import include, path

from .otp_views import OTPRequestView, OTPVerifyView
from .views import DeleteAccountAPIView, GoogleSocialLoginView


urlpatterns = [
    path("otp/request/", OTPRequestView.as_view(), name="otp_request"),
    path("otp/verify/", OTPVerifyView.as_view(), name="otp_verify"),
    path("registration/", include("dj_rest_auth.registration.urls")),
    path("registration/google/", GoogleSocialLoginView.as_view(), name="google_login"),
    path("delete-account/", DeleteAccountAPIView.as_view(), name="delete_account"),
    path("", include("dj_rest_auth.urls")),
]
