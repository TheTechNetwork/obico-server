import json
import smtplib
import socket
from datetime import datetime, timedelta
from unittest.mock import patch

import requests
import telebot.apihelper

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase
from django.test.utils import override_settings
from rest_framework.serializers import ValidationError

from allauth.account.models import EmailAddress
from django.contrib.sites.models import Site
from django.core import mail

from app.context_processors import settings_export
from app.models import SiteSyndicate, User
from app.models.syndicate_models import Syndicate
from lib.pushbullet import Pushbullet, PushbulletError
from notifications.handlers import handler
from notifications.plugins.discord import DiscordNotificationPlugin
from notifications.plugins.email import EmailNotificationPlugin
from notifications.plugins.pushbullet import PushBulletNotificationPlugin
from notifications.plugins.telegram import TelegramNotificationPlugin
from notifications.plugins.twilio import TwillioNotificationPlugin


# TWILIO_COUNTRY_CODES restricts which destination countries Twilio is used for;
# the empty default in settings places no restriction, so the Finland asserts need
# a serviced list that excludes it.
@override_settings(TWILIO_COUNTRY_CODES=[1])
class TwilioCountryCodeTestCase(TestCase):

    def setUp(self):
        self.plugin = TwillioNotificationPlugin()

    def test_validate_config_rejects_finland_country_code(self):
        with self.assertRaises(ValidationError):
            self.plugin.validate_config({
                'phone_country_code': '358',
                'phone_number': '401234567',
            })

    @patch('notifications.plugins.twilio.Client')
    def test_send_sms_skips_twilio_for_existing_finland_number(self, mock_client_cls):
        self.plugin.send_sms(body='test', to_number='+358401234567')

        mock_client_cls.assert_not_called()


# A deployment's TWILIO_COUNTRY_CODES may leave out the UK (+44), whose numbers these tests
# send to; no restriction keeps them about the number's form alone.
@override_settings(TWILIO_COUNTRY_CODES=[])
class TwilioNumberNormalizationTestCase(TestCase):

    def setUp(self):
        self.plugin = TwillioNotificationPlugin()

    @patch.dict('os.environ', {'TWILIO_ACCOUNT_SID': 'sid', 'TWILIO_AUTH_TOKEN': 'token', 'TWILIO_FROM_NUMBER': '+15550100'})
    @patch('notifications.plugins.twilio.Client')
    def test_send_sms_drops_the_national_trunk_prefix_kept_after_the_country_code(self, mock_client_cls):
        self.plugin.send_sms(body='test', to_number='+4407786011234')

        mock_client_cls.return_value.messages.create.assert_called_once_with(
            body='test', to='+447786011234', from_='+15550100')

    @patch.dict('os.environ', {'TWILIO_ACCOUNT_SID': 'sid', 'TWILIO_AUTH_TOKEN': 'token', 'TWILIO_FROM_NUMBER': '+15550100'})
    @patch('notifications.plugins.twilio.Client')
    def test_send_sms_leaves_a_normal_number_unchanged(self, mock_client_cls):
        self.plugin.send_sms(body='test', to_number='+14155550132')

        mock_client_cls.return_value.messages.create.assert_called_once_with(
            body='test', to='+14155550132', from_='+15550100')


class PushbulletTestCase(TestCase):

    def setUp(self):
        self.plugin = PushBulletNotificationPlugin()

    def response(self, status_code=200, data=None):
        resp = requests.Response()
        resp.status_code = status_code
        resp._content = json.dumps(data or {}).encode()
        return resp

    @patch('lib.pushbullet.requests.Session.request')
    def test_validate_config_accepts_a_token_pushbullet_accepts(self, mock_request):
        mock_request.return_value = self.response(data={'iden': 'user'})
        self.assertEqual(self.plugin.validate_config({'access_token': ' token '}), {'access_token': 'token'})

    @patch('lib.pushbullet.requests.Session.request')
    def test_validate_config_rejects_a_token_pushbullet_rejects(self, mock_request):
        mock_request.return_value = self.response(status_code=401)
        with self.assertRaises(ValidationError):
            self.plugin.validate_config({'access_token': 'bad'})

    @override_settings(SITE_IS_PUBLIC=True)
    @patch('lib.pushbullet.requests.Session.request')
    def test_a_snapshot_is_pushed_as_a_file(self, mock_request):
        mock_request.return_value = self.response()
        self.plugin.call_pushbullet('token', 'title', 'body', 'https://obico/', 'https://obico/snapshot.jpg')
        mock_request.assert_called_once_with('POST', 'https://api.pushbullet.com/v2/pushes', json={
            'type': 'file', 'file_url': 'https://obico/snapshot.jpg', 'file_name': 'Snapshot.jpg',
            'file_type': 'image/jpeg', 'title': 'title', 'body': 'body'})

    @override_settings(SITE_IS_PUBLIC=True)
    @patch('lib.pushbullet.requests.Session.request')
    def test_a_push_pushbullet_refuses_raises(self, mock_request):
        mock_request.return_value = self.response(status_code=400)
        with self.assertRaises(PushbulletError):
            self.plugin.call_pushbullet('token', 'title', 'body', 'https://obico/', '')

    @patch('lib.pushbullet.requests.post')
    @patch('lib.pushbullet.requests.Session.request')
    def test_upload_does_not_send_the_token_to_the_storage_host(self, mock_request, mock_post):
        mock_request.return_value = self.response(
            data={'upload_url': 'https://storage/', 'file_url': 'https://dl/x.jpg', 'data': {'k': 'v'}})
        self.assertEqual(Pushbullet('token').upload_file(b'jpg', 'x.jpg', 'image/jpeg'), 'https://dl/x.jpg')
        mock_post.assert_called_once_with('https://storage/', data={'k': 'v'}, files={'file': b'jpg'})


class SettingsExportTestCase(TestCase):

    def test_exports_only_the_listed_settings(self):
        exported = settings_export(None)['settings']
        self.assertEqual(set(exported), set(settings.SETTINGS_EXPORT))
        with self.assertRaises(ImproperlyConfigured):
            exported['SECRET_KEY']


class DiscordWebhookUrlTestCase(TestCase):

    def setUp(self):
        self.plugin = DiscordNotificationPlugin()

    def test_validate_config_rejects_text_that_is_not_a_webhook_url(self):
        for bad in ('3d Ender printer', 'https://example.com/api/webhooks/1/abc', 'http://discord.com/api/webhooks/1/abc',
                    'https://discord.com/api/webhooks/abc/def'):
            with self.subTest(url=bad):
                with self.assertRaises(ValidationError):
                    self.plugin.validate_config({'webhook_url': bad})

    def test_validate_config_accepts_discord_webhook_urls(self):
        for good in ('https://discord.com/api/webhooks/123456/abc-DEF_123',
                     'https://discordapp.com/api/webhooks/123456/abc',
                     'https://canary.discord.com/api/v10/webhooks/123456/abc',
                     '  https://discord.com/api/webhooks/123456/abc  '):
            with self.subTest(url=good):
                self.assertEqual(
                    self.plugin.validate_config({'webhook_url': good})['webhook_url'], good.strip())

    def test_validate_config_still_allows_clearing_the_url(self):
        self.assertEqual(self.plugin.validate_config({'webhook_url': ''}), {'webhook_url': ''})

    @patch('notifications.plugins.discord.syndicate.build_full_url_for_syndicate', return_value='https://app.example.com/printers/')
    @patch('notifications.plugins.discord.requests.post')
    def test_call_webhook_sends_the_embed(self, post, _):
        post.return_value.ok = True
        self.plugin.call_webhook('base', title='Ender 3', text='Hi', color=0x33a532,
                                 webhook_url='https://discord.com/api/webhooks/1/abc', image_url='https://example.com/a.jpg')

        self.assertEqual(post.call_args.args, ('https://discord.com/api/webhooks/1/abc',))
        body = json.loads(json.dumps(post.call_args.kwargs['json']))
        self.assertEqual(body['username'], 'Obico')
        embed, = body['embeds']
        self.assertEqual(datetime.fromisoformat(embed.pop('timestamp')).utcoffset(), timedelta(0))
        self.assertEqual(embed, {
            'title': 'Ender 3',
            'description': 'Hi',
            'color': 0x33a532,
            'author': {'name': 'Obico Printer Notification', 'url': 'https://app.example.com/printers/',
                       'icon_url': 'https://obico.io/img/favicon.png'},
            'footer': {'text': 'The Obico app'},
            'image': {'url': 'https://example.com/a.jpg'},
        })

    @patch('notifications.plugins.discord.syndicate.build_full_url_for_syndicate', return_value='https://app.example.com/printers/')
    @patch('notifications.plugins.discord.requests.post')
    def test_call_webhook_logs_a_refused_message(self, post, _):
        post.return_value.ok = False
        post.return_value.status_code = 404
        post.return_value.text = 'Unknown Webhook'
        with self.assertLogs('notifications.plugins.discord', 'ERROR') as logs:
            self.plugin.call_webhook('base', title='T', text='x', color=1,
                                     webhook_url='https://discord.com/api/webhooks/1/abc')
        self.assertIn('404: Unknown Webhook', logs.output[0])
        self.assertNotIn('image', post.call_args.kwargs['json']['embeds'][0])


@override_settings(EMAIL_HOST='smtp.example.com')
class EmailUnsubscribeHeadersTestCase(TestCase):
    """Gmail and Yahoo require bulk senders to support one-click unsubscribe
    (RFC 8058): an https List-Unsubscribe URL plus List-Unsubscribe-Post."""

    def setUp(self):
        syndicate, _ = Syndicate.objects.get_or_create(id=1, defaults={'name': 'base'})
        site, _ = Site.objects.get_or_create(domain='testserver', defaults={'name': 'testserver'})
        SiteSyndicate.objects.update_or_create(site=site, defaults={'syndicate': syndicate})
        self.user = User.objects.create(email='headers@example.com', syndicate=syndicate)
        EmailAddress.objects.create(user=self.user, email=self.user.email, verified=True, primary=True)

    def test_notification_email_offers_one_click_unsubscribe(self):
        EmailNotificationPlugin().send_emails(
            user=handler.get_user_context(self.user),
            subject='Test',
            mailing_list='print_done',
            template_path='email/test_email.html',
            ctx={},
        )
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0].message()
        self.assertEqual(message['List-Unsubscribe-Post'], 'List-Unsubscribe=One-Click')
        self.assertIn(
            f'/unsubscribe_email/?unsub_token={self.user.unsub_token}&list=print_done>',
            message['List-Unsubscribe'])


@override_settings(EMAIL_HOST='smtp.example.invalid')
@patch('notifications.plugins.email.time.sleep')
@patch('notifications.plugins.email.EmailMessage.send')
class EmailRetryTestCase(TestCase):

    def send(self):
        from notifications.plugin import UserContext
        user = UserContext(id=1, email='retry@example.invalid', syndicate_name='base', first_name='', last_name='',
                           unsub_token='x', dh_balance=0, is_pro=True)
        EmailNotificationPlugin()._send_email(
            email='retry@example.invalid', subject='s', message='m', headers={}, attachments=None, user=user)

    def test_a_dropped_connection_is_tried_again(self, send, sleep):
        send.side_effect = [smtplib.SMTPServerDisconnected(), smtplib.SMTPResponseException(451, b'later'), 1]
        self.send()
        self.assertEqual((send.call_count, sleep.call_count), (3, 2))

    def test_it_gives_up_after_three_tries(self, send, sleep):
        send.side_effect = smtplib.SMTPServerDisconnected()
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self.send()
        self.assertEqual((send.call_count, sleep.call_count), (3, 2))

    def test_another_error_is_not_tried_again(self, send, sleep):
        send.side_effect = smtplib.SMTPRecipientsRefused({})
        with self.assertRaises(smtplib.SMTPRecipientsRefused):
            self.send()
        self.assertEqual(send.call_count, 1)


@patch.dict('os.environ', {'TELEGRAM_BOT_TOKEN': '123456:test-bot-secret'})
class TelegramErrorWithoutTokenTestCase(TestCase):
    """The Telegram request address holds the bot token. A failed request's error must not."""

    def refused(self, *args, **kwargs):
        raise ConnectionRefusedError(111, 'Connection refused')

    def resolved(self, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('192.0.2.1', 443))]

    def test_connection_failure_does_not_show_the_token(self):
        telebot.apihelper._get_req_session(reset=True)  # no pooled connection
        # Nothing leaves the test: name lookup is answered locally and every connect is refused.
        with patch('socket.getaddrinfo', self.resolved), patch('socket.socket.connect', self.refused):
            with self.assertRaises(requests.exceptions.ConnectionError) as raised:
                TelegramNotificationPlugin().call_telegram(chat_id='1', message='It works!')

        self.assertIn('/bot<TELEGRAM_BOT_TOKEN>/sendMessage', str(raised.exception))
        self.assertNotIn('test-bot-secret', str(raised.exception))
        self.assertTrue(raised.exception.__suppress_context__)


class WebhookSsrfGuardTestCase(TestCase):
    """The webhook URL check must look at the host the HTTP client will truly
    connect to, not a host that only urllib.parse reports."""

    def setUp(self):
        from notifications.plugins.webhook import WebhookNotificationPlugin
        self.plugin = WebhookNotificationPlugin()

    def test_backslash_userinfo_internal_host_is_rejected(self):
        # urllib.parse reads the host as 1.1.1.1, but requests connects to 127.0.0.1.
        with self.assertRaises(ValidationError):
            self.plugin.validate_config({'custom_webhook_URL': 'http://127.0.0.1:9999\\@1.1.1.1/'})

    def test_plain_loopback_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.plugin.validate_config({'custom_webhook_URL': 'http://127.0.0.1:9999/'})

    def test_public_url_is_allowed(self):
        cfg = self.plugin.validate_config({'custom_webhook_URL': 'https://example.com/hook'})
        self.assertEqual(cfg['custom_webhook_URL'], 'https://example.com/hook')


class AppriseSsrfGuardTestCase(TestCase):
    """points_inward must check every host the Apprise service will contact,
    including the SMTP server a mailto URL names with ?smtp=."""

    def setUp(self):
        from notifications.plugins.apprise import AppriseNotificationPlugin
        self.plugin = AppriseNotificationPlugin()

    def test_mailto_with_internal_smtp_is_inward(self):
        self.assertTrue(self.plugin.points_inward(
            'mailto://user:pass@example.com?smtp=127.0.0.1&to=victim@example.com'))

    def test_mailto_validate_config_rejects_internal_smtp(self):
        with self.assertRaises(ValidationError):
            self.plugin.validate_config(
                {'apprise_url': 'mailto://user:pass@example.com?smtp=127.0.0.1&to=victim@example.com'})

    def test_json_to_public_host_is_not_inward(self):
        self.assertFalse(self.plugin.points_inward('json://example.com/path'))

    def test_json_to_loopback_is_inward(self):
        self.assertTrue(self.plugin.points_inward('json://127.0.0.1/path'))


def notification_contexts(config, is_superuser):
    """A failure alert and a print-done notification, for a channel with `config`
    whose owner is or is not the server's admin."""
    from notifications import notification_types
    from notifications.plugin import (
        FailureAlertContext, Feature, PrintContext, PrinterContext, PrinterNotificationContext, UserContext)
    common = dict(
        config=config,
        user=UserContext(id=1, email='owner@example.invalid', syndicate_name='base', first_name='', last_name='',
                         unsub_token='x', dh_balance=0, is_pro=True, is_superuser=is_superuser),
        printer=PrinterContext(id=1, name='printer', pause_on_failure=False, watching_enabled=True),
        print=PrintContext(id=1, filename='a.gcode', started_at=None, ended_at=None, alerted_at=None, alert_overwrite=''),
        extra_context={},
        img_url='',
    )
    return (
        FailureAlertContext(is_warning=False, print_paused=False, **common),
        PrinterNotificationContext(feature=Feature.notify_on_print_done, notification_type=notification_types.PrintDone, **common),
    )


class PrivateAddressForAdminTestCase(TestCase):
    """Failure alerts and print notifications, not only test messages, reach a private
    address when the channel's owner is the server's admin, and only then."""

    @patch('notifications.plugins.webhook.requests.post')
    def test_webhook(self, post):
        from notifications.plugins.webhook import WebhookNotificationPlugin
        post.return_value.is_redirect = False
        plugin = WebhookNotificationPlugin()
        config = {'custom_webhook_URL': 'http://192.168.1.100:8123/hook'}

        # The webhook plugin drops a failed send silently, so the sign is that nothing was posted.
        failure_alert, print_done = notification_contexts(config, is_superuser=False)
        plugin.send_failure_alert(failure_alert)
        plugin.send_printer_notification(print_done)
        post.assert_not_called()

        failure_alert, print_done = notification_contexts(config, is_superuser=True)
        plugin.send_failure_alert(failure_alert)
        plugin.send_printer_notification(print_done)
        self.assertEqual(post.call_count, 2)

    @patch('apprise.Apprise.notify')
    def test_apprise(self, notify):
        from notifications.plugins.apprise import AppriseNotificationPlugin
        plugin = AppriseNotificationPlugin()
        config = {'apprise_url': 'json://192.168.1.100:8123/hook'}

        failure_alert, print_done = notification_contexts(config, is_superuser=False)
        with self.assertRaises(ValidationError):
            plugin.send_failure_alert(failure_alert)
        with self.assertRaises(ValidationError):
            plugin.send_printer_notification(print_done)
        notify.assert_not_called()

        failure_alert, print_done = notification_contexts(config, is_superuser=True)
        plugin.send_failure_alert(failure_alert)
        plugin.send_printer_notification(print_done)
        self.assertEqual(notify.call_count, 2)
