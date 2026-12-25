"""The messages waiting for each websocket of this process.

One task per event loop reads them from Redis and hands them out, for as long
as a websocket is open.
"""

import asyncio
import logging
import uuid
import weakref

from django.conf import settings
from redis import asyncio as aioredis

from .groups import CAPACITY, PREFIX, RECIPIENTS, unpack

LOGGER = logging.getLogger(__name__)

# One wait for the next message. redis-py must not give up on the read before
# that, or it would close every quiet websocket.
WAIT_SECS = 5
READ_TIMEOUT_SECS = 15


class Inbox:
    def __init__(self, reader):
        self.channel_name = f'{reader.name}{uuid.uuid4().hex}'
        self._reader = reader
        self._messages = asyncio.Queue(CAPACITY)

    def put(self, message):
        if self._messages.full():
            # This websocket stopped reading. Lose its oldest message rather
            # than collect them without end.
            self._messages.get_nowait()
        self._messages.put_nowait(message)

    async def receive(self):
        message = await self._messages.get()
        if isinstance(message, Exception):
            raise message
        return message

    def close(self):
        self._reader.inboxes.pop(self.channel_name, None)


class Reader:
    def __init__(self):
        self.name = f'specific.{uuid.uuid4().hex}!'
        self.inboxes = {}
        self._task = None

    def open(self):
        inbox = Inbox(self)
        self.inboxes[inbox.channel_name] = inbox
        if self._task is None:
            self._task = asyncio.create_task(self._read())
        return inbox

    async def _read(self):
        redis = aioredis.Redis.from_url(settings.REDIS_URL, socket_timeout=READ_TIMEOUT_SECS)
        try:
            while self.inboxes:
                popped = await redis.bzpopmin(PREFIX + self.name, timeout=WAIT_SECS)
                if popped:
                    self._deliver(unpack(popped[1]))
        except Exception as exc:
            # Redis may have lost the groups too. Close every websocket, so
            # that the clients connect again and join their groups again.
            LOGGER.exception('Lost Redis; closing %s websockets', len(self.inboxes))
            for inbox in self.inboxes.values():
                inbox.put(exc)
        finally:
            self._task = None
            await redis.aclose()

    def _deliver(self, message):
        for channel_name in message.pop(RECIPIENTS):
            inbox = self.inboxes.get(channel_name)
            if inbox:
                inbox.put(message)


_readers = weakref.WeakKeyDictionary()


def open_inbox():
    """A new inbox on the running event loop. Close it when done."""
    return _readers.setdefault(asyncio.get_running_loop(), Reader()).open()
