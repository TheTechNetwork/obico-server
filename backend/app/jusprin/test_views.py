"""The two endpoints that call the model answer a signed-in user.

Only the model is replaced: these broke when a Langfuse upgrade removed a
method the views called, and nothing ran them.
"""

import json
from unittest.mock import patch

from django.test import TestCase
from openai.types.chat import ChatCompletion

from app.models import User


def reply(content):
    return ChatCompletion.model_validate({
        'id': 'test', 'object': 'chat.completion', 'created': 0, 'model': 'test',
        'choices': [{'index': 0, 'finish_reason': 'stop',
                     'message': {'role': 'assistant', 'content': content}}],
    })


class JusPrinModelEndpointsTest(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create(email='chat@example.com'))
        patcher = patch('app.jusprin.views.create_jusprin_client')
        self.model = patcher.start().return_value
        self.addCleanup(patcher.stop)

    def post(self, path, body):
        return self.client.post(path, json.dumps(body), content_type='application/json')

    def test_a_chat_message_gets_the_models_answer(self):
        self.model.chat.completions.create.return_value = reply('Clean the bed.')

        response = self.post('/jusprin/api/chats/messages/', {
            'chat_id': '1', 'messages': [{'role': 'user', 'content': 'Why is it not sticking?'}]})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['message']['content'], 'Clean the bed.')

    @patch('app.jusprin.views.analyse_plate_step', return_value={'message': 'Looks good.'})
    def test_a_plate_gets_analysed(self, analyse):
        response = self.post('/jusprin/api/plate_analysis/', {'chat_id': '1', 'messages': []})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {'message': 'Looks good.'})
