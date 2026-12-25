import pytest
import requests

from image_url import allowed_image, parse_allowed_hosts

HOSTS = parse_allowed_hosts('web:3334, HTTP://Cam.lan, ,storage.googleapis.com,[fd00::1]:8080')


def test_entries_can_be_hosts_ports_or_urls():
    assert HOSTS == [('web', 3334), ('cam.lan', None), ('storage.googleapis.com', None), ('fd00::1', 8080)]
    assert parse_allowed_hosts('') == []


@pytest.mark.parametrize('address, url', [
    ('http://web:3334/media/a.jpg?digest=x%2Fy&t=1', 'http://web:3334/media/a.jpg?digest=x%2Fy&t=1'),
    ('http://CAM.lan:8080/?action=snapshot', 'http://cam.lan:8080/?action=snapshot'),
    ('https://cam.lan', 'https://cam.lan/'),
    ('http://[fd00::1]:8080/a.jpg', 'http://[fd00::1]:8080/a.jpg'),
])
def test_allowed_addresses_are_requested_unchanged(address, url):
    assert allowed_image(address, HOSTS).url == url


@pytest.mark.parametrize('address', [
    'http://web/a.jpg',
    'http://web:3335/a.jpg',
    'http://169.254.169.254/latest/meta-data/',
    'http://cam.lan.evil.example/a.jpg',
    'http://evil.example/storage.googleapis.com',
    'http://cam.lan@evil.example/a.jpg',
    'file:///etc/passwd',
    'ftp://cam.lan/a.jpg',
    'http://cam.lan:notaport/',
    'http://[broken/',
    'cam.lan/a.jpg',
    '',
])
def test_other_addresses_are_refused(address):
    assert allowed_image(address, HOSTS) is None


def test_nothing_is_allowed_without_hosts():
    assert allowed_image('http://web:3334/a.jpg', []) is None


def test_camera_password_is_kept():
    image = allowed_image('http://me:p%40ss@cam.lan/a.jpg', HOSTS)
    assert image.url == 'http://cam.lan/a.jpg'
    assert image.auth == ('me', 'p@ss')


def test_address_that_parsers_read_differently_goes_to_the_allowed_host():
    image = allowed_image('http://evil.example\\@cam.lan/a.jpg', HOSTS)
    assert requests.Request('GET', image.url).prepare().url == 'http://cam.lan/a.jpg'
