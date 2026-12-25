"""Which image addresses /p/ may download from.

An allowed address is rebuilt from the entry it matched, so the host that gets the
request always comes from the configuration and never from the caller's text. Checking
the caller's address and then requesting it as is would trust two URL parsers to agree:
`http://evil.example\\@web/` is the host `web` to urlsplit and `evil.example` to urllib3.
"""

from collections import namedtuple
from urllib.parse import unquote, urlsplit

Image = namedtuple('Image', 'url host auth')


def parse_allowed_hosts(raw):
    """Turn 'web:3334, http://cam.lan' into [('web', 3334), ('cam.lan', None)]. No port means any port."""
    hosts = []
    for entry in raw.split(','):
        entry = entry.strip().lower()
        if entry:
            parts = urlsplit(entry if '://' in entry else '//' + entry)
            if parts.hostname:
                hosts.append((parts.hostname, parts.port))
    return hosts


def allowed_image(address, allowed_hosts):
    """Return the Image to request for this address, or None when its host is not allowed."""
    try:
        parts = urlsplit(address)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ('http', 'https'):
        return None
    default_port = 443 if parts.scheme == 'https' else 80
    for host, allowed_port in allowed_hosts:
        if parts.hostname == host and allowed_port in (None, port or default_port):
            break
    else:
        return None
    netloc = '[{}]'.format(host) if ':' in host else host
    if port is not None:
        netloc += ':{}'.format(port)
    url = '{}://{}{}'.format('https' if parts.scheme == 'https' else 'http', netloc, parts.path or '/')
    if parts.query:
        url += '?' + parts.query
    auth = None
    if parts.username is not None:
        auth = (unquote(parts.username), unquote(parts.password or ''))
    return Image(url, host, auth)
