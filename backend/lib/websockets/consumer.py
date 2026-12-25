"""Base classes for the code that handles one websocket.

The handlers are ordinary blocking methods. They run in a thread, one at a
time for each websocket.
"""

import asyncio
import functools
import json

from asgiref.sync import async_to_sync, sync_to_async
from django.db import close_old_connections

from .inbox import open_inbox


class WebsocketConsumer:
    @classmethod
    def as_asgi(cls):
        @functools.wraps(cls, updated=())
        async def app(scope, receive, send):
            await cls()(scope, receive, send)
        return app

    async def __call__(self, scope, receive, send):
        self.scope = scope
        # Made here, on the event loop, so that the handlers' threads find
        # their way back to it.
        self._send = async_to_sync(send)
        inbox = open_inbox()
        self.channel_name = inbox.channel_name
        try:
            await self._handle_all([receive, inbox.receive])
        finally:
            inbox.close()

    async def _handle_all(self, sources):
        """Handle what comes from the client and from other processes, until the client is gone."""
        waiting = [asyncio.ensure_future(source()) for source in sources]
        try:
            while True:
                await asyncio.wait(waiting, return_when=asyncio.FIRST_COMPLETED)
                for i, task in enumerate(waiting):
                    if task.done():
                        message = task.result()
                        await sync_to_async(self._handle, thread_sensitive=True)(message)
                        if message['type'] == 'websocket.disconnect':
                            return
                        waiting[i] = asyncio.ensure_future(sources[i]())
        finally:
            for task in waiting:
                task.cancel()
            await asyncio.gather(*waiting, return_exceptions=True)

    def _handle(self, message):
        """Call the method named after the message's type: `web.message` goes to `web_message`."""
        name = message['type'].replace('.', '_')
        handler = None if name.startswith('_') else getattr(self, name, None)
        if handler is None:
            raise ValueError(f"No handler for message type {message['type']}")
        close_old_connections()
        try:
            handler(message)
        finally:
            close_old_connections()

    def websocket_connect(self, message):
        self.connect()

    def websocket_receive(self, message):
        if message.get('text') is not None:
            self.receive(text_data=message['text'])
        else:
            self.receive(bytes_data=message['bytes'])

    def websocket_disconnect(self, message):
        self.disconnect(message['code'])

    def accept(self, subprotocol=None):
        self._send({'type': 'websocket.accept', 'subprotocol': subprotocol})

    def send(self, text_data=None, bytes_data=None):
        if text_data is not None:
            self._send({'type': 'websocket.send', 'text': text_data})
        elif bytes_data is not None:
            self._send({'type': 'websocket.send', 'bytes': bytes_data})
        else:
            raise ValueError('You must pass one of bytes_data or text_data')

    def close(self, code=None):
        self._send({'type': 'websocket.close'} if code is None else {'type': 'websocket.close', 'code': code})

    # For subclasses to override

    def connect(self):
        self.accept()

    def receive(self, text_data=None, bytes_data=None):
        pass

    def disconnect(self, close_code):
        pass


class JsonWebsocketConsumer(WebsocketConsumer):
    def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            raise ValueError('No text section for incoming WebSocket frame!')
        self.receive_json(json.loads(text_data))

    def receive_json(self, content):
        pass

    def send_json(self, content):
        self.send(text_data=json.dumps(content))
