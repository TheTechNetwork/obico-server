import hmac
import os
from functools import wraps
from flask import request, Response

ML_API_TOKEN = os.environ.get("ML_API_TOKEN")


def token_required(f):
    @wraps(f)
    def check_authorization(*args, **kwargs):
        # Constant-time compare: a plain == leaks how many leading bytes of a
        # guess were right through response timing.
        expected = 'Bearer {}'.format(ML_API_TOKEN).encode()
        given = (request.headers.get("Authorization") or '').encode()
        if hmac.compare_digest(given, expected):
            return f()
        return Response(status=401)

    @wraps(f)
    def passthru(*args, **kwargs):
        return f()

    if ML_API_TOKEN:
        return check_authorization
    else:
        return passthru
