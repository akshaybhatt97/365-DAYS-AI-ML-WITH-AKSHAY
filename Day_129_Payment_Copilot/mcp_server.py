"""Case-scoped, read-only MCP server. Synthetic records only."""
import argparse
from mcp.server.fastmcp import FastMCP
from payment_tools import CASES, read_evidence

def make_server(case_id):
    if case_id not in CASES:
        raise ValueError('Unknown case')
    mcp = FastMCP('payment-evidence')
    @mcp.tool()
    def get_ledger() -> dict:
        """Read the scoped payment's ledger, gross amount and refunds (paise)."""
        return read_evidence(case_id, 'ledger')
    @mcp.tool()
    def get_settlement() -> dict:
        """Read bank credits, fees and settlement status (paise)."""
        return read_evidence(case_id, 'settlement')
    @mcp.tool()
    def get_risk() -> dict:
        """Read transaction risk flags."""
        return read_evidence(case_id, 'risk')
    @mcp.tool()
    def get_dispute() -> dict:
        """Read dispute status."""
        return read_evidence(case_id, 'dispute')
    return mcp

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('case_id', choices=sorted(CASES))
    make_server(parser.parse_args().case_id).run(transport='stdio')
