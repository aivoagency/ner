"""
cPanel / Passenger WSGI entry point.

In cPanel → Setup Python App:
  - Application startup file: passenger_wsgi.py
  - Application entry point: application
"""

import os
import sys

# cPanel injects VIRTUAL_ENV; ensure project root is on path
APP_ROOT = os.path.dirname(os.path.abspath(__file__))
if APP_ROOT not in sys.path:
    sys.path.insert(0, APP_ROOT)

from app import app as application
