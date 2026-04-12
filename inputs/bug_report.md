# Bug Report: TypeError when discount field is malformed in session

## Summary
Checkout fails with a `TypeError` when the session contains a malformed discount value (non-string type).

## Environment
- Language: Python 3.11
- Framework: FastAPI
- Database: PostgreSQL
- OS: Ubuntu 22.04
- Deployment: Kubernetes v1.28

## Steps to Reproduce
1. Add item to cart
2. Manipulate session to include discount as an object instead of string:
   { "discount": { "code": "SAVE10" } }
3. Proceed to checkout

## Expected Behavior
System should validate input type and return a user-friendly error.

## Actual Behavior
Server throws a `TypeError` and returns HTTP 500.

## Impact
- Malformed session data causes checkout failure
- Potential exploitation via crafted requests
- Observed after recent session serialization changes
- Frequency: ~15 errors per hour