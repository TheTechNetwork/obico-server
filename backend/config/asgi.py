"""
ASGI entrypoint. Configures Django and then runs the application
defined in config/routing.py.
"""

import os
import django
from sentry_sdk.integrations.asgi import SentryAsgiMiddleware
import newrelic.agent


newrelic.agent.initialize()

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from config.routing import application as routed_application  # noqa: E402  needs the apps loaded

application = SentryAsgiMiddleware(routed_application)
