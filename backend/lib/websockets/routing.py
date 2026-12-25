"""From a connection to the consumer that handles it, signed in."""

from importlib import import_module

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import (
    BACKEND_SESSION_KEY,
    HASH_SESSION_KEY,
    SESSION_KEY,
    get_user_model,
    load_backend,
)
from django.db import close_old_connections
from django.http import parse_cookie
from django.urls.exceptions import Resolver404
from django.utils.crypto import constant_time_compare


class ProtocolTypeRouter:
    """Picks the application by the connection's type, `http` or `websocket`."""

    def __init__(self, applications):
        self.applications = applications

    async def __call__(self, scope, receive, send):
        if scope['type'] not in self.applications:
            raise ValueError(f"No application configured for scope type {scope['type']!r}")
        await self.applications[scope['type']](scope, receive, send)


class URLRouter:
    """Picks the consumer by path, from a list of `path()` and `re_path()`.

    The consumer finds the path's arguments in scope['url_route']['kwargs']."""

    def __init__(self, routes):
        self.routes = routes

    async def __call__(self, scope, receive, send):
        path = scope['path'].removeprefix(scope.get('root_path', '')).lstrip('/')
        for route in self.routes:
            try:
                match = route.resolve(path)
            except Resolver404:
                continue
            if match:
                url_route = {'args': match.args, 'kwargs': match.kwargs}
                await match.func({**scope, 'url_route': url_route}, receive, send)
                return
        raise ValueError(f"No route found for path {scope['path']!r}")


def _user_of(session):
    # Imported late: this module loads before the app registry is ready.
    from django.contrib.auth.models import AnonymousUser

    if session.get(BACKEND_SESSION_KEY) not in settings.AUTHENTICATION_BACKENDS or SESSION_KEY not in session:
        return AnonymousUser()
    user_id = get_user_model()._meta.pk.to_python(session[SESSION_KEY])
    user = load_backend(session[BACKEND_SESSION_KEY]).get_user(user_id)
    # A password change signs out the sessions from before it.
    if user and constant_time_compare(session.get(HASH_SESSION_KEY, ''), user.get_session_auth_hash()):
        return user
    return AnonymousUser()


def _sign_in(cookies):
    close_old_connections()
    try:
        session = import_module(settings.SESSION_ENGINE).SessionStore(cookies.get(settings.SESSION_COOKIE_NAME))
        return session, _user_of(session)
    finally:
        close_old_connections()


def AuthMiddlewareStack(inner):
    """Puts the browser's cookies, session and user in the scope."""

    async def app(scope, receive, send):
        cookies = parse_cookie(dict(scope['headers']).get(b'cookie', b'').decode('latin1'))
        session, user = await sync_to_async(_sign_in, thread_sensitive=True)(cookies)
        await inner({**scope, 'cookies': cookies, 'session': session, 'user': user}, receive, send)

    return app
