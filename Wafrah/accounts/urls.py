from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register_choice, name="register"),
    path("register/individual/", views.register_individual, name="register_individual"),
    path("register/institution/", views.register_institution, name="register_institution"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
    path("institutions/", views.institution_list, name="institution_list"),
    path("institutions/<int:pk>/", views.institution_detail, name="institution"),
    path("verification/", views.verification_list, name="verification_list"),
    path("verification/<int:pk>/", views.verification_review, name="verification_review"),
    path("verification/<int:pk>/proof/", views.proof_file, name="proof_file"),
    path("verify/", views.verify_email, name="verify_email"),
    path("verify/resend/", views.resend_code, name="resend_code"),
    path("profile/email/verify/", views.verify_email_change, name="verify_email_change"),
    path("profile/email/resend/", views.resend_email_change, name="resend_email_change"),
    path("profile/email/cancel/", views.cancel_email_change, name="cancel_email_change"),
]