"""Local routing only. Never inspect credentials, contact a server or issue a receipt."""
def route(selected, *, cli_authorized=False):
    """selected is the user's intended transport, never inferred from installed tools."""
    if selected == "mcp":
        return "stop_mcp_unverified"
    if selected == "cli" and cli_authorized is True:
        return "cli_preflight"
    return "stop_unconfirmed"
