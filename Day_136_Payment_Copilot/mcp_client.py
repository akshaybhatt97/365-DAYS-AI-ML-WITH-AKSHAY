"""MCP v1 SDK client; one subprocess/session per investigation."""
import asyncio, json, sys
from pathlib import Path
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from payment_tools import CASES, REQUIRED

@asynccontextmanager
async def payment_session(case_id):
    if case_id not in CASES:
        raise ValueError('Unknown case')
    params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name('mcp_server.py').resolve()), case_id])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {t.name for t in tools.tools}
            expected = {'get_'+k for k in REQUIRED}
            if names != expected:
                raise RuntimeError(f'Unexpected tool inventory: {names}')
            print('MCP tools/list:', sorted(names), file=sys.stderr, flush=True)
            yield session

async def fetch(session, kind):
    if kind not in REQUIRED:
        raise ValueError('Tool is not allowed')
    result = await session.call_tool('get_'+kind, arguments={})
    if result.isError:
        raise RuntimeError('MCP tool returned an error')
    data = getattr(result, 'structuredContent', None)
    if data is None:
        if len(result.content) != 1 or result.content[0].type != 'text':
            raise ValueError('Expected a JSON object')
        data = json.loads(result.content[0].text)
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    print('MCP tools/call:', 'get_'+kind, json.dumps(data), file=sys.stderr, flush=True)
    return data

async def smoke(case_id):
    from payment_tools import safety_gate, full_evidence
    async with payment_session(case_id) as session:
        evidence = {kind: await fetch(session, kind) for kind in sorted(REQUIRED)}
        assert evidence == full_evidence(case_id), 'Transport changed the evidence'
        print('Protocol smoke test passed:', safety_gate(evidence))

if __name__ == '__main__':
    asyncio.run(smoke(sys.argv[1] if len(sys.argv)>1 else 'P003'))
