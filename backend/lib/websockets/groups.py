"""Named groups of websockets, kept in Redis.

These calls block, like the code that uses them: views, Celery tasks and the
consumers' handlers, which run in a thread. Nothing here may be called from a
coroutine.
"""

import logging
import os
import time
from collections import defaultdict

import msgpack
import redis
from django.conf import settings

LOGGER = logging.getLogger(__name__)

PREFIX = 'asgi'
# A message nobody picked up is dropped after this long.
MESSAGE_EXPIRE_SECS = 60
# A websocket that was never removed from its group is forgotten after this long.
MEMBER_EXPIRE_SECS = 24 * 60 * 60
# The most messages one server process may leave waiting; newer ones are dropped.
CAPACITY = 1500
# Messages wait in a sorted set, which keeps one of two equal members. Random
# bytes in front make every message different.
RANDOM_PREFIX_LENGTH = 12
RECIPIENTS = '__asgi_channel__'

REDIS = redis.Redis.from_url(settings.REDIS_URL, socket_timeout=15)

SEND = REDIS.register_script("""
    local now, expiry, capacity = ARGV[#KEYS + 1], tonumber(ARGV[#KEYS + 2]), tonumber(ARGV[#KEYS + 3])
    local full = 0
    for i = 1, #KEYS do
        redis.call('ZREMRANGEBYSCORE', KEYS[i], 0, tonumber(now) - expiry)
        if redis.call('ZCARD', KEYS[i]) < capacity then
            redis.call('ZADD', KEYS[i], now, ARGV[i])
            redis.call('EXPIRE', KEYS[i], expiry)
        else
            full = full + 1
        end
    end
    return full
""")


def _group_key(group):
    return f'{PREFIX}:group:{group}'


def process_key(channel_name):
    """The Redis key where the process that holds this websocket reads."""
    return PREFIX + channel_name[:channel_name.index('!') + 1]


def pack(message):
    return os.urandom(RANDOM_PREFIX_LENGTH) + msgpack.packb(message)


def unpack(packed):
    return msgpack.unpackb(packed[RANDOM_PREFIX_LENGTH:])


def group_add(group, channel_name):
    pipe = REDIS.pipeline()
    pipe.zadd(_group_key(group), {channel_name: time.time()})
    pipe.expire(_group_key(group), MEMBER_EXPIRE_SECS)
    pipe.execute()


def group_discard(group, channel_name):
    REDIS.zrem(_group_key(group), channel_name)


def group_send(group, message):
    """Hand the message to every websocket in the group.

    Its `type` names the consumer method that gets it, with dots for
    underscores."""
    now = time.time()
    pipe = REDIS.pipeline()
    pipe.zremrangebyscore(_group_key(group), 0, now - MEMBER_EXPIRE_SECS)
    pipe.zrange(_group_key(group), 0, -1)
    members = [member.decode() for member in pipe.execute()[1]]
    if not members:
        return

    # One message per server process, addressed to all of its websockets.
    by_process = defaultdict(list)
    for channel_name in members:
        by_process[process_key(channel_name)].append(channel_name)
    packed = [pack({**message, RECIPIENTS: names}) for names in by_process.values()]
    full = SEND(keys=list(by_process), args=[*packed, now, MESSAGE_EXPIRE_SECS, CAPACITY])
    if full:
        LOGGER.warning('%s of %s server processes are not keeping up; dropped a message to group %s',
                       full, len(by_process), group)
