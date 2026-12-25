"""Waits on Redis outlast redis-py's own 5-second read timeout.

A quiet websocket and a slow printer both wait on Redis for longer than that,
so these wait 6 seconds for real, against the test run's Redis.
"""

import asyncio
import threading
import uuid

from django.test import SimpleTestCase

from lib import cache
from lib.websockets.groups import group_add, group_send
from lib.websockets.inbox import open_inbox

QUIET_SECS = 6


class RedisWaitsTest(SimpleTestCase):
    def test_a_quiet_websocket_still_gets_its_next_message(self):
        async def receive_after_a_quiet_spell():
            group = f'test.{uuid.uuid4().hex}'
            inbox = open_inbox()
            await asyncio.to_thread(group_add, group, inbox.channel_name)
            receiving = asyncio.create_task(inbox.receive())
            await asyncio.sleep(QUIET_SECS)
            await asyncio.to_thread(group_send, group, {'type': 'late'})
            return await asyncio.wait_for(receiving, 5)

        self.assertEqual(asyncio.run(receive_after_a_quiet_spell()), {'type': 'late'})

    def test_the_tunnel_waits_for_a_slow_printer(self):
        ref = f'v2.{uuid.uuid4()}'
        answer = threading.Timer(QUIET_SECS, cache.octoprinttunnel_http_response_set, [ref, {'status': 200}])
        answer.start()
        self.addCleanup(answer.join)

        self.assertEqual(cache.octoprinttunnel_http_response_get(ref), {'status': 200})
