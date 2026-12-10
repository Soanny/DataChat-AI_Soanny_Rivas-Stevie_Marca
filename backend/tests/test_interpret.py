import asyncio

import httpx
import pytest

from app import interpret as module


def provider(monkeypatch, payload, status=200):
    monkeypatch.setenv('GEMINI_API_KEY', 'key-for-unit-tests')
    monkeypatch.setenv('GEMINI_MODEL', 'model-for-unit-tests')
    original_client = httpx.AsyncClient

    def handle(request):
        assert request.headers['x-goog-api-key'] == 'key-for-unit-tests'
        assert 'key-for-unit-tests' not in str(request.url)
        return httpx.Response(status, json=payload)

    monkeypatch.setattr(module.httpx, 'AsyncClient', lambda **kwargs: original_client(
        transport=httpx.MockTransport(handle), **kwargs))


def test_valid_interpretation(monkeypatch):
    provider(monkeypatch, {'candidates': [{'content': {'parts': [
        {'thought': True, 'text': 'not part of the answer'},
        {'text': '{"action":"select","table":"productos","filters":[{"column":"precio","operator":"lt","value":100}]}'}
    ]}}]})
    operation = asyncio.run(module.interpret('Productos de menos de 100 soles'))
    assert operation.action == 'select'
    assert operation.filters[0].value == '100'


@pytest.mark.parametrize('payload', [
    {'candidates': []},
    {'candidates': [{'content': {'parts': [{'text': 'not valid json'}]}}]},
    {'candidates': [{'content': {'parts': [{'text': '{"action":"delete","table":"productos"}'}]}}]},
    {'candidates': [{'content': {'parts': [{'text': '{"action":"select","table":"auth.users"}'}]}}]},
])
def test_unusable_model_response_requests_clarification(monkeypatch, payload):
    provider(monkeypatch, payload)
    operation = asyncio.run(module.interpret('Una instruccion'))
    assert operation.action == 'clarify'
    assert operation.message


def test_provider_quota_failure_is_not_a_success(monkeypatch):
    provider(monkeypatch, {'error': {'message': 'Quota exceeded'}}, status=429)
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(module.interpret('Mostrar productos'))
