"""Unit tests for client_request_token cache-bypass logic in start_query_execution."""

from unittest.mock import MagicMock, patch

from awswrangler.athena._cache import _CacheInfo
from awswrangler.athena._executions import start_query_execution

_MOD = "awswrangler.athena._executions"
_FAKE_QUERY_ID = "qid-00000000-0000-0000-0000-000000000000"


@patch(f"{_MOD}._get_workgroup_config", return_value=MagicMock())
@patch(f"{_MOD}._start_query_execution", return_value=_FAKE_QUERY_ID)
@patch(f"{_MOD}._check_for_cached_results")
def test_with_token_skips_cache_and_forwards_token(mock_cache, mock_start, _mock_wg):
    """When client_request_token is provided, _check_for_cached_results must NOT be called
    and the token must be forwarded as-is to _start_query_execution."""
    token = "idempotency-token-abc-123"

    result = start_query_execution(
        sql="SELECT 1",
        database="test_db",
        client_request_token=token,
    )

    mock_cache.assert_not_called()
    mock_start.assert_called_once()
    assert mock_start.call_args.kwargs["client_request_token"] == token
    assert result == _FAKE_QUERY_ID


@patch(f"{_MOD}._get_workgroup_config", return_value=MagicMock())
@patch(f"{_MOD}._start_query_execution", return_value=_FAKE_QUERY_ID)
@patch(f"{_MOD}._check_for_cached_results", return_value=_CacheInfo(has_valid_cache=False))
def test_without_token_calls_cache_check(mock_cache, mock_start, _mock_wg):
    """When client_request_token is omitted, _check_for_cached_results must be called."""
    result = start_query_execution(
        sql="SELECT 1",
        database="test_db",
    )

    mock_cache.assert_called_once()
    mock_start.assert_called_once()
    assert result == _FAKE_QUERY_ID
