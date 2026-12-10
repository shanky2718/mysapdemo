"""SAP Business Technology Platform (BTP) Integration Readiness Layer.

Provides clean service interfaces for future integration with:
- SAP Build Process Automation (approval workflows)
- SAP Analytics Cloud (enterprise sustainability dashboards)
- SAP S/4HANA Utility & Water Management records

Currently operates strictly in 'Planned / Demo Mode' without requiring
live SAP credentials or outbound network connectivity.
"""

from datetime import datetime, timezone
from app.config import get_settings


class SAPBTPIntegrationService:
    """Adapter layer simulating SAP BTP OData/Workflow payloads for future rollout."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def get_connection_status(self) -> dict:
        return {
            "status_label": "SAP BTP integration: Planned / Demo Mode",
            "mode": self.settings.sap_btp_mode,
            "connected": False,
            "live_credentials_configured": False,
            "planned_endpoint": self.settings.sap_btp_endpoint,
            "supported_services": [
                {
                    "service": "SAP Build Process Automation",
                    "purpose": "Enterprise escalation & multi-tier approval sync",
                    "state": "Planned / Demo Payload Ready",
                },
                {
                    "service": "SAP Analytics Cloud (SAC)",
                    "purpose": "Corporate ESG & water stewardship KPI feed",
                    "state": "Planned / Demo Schema Ready",
                },
                {
                    "service": "SAP S/4HANA Plant Maintenance",
                    "purpose": "Blowdown chemical dosing & utility cost settlement",
                    "state": "Planned / Demo Adapter Ready",
                },
            ],
        }

    def build_approval_sync_envelope(
        self,
        recommendation_code: str,
        decision: str,
        operator_username: str,
        estimated_cost_inr: float,
        reuse_l: float,
        freshwater_l: float,
    ) -> dict:
        """Build an SAP BTP-compatible CloudEvents/OData payload without transmitting externally."""
        return {
            "sap_btp_mode": "Planned / Demo Mode (Local Simulation Only)",
            "event_type": "com.aquaopt.cooling.approval.v1",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": {
                "RecommendationCode": recommendation_code,
                "ApprovalDecision": decision.upper(),
                "ReviewedBy": operator_username,
                "RecommendedReuseLitres": reuse_l,
                "RecommendedFreshwaterLitres": freshwater_l,
                "EstimatedDailyCostINR": estimated_cost_inr,
                "PlantCode": "DC-BLR-01",
            },
            "transmission_status": "STAGED_LOCALLY_NOT_SENT",
        }
