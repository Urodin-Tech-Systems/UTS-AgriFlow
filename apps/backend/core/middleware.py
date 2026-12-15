"""Tenant resolution middleware.

Stashes the *requested* organisation id on the request. This value is
unverified — organisation services must validate active membership
before establishing tenant context (ADR-0003/0004).
"""

import re
import uuid

_ORG_PATH_RE = re.compile(r"/organisations/([0-9a-fA-F-]{36})/")


class TenantResolutionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        requested = None
        match = _ORG_PATH_RE.search(request.path)
        if match:
            try:
                requested = uuid.UUID(match.group(1))
            except ValueError:
                requested = None
        if requested is None:
            header = request.headers.get("X-Organisation-Id")
            if header:
                try:
                    requested = uuid.UUID(header)
                except (ValueError, TypeError):
                    requested = None
        request.requested_organisation_id = requested
        request.session_active_organisation_id = request.session.get("active_org_id")
        return self.get_response(request)
