"""Unit tests verifying client_request_token bypasses local cache in Athena query execution."""

from unittest.mock import MagicMock, patch

import pytest

import awswrangler as wr
from awswrangler.athena._utils import _WorkGroupConfig

_FAKE_WG_CONFIG = _WorkGroupConfig(
    enforced=False,
    s3_output="s3://bucket/output",
    encryption=None,
    kms_key=None,
    managed_results=True,
)


class TestStartQueryExecutionClientRequestToken:
    """Tests for wr.athena.start_query_execution with client_request_token."""

    def test_token_skips_cache_check(self):
        """When client_request_token is provided, _check_for_cached_results must NOT be called."""
        with patch(
            "awswrangler.athena._executions._check_for_cached_results"
        ) as mock_cache, patch(
            "awswrangler.athena._executions._get_workgroup_config",
            return_value=_FAKE_WG_CONFIG,
        ), patch(
            "awswrangler.athena._executions._start_query_execution",
            return_value="query-id-123",
        ):
            wr.athena.start_query_execution(
                sql="SELECT 1",
                database="db",
                client_request_token="my-unique-token",
            )
            mock_cache.assert_not_called()

    def test_no_token_triggers_cache_check(self):
        """When client_request_token is NOT provided, _check_for_cached_results must be called."""
        with patch(
            "awswrangler.athena._executions._check_for_cached_results",
            return_value=wr.athena._read._CacheInfo(has_valid_cache=False),
        ) as mock_cache, patch(
            "awswrangler.athena._executions._get_workgroup_config",
            return_value=_FAKE_WG_CONFIG,
        ), patch(
            "awswrangler.athena._executions._start_query_execution",
            return_value="query-id-123",
        ):
            wr.athena.start_query_execution(
                sql="SELECT 1",
                database="db",
            )
            mock_cache.assert_called_once()

    def test_token_passed_through_to_internal_start(self):
        """client_request_token must be forwarded as-is to _start_query_execution."""
        token = "idempotency-token-abc"
        with patch(
            "awswrangler.athena._executions._check_for_cached_results"
        ), patch(
            "awswrangler.athena._executions._get_workgroup_config",
            return_value=_FAKE_WG_CONFIG,
        ), patch(
            "awswrangler.athena._executions._start_query_execution",
            return_value="query-id-123",
        ) as mock_start:
            wr.athena.start_query_execution(
                sql="SELECT 1",
                database="db",
                client_request_token=token,
            )
            mock_start.assert_called_once()
            assert mock_start.call_args.kwargs["client_request_token"] == token


class TestReadSqlQueryClientRequestToken:
    """Tests for wr.athena.read_sql_query with client_request_token."""

    @pytest.fixture()
    def _mock_read_chain(self):
        """Mock the internal call chain of read_sql_query so no AWS calls happen."""
        mock_metadata = MagicMock()
        mock_metadata.execution_id = "query-id-456"
        mock_metadata.dtype = {}
        mock_metadata.parse_timestamps = []
        mock_metadata.parse_dates = []
        mock_metadata.parse_geometry = []
        mock_metadata.converters = {}
        mock_metadata.binaries = []
        mock_metadata.output_location = "s3://bucket/output/query-id-456.csv"
        mock_metadata.manifest_location = None
        mock_metadata.raw_payload = {}

        with patch(
            "awswrangler.athena._read._check_for_cached_results"
        ) as mock_cache, patch(
            "awswrangler.athena._read._get_workgroup_config",
            return_value=_FAKE_WG_CONFIG,
        ), patch(
            "awswrangler.athena._read._start_query_execution",
            return_value="query-id-456",
        ) as mock_start, patch(
            "awswrangler.athena._read._get_query_metadata",
            return_value=mock_metadata,
        ), patch(
            "awswrangler.athena._read._fetch_api_result",
            return_value=wr.pandas.DataFrame({"c0": [1]}),
        ):
            yield {"cache": mock_cache, "start": mock_start}

    def test_token_skips_cache_check(self, _mock_read_chain):
        """When client_request_token is provided, _check_for_cached_results must NOT be called."""
        wr.athena.read_sql_query(
            sql="SELECT 1",
            database="db",
            ctas_approach=False,
            client_request_token="my-unique-token",
        )
        _mock_read_chain["cache"].assert_not_called()

    def test_no_token_triggers_cache_check(self, _mock_read_chain):
        """When client_request_token is NOT provided, _check_for_cached_results must be called."""
        wr.athena.read_sql_query(
            sql="SELECT 1",
            database="db",
            ctas_approach=False,
        )
        _mock_read_chain["cache"].assert_called_once()

    def test_token_passed_through_to_internal_start(self, _mock_read_chain):
        """client_request_token must be forwarded as-is to _start_query_execution."""
        token = "idempotency-token-xyz"
        wr.athena.read_sql_query(
            sql="SELECT 1",
            database="db",
            ctas_approach=False,
            client_request_token=token,
        )
        _mock_read_chain["start"].assert_called_once()
        assert _mock_read_chain["start"].call_args.kwargs["client_request_token"] == token
