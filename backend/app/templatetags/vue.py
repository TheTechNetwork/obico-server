from django import template
from django.conf import settings
from django.templatetags.static import static
from django.utils.html import format_html, format_html_join

register = template.Library()

# What each bundle is built from. Keep in step with frontend/vite.config.mjs.
SOURCES = {
    'root': 'src/main.js',
    'styles': 'src/styles/index.js',
}


@register.simple_tag
def bundle(name):
    """Load a frontend bundle, from the build or straight from the Vite dev server."""
    if settings.WEBPACK_LOADER_ENABLED:
        paths = ('@vite/client', SOURCES[name])
        return format_html_join(
            '\n', '<script type="module" src="{}/{}"></script>',
            ((settings.VITE_DEV_SERVER_URL, path) for path in paths))

    return format_html(
        '<script type="module" src="{}"></script>\n<link rel="stylesheet" href="{}">',
        static(f'frontend/js/{name}.js'), static(f'frontend/css/{name}.css'))
