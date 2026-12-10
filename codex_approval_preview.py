"""Inspect explicitly supplied Codex app-server approval envelopes offline."""

APPROVAL_METHODS = {
    "item/commandExecution/requestApproval",
    "item/fileChange/requestApproval",
    "item/permissions/requestApproval",
}


def preview_request(envelope):
    if not isinstance(envelope, dict) or envelope.get("method") not in APPROVAL_METHODS:
        raise ValueError("Select a supported Codex app-server approval request")
    request_id = envelope.get("id")
    params = envelope.get("params")
    if type(request_id) not in (str, int) or not isinstance(params, dict):
        raise ValueError("Invalid approval envelope")
    identifiers = {key: params.get(key) for key in ("threadId", "turnId", "itemId")}
    if any(not isinstance(value, str) or not value.strip() for value in identifiers.values()):
        raise ValueError("Approval request lacks thread, turn or item identifiers")
    if "result" in envelope or "error" in envelope:
        raise ValueError("Approval input must be a server request")
    return {"method": envelope["method"], "request_id": request_id, **identifiers,
            "scope": {key: params[key] for key in ("reason", "command", "cwd", "grantRoot",
                                                   "permissions", "networkApprovalContext") if key in params},
            "provenance": "OWNER_SELECTED_UNVERIFIED",
            "external_provider_connected": False, "forwarded": False}
