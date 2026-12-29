"""
Tests for the AWS Signature Version 4 signing of Bedrock requests
"""

from datetime import datetime, timezone

import pytest

from safety_agent.providers import bedrock
from safety_agent.providers.bedrock import bedrock_provider

BODY = '{"messages": []}'
ARN = "arn:aws:bedrock:us-east-1:123456789012"


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


# Expected signatures were computed with botocore's SigV4Auth for the same URL,
# body, time and (fake) credentials.
@pytest.mark.parametrize(
    "model, signature",
    [
        pytest.param(
            "us.anthropic.claude-sonnet-4-6",
            "d9d55baff3b21c03dd33edd1083d5833c644e87bc964db589087976a5b15c362",
            id="no-colon",
        ),
        pytest.param(
            "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            "fbfd6a92f81c2a1c3d7fe1b8e0b471927198a6d15827ae524dc560c109b00f8b",
            id="colon",
        ),
        pytest.param(
            "us.anthropic.claude-3-5-sonnet-20241022-v2%3A0",
            "06512fe490e52ed9b7767171f2a9bec0f22c0cd215197aa9a01720c9deb2babd",
            id="already-encoded-colon",
        ),
        pytest.param(
            f"{ARN}:inference-profile/us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            "6caef6cd9d2db81a0bc564b25476005fa33c92cec0049ca22dd0a4530da6d9d1",
            id="inference-profile-arn",
        ),
        pytest.param(
            f"{ARN}:application-inference-profile/abc123def456",
            "9ae4dffb5c57c60fc7b9af9bc79a9d6659bccf143439f20dd0c92ebad9be0e9e",
            id="application-inference-profile-arn",
        ),
    ],
)
def test_signature_matches_botocore(monkeypatch, model, signature):
    monkeypatch.setenv("AWS_BEDROCK_REGION", "us-east-1")
    monkeypatch.setattr(bedrock, "datetime", FixedDatetime)

    url = bedrock_provider.build_url(bedrock_provider.base_url, model)
    headers = bedrock_provider.get_signed_headers(url, "POST", BODY, "AKID:SECRET")

    assert headers["Authorization"].endswith(f"Signature={signature}")
