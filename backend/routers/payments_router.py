from fastapi import APIRouter

router = APIRouter()


@router.post("/payments/create-checkout-session")
def create_checkout_session():
    """
    Stub endpoint for Stripe checkout creation.
    Replace with real Stripe integration later.
    """
    # In real implementation, you'd:
    # - Use stripe.checkout.Session.create(...)
    # - Return session.url
    return {
        "checkout_url": "https://example.com/checkout-not-implemented"
    }
