"""Websockets for Django: the parts of Channels and channels_redis we use.

Both packages went more than a year without a release, so this code is ours
now (LICENSE is their BSD licence). A websocket is handled by a consumer
(consumer.py), which routing.py finds by URL and signs in from the session
cookie. Any process, a Celery worker included, reaches open websockets by
sending a message to a group (groups.py); each websocket takes its messages
from its inbox (inbox.py).

The messages in Redis keep the format of channels_redis, so processes on the
old and the new code can talk to each other while a deployment rolls over.
"""
