import hashlib
import hmac
import json
import os
import razorpay
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from .models import MysteryOrder


def get_razorpay_client():
    key_id = os.getenv("RAZORPAY_KEY_ID", "")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
    return razorpay.Client(auth=(key_id, key_secret))


@require_GET
def mystery_page(request):
    return render(
        request,
        "mystery.html",
        {"razorpay_key_id": os.getenv("RAZORPAY_KEY_ID", "")},
    )


@require_POST
def create_order(request):
    client = get_razorpay_client()
    order_data = {
        "amount": 100,
        "currency": "INR",
        "payment_capture": 1,
    }
    rzp_order = client.order.create(data=order_data)
    MysteryOrder.objects.create(
        razorpay_order_id=rzp_order["id"],
        amount=100,
        is_paid=False,
    )
    return JsonResponse(
        {
            "order_id": rzp_order["id"],
            "amount": 100,
            "currency": "INR",
        }
    )


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
    received_signature = request.headers.get("X-Razorpay-Signature", "")
    raw_body = request.body

    expected_signature = hmac.new(
        webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    if not webhook_secret or not hmac.compare_digest(expected_signature, received_signature):
        return JsonResponse({"error": "Invalid webhook signature"}, status=400)

    payload = json.loads(raw_body.decode("utf-8"))
    event = payload.get("event")

    if event in ("payment.captured", "order.paid"):
        payment_entity = (
            payload.get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )
        order_id = payment_entity.get("order_id")
        payment_id = payment_entity.get("id")

        if order_id:
            MysteryOrder.objects.filter(razorpay_order_id=order_id).update(
                is_paid=True,
                razorpay_payment_id=payment_id,
            )

    return JsonResponse({"status": "ok"})


@require_GET
def check_status(request, order_id):
    try:
        order = MysteryOrder.objects.get(razorpay_order_id=order_id)
        return JsonResponse(
            {
                "order_id": order.razorpay_order_id,
                "is_paid": order.is_paid,
            }
        )
    except MysteryOrder.DoesNotExist:
        return JsonResponse({"error": "Order not found", "is_paid": False}, status=404)
