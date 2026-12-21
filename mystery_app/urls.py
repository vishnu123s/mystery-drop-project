from django.urls import path
from . import views

urlpatterns = [
    path("", views.mystery_page, name="mystery_page"),
    path("api/create-order/", views.create_order, name="create_order"),
    path("api/payment-webhook/", views.razorpay_webhook, name="razorpay_webhook"),
    path("api/check-status/<str:order_id>/", views.check_status, name="check_status"),
]
