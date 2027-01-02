import copy
from pathlib import Path

from configurations import importer
from configurations import values
from django.core.exceptions import ImproperlyConfigured

from oldp.settings import BaseConfiguration, DevConfiguration, ProdConfiguration

from oldp_de.courts_de.apps import CourtTypesDE

importer.install()

_PACKAGE_DIR = Path(__file__).resolve().parent


class BaseDEConfiguration(BaseConfiguration):
    """
    Settings for the German OLDP Theme

    - We basically just add a template directory such that we can override the original template files.
    - You can also add Germany-specific apps or processing steps.

    """

    COURT_JURISDICTIONS = {  # name: regex
        'Arbeitsgerichtsbarkeit': 'arbeitsgericht',
        'Sozialgerichtsbarkeit': 'sozialgericht',
        'Ordentliche Gerichtsbarkeit': 'amtsgericht|landgericht|schifffahrtsgericht|dienstgericht|patentgericht',
        'Berufsgerichtsbarkeit': 'berufsgericht',
        'Finanzgerichtsbarkeit': 'finanzgericht',
        'Verwaltungsgerichtsbarkeit': 'verwaltungsgericht',
        'Verfassungsgerichtsbarkeit': 'verfassungsgericht|staatsgerichtshof'
    }

    COURT_LEVELS_OF_APPEAL = {  # name: regex
        'Amtsgericht': 'amtsgericht',
        'Oberlandesgericht': 'oberlandesgericht|oberstes landes',
        'Landgericht': 'landgericht',
        'Bundesgericht': 'bund',
    }

    COURT_TYPES = CourtTypesDE()

    LANGUAGE_CODE = 'de'

    # German legal/info pages (Impressum, Datenschutz, AGB) served as markdown
    # at /pages/<slug>/ by oldp.apps.pages. Overrides the base placeholder dir;
    # a DJANGO_MARKDOWN_PAGES_DIR env var still wins (e.g. to load the texts from
    # a private deployment repo mounted into the container).
    MARKDOWN_PAGES_DIR = values.Value(str(_PACKAGE_DIR / 'content' / 'pages'))

    # Listing in the official MCP Registry, rendered into server.json by OLDP's
    # ``manage.py mcp_server_json`` (version and URLs come from OLDP / SITE_URL).
    # The registry name cannot be changed after the first publish; title and
    # description are limited to 100 characters each.
    MCP_REGISTRY_NAME = values.Value('io.openlegaldata/de', environ_name='MCP_REGISTRY_NAME')
    MCP_REGISTRY_TITLE = values.Value('Open Legal Data (Germany)', environ_name='MCP_REGISTRY_TITLE')
    MCP_REGISTRY_DESCRIPTION = values.Value(
        'German court decisions (Rechtsprechung) and laws (Gesetze) with citation graph and citation checks.',
        environ_name='MCP_REGISTRY_DESCRIPTION',
    )

    @classmethod
    def post_setup(cls):
        super().post_setup()

        # Add oldp_de templates at the beginning of list
        cls.TEMPLATES[0]['DIRS'].insert(0, str(_PACKAGE_DIR / 'assets' / 'templates'))
        cls.STATICFILES_DIRS.insert(0, str(_PACKAGE_DIR / 'assets' / 'static'))


class DevDEConfiguration(BaseDEConfiguration, DevConfiguration):
    DEBUG = True

    INSTALLED_APPS = DevConfiguration.INSTALLED_APPS
    MIDDLEWARE = DevConfiguration.MIDDLEWARE


def _prod_logging():
    """Return the base logging config with the app loggers at INFO."""
    config = copy.deepcopy(BaseDEConfiguration.LOGGING)
    config['loggers']['oldp']['level'] = 'INFO'
    config['loggers']['refex']['level'] = 'INFO'
    return config


class ProdDEConfiguration(BaseDEConfiguration, ProdConfiguration):
    # django-configurations takes a setting from the first base class that
    # has it. BaseDEConfiguration inherits every setting of BaseConfiguration,
    # so a value that ProdConfiguration overrides does not arrive here: it has
    # to be declared again in this class.
    DEBUG = False

    # Read from DJANGO_SECRET_KEY; the app does not start without it.
    SECRET_KEY = values.SecretValue()

    ALLOWED_HOSTS = values.ListValue(['de.openlegaldata.io', 'localhost'])

    # Read from DJANGO_ADMINS ("Name,mail;Name,mail"). Django mails these
    # addresses a report for every server error (HTTP 500). Empty: no mails.
    ADMINS = values.SingleNestedTupleValue()

    # Those reports keep the traceback and leave out the request that failed
    # (URL parameters, form data, cookies, headers).
    DEFAULT_EXCEPTION_REPORTER = (
        'oldp.utils.log_privacy.RequestFreeExceptionReporter'
    )

    # The oldp and refex loggers at INFO, not DEBUG. A dict and not a property
    # as in ProdConfiguration: the setup reads LOGGING from the class.
    LOGGING = _prod_logging()

    @classmethod
    def post_setup(cls):
        super().post_setup()

        # The default key is in the public source code. Whoever knows the key
        # can forge everything that is signed with it.
        if cls.SECRET_KEY == BaseConfiguration.SECRET_KEY:
            raise ImproperlyConfigured(
                'Production needs its own DJANGO_SECRET_KEY; '
                'the default key is public and not accepted.'
            )
