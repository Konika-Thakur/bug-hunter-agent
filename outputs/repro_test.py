import sys

_DB = {
    "SAVE10": {"code": "SAVE10", "rate": 0.10},
    "SAVE20": {"code": "SAVE20", "rate": 0.20},
}


def _fetch_discount_from_db(code):
    return _DB.get(code)


class PaymentProcessor:
    def apply_discount(self, cart_total, discount_code):
        discount_obj = _fetch_discount_from_db(discount_code)
        if discount_obj is None:
            raise ValueError(f"Invalid discount code: {discount_code}")
        return cart_total * (1 - discount_obj.get("rate"))

    def process_checkout(self, session_data, cart_total):
        # BUG: assumes discount is always a string
        if session_data and "discount" in session_data:
            discount_code = session_data["discount"]

            # Problem: discount_code might be a dict instead of string
            return self.apply_discount(cart_total, discount_code)

        return cart_total


payment_processor = PaymentProcessor()
try:
    session_data = {"discount": {"code": "SAVE20"}}
    payment_processor.process_checkout(session_data, 100)
    print("PASS")
    sys.exit(0)
except Exception as e:
    print("FAIL: " + str(e))
    sys.exit(1)