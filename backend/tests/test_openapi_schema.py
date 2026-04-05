"""Smoke: OpenAPI schema generates without error (drf-spectacular)."""

import pytest
from django.test import RequestFactory
from drf_spectacular.generators import SchemaGenerator
from rest_framework.request import Request


@pytest.mark.django_db
def test_openapi_schema_generates():
    factory = RequestFactory()
    django_request = factory.get("/api/schema/", HTTP_HOST="localhost")
    request = Request(django_request)
    schema = SchemaGenerator().get_schema(request=request, public=True)
    assert schema["openapi"] == "3.0.3"
    assert "/api/v1/me/" in schema["paths"]
