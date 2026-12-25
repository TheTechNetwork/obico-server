import asyncio
import time
import uuid
from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase
from django.urls import path

from app.models import Printer
from channels_presence.models import Presence, Room
from config.routing import application
from lib import channels
from lib.websockets import groups
from lib.websockets.consumer import WebsocketConsumer
from lib.websockets.inbox import Reader, open_inbox
from lib.websockets.routing import URLRouter

WAIT = 10


class Socket:
    """A websocket client, talking to the application the way Daphne does."""

    def __init__(self, app, path, headers=()):
        self.scope = {'type': 'websocket', 'path': path, 'query_string': b'', 'headers': list(headers),
                      'subprotocols': [], 'server': ['testserver', 80], 'client': ['127.0.0.1', 1]}
        self.app = app
        self.to_app, self.from_app = asyncio.Queue(), asyncio.Queue()

    async def __aenter__(self):
        self.running = asyncio.create_task(self.app(self.scope, self.to_app.get, self.from_app.put))
        await self.to_app.put({'type': 'websocket.connect'})
        return self

    async def __aexit__(self, *exc):
        if not self.running.done():
            await self.to_app.put({'type': 'websocket.disconnect', 'code': 1000})
        await asyncio.wait_for(self.running, WAIT)

    async def next(self):
        return await asyncio.wait_for(self.from_app.get(), WAIT)

    async def next_of(self, wanted):
        while True:
            message = await self.next()
            if wanted in str(message):
                return message


def group_name():
    return f'test.{uuid.uuid4().hex}'


class InboxTest(SimpleTestCase):
    def test_a_message_reaches_every_websocket_of_the_group_and_no_other(self):
        async def run():
            group = group_name()
            first, second, outsider = open_inbox(), open_inbox(), open_inbox()
            for inbox in (first, second):
                await asyncio.to_thread(groups.group_add, group, inbox.channel_name)
            sent = {'type': 'x', 'text': 'é', 'data': b'\x00\xff', 'n': [1, None, True]}
            for _ in range(2):  # the same message twice is two messages
                await asyncio.to_thread(groups.group_send, group, sent)
            for inbox in (first, second):
                for _ in range(2):
                    self.assertEqual(await asyncio.wait_for(inbox.receive(), WAIT), sent)
            with self.assertRaises(TimeoutError):
                await asyncio.wait_for(outsider.receive(), 0.2)

            await asyncio.to_thread(groups.group_discard, group, first.channel_name)
            await asyncio.to_thread(groups.group_send, group, {'type': 'y'})
            self.assertEqual(await asyncio.wait_for(second.receive(), WAIT), {'type': 'y'})
            with self.assertRaises(TimeoutError):
                await asyncio.wait_for(first.receive(), 0.2)
        asyncio.run(run())

    def test_messages_arrive_in_order(self):
        async def run():
            group, inbox = group_name(), open_inbox()
            await asyncio.to_thread(groups.group_add, group, inbox.channel_name)

            def send_all():
                for i in range(200):
                    groups.group_send(group, {'type': 'x', 'i': i})
            await asyncio.to_thread(send_all)
            return [(await asyncio.wait_for(inbox.receive(), WAIT))['i'] for _ in range(200)]
        self.assertEqual(asyncio.run(run()), list(range(200)))

    def test_a_process_that_stopped_reading_does_not_fill_redis(self):
        group, channel_name = group_name(), f'specific.{uuid.uuid4().hex}!1'
        groups.group_add(group, channel_name)
        with patch.object(groups, 'CAPACITY', 3), self.assertLogs(groups.LOGGER, 'WARNING'):
            for _ in range(5):
                groups.group_send(group, {'type': 'x'})
        key = groups.process_key(channel_name)
        self.assertEqual(groups.REDIS.zcard(key), 3)
        self.assertTrue(0 < groups.REDIS.ttl(key) <= groups.MESSAGE_EXPIRE_SECS)

    def test_a_websocket_that_stopped_reading_loses_its_oldest_messages(self):
        async def run():
            with patch('lib.websockets.inbox.CAPACITY', 2):
                inbox = open_inbox()
            for i in range(3):
                inbox.put({'i': i})
            return [await inbox.receive(), await inbox.receive()]
        self.assertEqual(asyncio.run(run()), [{'i': 1}, {'i': 2}])

    def test_losing_redis_closes_the_open_websockets(self):
        async def run():
            reader = Reader()
            inboxes = [reader.open(), reader.open()]
            for inbox in inboxes:
                with self.assertRaises(OSError):
                    await asyncio.wait_for(inbox.receive(), WAIT)
        with patch('lib.websockets.inbox.aioredis.Redis.bzpopmin', side_effect=OSError('gone')), \
                self.assertLogs('lib.websockets.inbox', 'ERROR'):
            asyncio.run(run())


class ConsumerTest(SimpleTestCase):
    databases = {'default'}

    def test_an_unknown_path_is_refused(self):
        app = URLRouter([path('known/', WebsocketConsumer.as_asgi())])
        with self.assertRaisesMessage(ValueError, "No route found for path '/other/'"):
            async_to_sync(app)({'type': 'websocket', 'path': '/other/'}, None, None)

    def test_the_inbox_is_closed_with_the_websocket(self):
        opened = []

        class Consumer(WebsocketConsumer):
            def connect(self):
                opened.append(self)
                self.accept(self.scope['url_route']['kwargs']['name'])

            def disconnect(self, close_code):
                self.close_code = close_code

        async def run():
            app = URLRouter([path('<str:name>/', Consumer.as_asgi())])
            async with Socket(app, '/abc/') as socket:
                accepted = await socket.next()
                reader = open_inbox()._reader
                self.assertIn(opened[0].channel_name, reader.inboxes)
            self.assertNotIn(opened[0].channel_name, reader.inboxes)
            return accepted
        self.assertEqual(asyncio.run(run()), {'type': 'websocket.accept', 'subprotocol': 'abc'})
        self.assertEqual(opened[0].close_code, 1000)

    def test_a_handler_that_fails_ends_the_websocket(self):
        class Consumer(WebsocketConsumer):
            def connect(self):
                raise RuntimeError('broken')

        async def run():
            async with Socket(Consumer.as_asgi(), '/') as socket:
                await asyncio.wait({socket.running}, timeout=WAIT)
        with self.assertRaisesMessage(RuntimeError, 'broken'):
            asyncio.run(run())


class SiteWebsocketTest(TestCase):
    """The site's own websockets, from the URL to the messages."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(email='ws@example.com', password='pw')
        self.printer = Printer.objects.create(name='p', user=self.user, auth_token='printer-token')
        self.web_path = f'/ws/web/{self.printer.id}/'

    def cookie(self):
        client = Client()
        client.force_login(self.user, backend=settings.AUTHENTICATION_BACKENDS[0])
        value = client.cookies[settings.SESSION_COOKIE_NAME].value
        return [(b'cookie', f'a=b; {settings.SESSION_COOKIE_NAME}={value}'.encode())]

    def first_answer(self, path, headers=()):
        async def run():
            async with Socket(application, path, headers) as socket:
                return (await socket.next())['type']
        return async_to_sync(run)()

    def test_the_session_cookie_signs_in(self):
        cookie = self.cookie()
        self.assertEqual(self.first_answer(self.web_path, cookie), 'websocket.accept')

        with self.subTest('nobody signed in'):
            self.assertEqual(self.first_answer(self.web_path), 'websocket.close')
        with self.subTest('a session that does not exist'):
            made_up = [(b'cookie', f'{settings.SESSION_COOKIE_NAME}=nope'.encode())]
            self.assertEqual(self.first_answer(self.web_path, made_up), 'websocket.close')
        with self.subTest('a session from before a password change'):
            self.user.set_password('other')
            self.user.save()
            self.assertEqual(self.first_answer(self.web_path, cookie), 'websocket.close')

    def test_a_disabled_account_is_not_signed_in(self):
        cookie = self.cookie()
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.first_answer(self.web_path, cookie), 'websocket.close')

    def test_another_users_printer_is_refused(self):
        self.user = get_user_model().objects.create_user(email='other@example.com', password='pw')
        self.assertEqual(self.first_answer(self.web_path, self.cookie()), 'websocket.close')

    def test_printer_and_browser_reach_each_other(self):
        cookie = self.cookie()
        printer_auth = [(b'authorization', b'bearer printer-token')]

        async def run():
            async with Socket(application, '/ws/dev/', printer_auth) as printer:
                self.assertEqual((await printer.next())['type'], 'websocket.accept')
                async with Socket(application, self.web_path, cookie) as browser:
                    self.assertEqual((await browser.next())['type'], 'websocket.accept')
                    # The printer hears that somebody is watching ...
                    await printer.next_of('"viewing": true')
                    # ... and each side gets what the other sends.
                    await browser.to_app.put({'type': 'websocket.receive', 'text': '{"passthru": {"ref": "ping"}}'})
                    await printer.next_of('ping')
                    await printer.to_app.put({'type': 'websocket.receive', 'text': '{"passthru": {"ref": "pong"}}'})
                    await browser.next_of('pong')
                await printer.next_of('"viewing": false')
        async_to_sync(run)()
        self.assertEqual(Presence.objects.count(), 0)

    def test_a_printer_that_connects_again_replaces_its_old_connection(self):
        printer_auth = [(b'authorization', b'bearer printer-token')]

        async def run():
            async with Socket(application, '/ws/dev/', printer_auth) as old:
                await old.next_of('remote_status')
                async with Socket(application, '/ws/dev/', printer_auth):
                    self.assertEqual(await old.next_of('websocket.close'), {'type': 'websocket.close', 'code': 4321})
        async_to_sync(run)()

    def test_a_websocket_open_for_days_stays_in_its_group(self):
        name, channel_name = channels.octo_group_name(self.printer.id), f'specific.{uuid.uuid4().hex}!1'
        Room.objects.add(name, channel_name)
        two_days_ago = time.time() - 2 * groups.MEMBER_EXPIRE_SECS
        groups.REDIS.zadd(f'asgi:group:{name}', {channel_name: two_days_ago})
        Presence.objects.touch(channel_name)
        groups.group_send(name, {'type': 'x'})
        self.assertEqual(groups.REDIS.zcard(groups.process_key(channel_name)), 1)

    def test_presences_that_went_quiet_are_pruned(self):
        name = channels.web_group_name(self.printer.id)
        Room.objects.add(name, 'specific.a!1')
        self.assertEqual(channels.num_ws_connections(name), 1)
        Room.objects.prune_presences(age=120)
        self.assertEqual(channels.num_ws_connections(name), 1)
        Presence.objects.update(last_seen='2020-01-01T00:00:00Z')
        Room.objects.prune_presences(age=120)
        self.assertEqual(channels.num_ws_connections(name), 0)
        Room.objects.prune_rooms()
        self.assertFalse(Room.objects.exists())
