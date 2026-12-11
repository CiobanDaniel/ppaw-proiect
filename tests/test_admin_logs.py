import logging
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from starlette.requests import Request
from starlette.responses import Response
from fastapi import HTTPException

from backend.admin.log_store import RecentLogHandler, recent_logs
from backend.admin.logs import logs_data, require_admin_route
from backend.admin.common import templates
from backend.main import protect_admin_area


def request(path):
    return Request({'type': 'http', 'method': 'GET', 'path': path, 'raw_path': path.encode(),
                    'query_string': b'', 'headers': [], 'server': ('test', 80), 'scheme': 'http'})


class RecentLogTests(unittest.TestCase):
    def test_handler_is_bounded_and_newest_first(self):
        handler = RecentLogHandler(capacity=2)
        for number in range(3):
            record = logging.LogRecord('uvicorn.error.ppaw.test', logging.INFO, '', 0, 'event %s', (number,), None)
            handler.handle(record)
        self.assertEqual([item['message'] for item in handler.snapshot()], ['event 2', 'event 1'])

    def test_application_events_are_collected(self):
        logging.getLogger('uvicorn.error.ppaw.tests').warning('test-safe-message')
        self.assertTrue(any(event['message'] == 'test-safe-message' for event in recent_logs.snapshot()))

    def test_logs_require_admin_session(self):
        with patch('backend.main.AccessSessionService') as access:
            access.return_value.get_active_session.return_value = None
            response = asyncio.run(protect_admin_area(request('/admin/loguri/date'), AsyncMock()))
        self.assertEqual(response.status_code, 303)
        self.assertIn('/admin/login', response.headers['location'])

    def test_unprefixed_route_cannot_bypass_admin(self):
        response = asyncio.run(protect_admin_area(request('/loguri/date'), AsyncMock()))
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers['location'], '/admin/loguri/date')

    def test_log_router_requires_authenticated_admin_context(self):
        with self.assertRaises(HTTPException):
            require_admin_route(request('/loguri/date'))

    def test_authenticated_non_admin_is_redirected(self):
        with patch('backend.main.AccessSessionService') as access, patch('backend.main.get_active_admin', return_value=None):
            access.return_value.get_active_session.return_value = SimpleNamespace(id_utilizator=2)
            response = asyncio.run(protect_admin_area(request('/admin/loguri/date'), AsyncMock()))
        self.assertEqual(response.status_code, 303)
        self.assertIn('/admin/login', response.headers['location'])

    def test_page_template_is_available(self):
        self.assertIsNotNone(templates.env.get_template('admin/logs/index.html'))

    def test_admin_can_read_events_without_browser_cache(self):
        with patch('backend.main.AccessSessionService') as access, patch('backend.main.get_active_admin') as admin:
            access.return_value.get_active_session.return_value = SimpleNamespace(id_utilizator=1)
            admin.return_value = SimpleNamespace(id=1)
            call_next = AsyncMock(return_value=Response(status_code=200))
            response = asyncio.run(protect_admin_area(request('/admin/loguri/date'), call_next))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(call_next.await_count, 1)
        response = logs_data()
        self.assertEqual(response.headers['cache-control'], 'no-store')
        self.assertIn(b'events', response.body)
