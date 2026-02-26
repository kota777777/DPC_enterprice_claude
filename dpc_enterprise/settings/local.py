from .base import *

DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver', '0.0.0.0']

SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Use SQLite when PostgreSQL is not available (no Docker)
import os as _os
_use_sqlite = _os.environ.get('USE_SQLITE', '').lower() in ('1', 'true', 'yes')
_pg_available = False

if not _use_sqlite:
    try:
        import psycopg2
        import socket
        _s = socket.socket()
        _s.settimeout(1)
        _s.connect(('localhost', 5432))
        _s.close()
        _pg_available = True
    except Exception:
        pass

if not _pg_available:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# debug_toolbar は必要なら手動で有効化
# INSTALLED_APPS += ['debug_toolbar']
# MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
# INTERNAL_IPS = ['127.0.0.1']
