"""The few Pushbullet API calls Obico makes. https://docs.pushbullet.com/"""
import requests

API_URL = 'https://api.pushbullet.com/v2'


class PushbulletError(Exception):
    pass


class Pushbullet:

    def __init__(self, access_token):
        self._session = requests.Session()
        self._session.auth = (access_token, '')

    def _call(self, method, path, **kwargs):
        resp = self._session.request(method, f'{API_URL}/{path}', **kwargs)
        if not resp.ok:
            raise PushbulletError(f'{resp.status_code}: {resp.text}')
        return resp.json()

    def check_token(self):
        self._call('GET', 'users/me')

    def upload_file(self, content, file_name, file_type):
        """Upload to Pushbullet's storage and return the URL to use in push_file."""
        upload = self._call('POST', 'upload-request', json={'file_name': file_name, 'file_type': file_type})
        # upload_url is a pre-signed URL on another host: the access token must not go with it.
        requests.post(upload['upload_url'], data=upload.get('data'), files={'file': content}).raise_for_status()
        return upload['file_url']

    def push_file(self, file_url, file_name, file_type, title, body):
        return self._call('POST', 'pushes', json={
            'type': 'file', 'file_url': file_url, 'file_name': file_name, 'file_type': file_type,
            'title': title, 'body': body})

    def push_link(self, title, url, body):
        return self._call('POST', 'pushes', json={'type': 'link', 'title': title, 'url': url, 'body': body})
