#!/usr/bin/env python

import flask
from flask_compress import Compress
from flask import abort, make_response, request, jsonify
from os import path, environ
import logging
import random
import time
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
import cv2
import numpy as np
import requests
from requests.exceptions import HTTPError

from auth import token_required
from lib.detection_model import load_net, detect
from deadline import DeadlineExpired, expired, get_with_deadline, parse_deadline, raise_unless_ok
from image_url import allowed_image, parse_allowed_hosts

THRESH = 0.08  # The threshold for a box to be considered a positive detection
SESSION_TTL_SECONDS = 60*2

# Sentry
if environ.get('SENTRY_DSN'):
    sentry_sdk.init(
        dsn=environ.get('SENTRY_DSN'),
        integrations=[
            FlaskIntegration(),
            # Log lines become breadcrumbs only, never events of their own, as in the
            # backend's settings.py. Code that wants Sentry to know calls
            # capture_exception; without this, one failure was reported once per
            # error log line too.
            LoggingIntegration(level=logging.INFO, event_level=None),
        ],
    )

app = flask.Flask(__name__)
Compress(app)

status = dict()

# SECURITY WARNING: don't run with debug turned on in production!
app.config['DEBUG'] = environ.get('DEBUG') == 'True'

# /p/ downloads the image it is given the address of, so it only does that for the
# hosts named here (comma-separated host, host:port or URL). With none named it
# refuses every address: otherwise anyone who can reach this port could use it to
# reach whatever the container can.
ALLOWED_HOSTS = parse_allowed_hosts(environ.get('ML_API_ALLOWED_HOSTS', ''))
if not ALLOWED_HOSTS:
    app.logger.warning('ML_API_ALLOWED_HOSTS is not set, so /p/ refuses every image')

model_dir = path.join(path.dirname(path.realpath(__file__)), 'model')
net_main = load_net(path.join(model_dir, 'model.cfg'), path.join(model_dir, 'model.meta'))


def _should_retry(exc):
    """Retry on transient network errors and HTTP 5xx server errors."""
    if isinstance(exc, (requests.exceptions.Timeout, requests.exceptions.ConnectionError)):
        return True
    if isinstance(exc, HTTPError) and exc.response is not None:
        return exc.response.status_code >= 500
    return False


def _get_with_retry(image, timeout, stream=True, max_tries=3):
    """Make HTTP GET request with retry logic for transient errors."""
    for attempt in range(max_tries):
        try:
            resp = requests.get(image.url, auth=image.auth, stream=stream, timeout=timeout, allow_redirects=False)
            raise_unless_ok(resp)
            return resp
        except (HTTPError, requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            if attempt == max_tries - 1 or not _should_retry(exc):
                raise
        # Wait up to 1 second, then up to 2: random, so many callers don't retry together.
        time.sleep(random.uniform(0, 2 ** attempt))


def _failure_message(exc):
    """What went wrong, without the exception's own text: that names internal addresses."""
    if isinstance(exc, requests.exceptions.Timeout):
        return 'The image host took too long to answer'
    if isinstance(exc, requests.exceptions.ConnectionError):
        return 'Could not connect to the image host'
    if isinstance(exc, HTTPError):
        return 'The image host did not answer with an image'
    return 'The image could not be downloaded or read'


@app.route('/p/', methods=['GET'])
@token_required
def get_p():
    try:
        deadline = parse_deadline(request.headers.get('X-Deadline'))
    except ValueError:
        return jsonify(detections=[], message='X-Deadline must be a finite Unix timestamp'), 400
    if expired(deadline):
        return jsonify(detections=[]), 503

    if 'img' in request.args:
        image = allowed_image(request.args['img'], ALLOWED_HOSTS)
        if image is None:
            return jsonify(detections=[], message='Image host not allowed. Add it to ML_API_ALLOWED_HOSTS'), 403
        try:
            # Use longer timeout for Google Cloud Storage as it's slower
            if image.host == 'storage.googleapis.com':
                timeout = (10, 30)  # 10s connection, 30s read
            else:
                timeout = (0.1, 5)  # 0.1s connection, 5s read

            if deadline is None:
                resp = _get_with_retry(image, timeout, stream=True)
            else:
                resp = get_with_deadline(image, deadline, timeout)
            img_array = np.array(bytearray(resp.content), dtype=np.uint8)
            if expired(deadline):
                return jsonify(detections=[]), 503
            img = cv2.imdecode(img_array, -1)
            detections = detect(net_main, img, thresh=THRESH)
            return jsonify({'detections': detections})
        except DeadlineExpired:
            return jsonify(detections=[]), 503
        except Exception as err:
            sentry_sdk.capture_exception()
            app.logger.error(f"Failed to get image {request.args} - {err}")
            abort(
                make_response(
                    jsonify(
                        detections=[],
                        message=_failure_message(err),
                    ),
                    400,
                )
            )
    else:
        app.logger.warning(f"Invalid request params: {request.args}")
        abort(
            make_response(
                jsonify(
                    detections=[], message=f"Invalid request params: {request.args}"
                ),
                422,
            )
        )


@app.route('/hc/', methods=['GET'])
def health_check():
    return 'ok' if net_main is not None else 'error'

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=3333, threaded=False)
