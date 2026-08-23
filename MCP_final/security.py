"""
security.py
Authorization & Role-Based Access Control (RBAC) for Grid Operations.
"""
from typing import Dict, Any, List

# Role Permissions Mapping
ROLE_PERMISSIONS: Dict[str, List[str]] = {
    "VIEWER": ["ping_smart_meter_telemetry"],
    "FIELD_TECH": ["ping_smart_meter_telemetry", "process_field_crew_webhook"],
    "DISPATCHER": ["ping_smart_meter_telemetry", "process_field_crew_webhook", "request_high_voltage_circuit_isolation"],
    "GRID_OPERATOR": ["ping_smart_meter_telemetry", "process_field_crew_webhook", "request_high_voltage_circuit_isolation", "override_circuit_lockout"]
}


class SecurityContext:
    def __init__(self, user_id: str, roles: List[str]):
        self.user_id = user_id
        self.roles = roles

    def authorize_action(self, action_name: str) -> bool:
        """Verifies if user's roles permit performing the specified grid action."""
        for role in self.roles:
            allowed_actions = ROLE_PERMISSIONS.get(role, [])
            if action_name in allowed_actions:
                return True
        return False


def validate_grid_security(user_id: str, roles: List[str], required_action: str) -> Dict[str, Any]:
    """
    Validation helper to enforce security authorization prior to executing high-voltage actions.
    """
    sec_ctx = SecurityContext(user_id=user_id, roles=roles)
    is_authorized = sec_ctx.authorize_action(required_action)
    
    if not is_authorized:
        raise PermissionError(
            f"SECURITY VIOLATION: User '{user_id}' with roles {roles} "
            f"is NOT authorized to perform action '{required_action}'."
        )
    
    return {"authorized": True, "user_id": user_id, "action": required_action}