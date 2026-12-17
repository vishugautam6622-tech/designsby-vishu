"""Thin client for the Windsor.ai MCP server, authenticated with WINDSOR_API_KEY."""
import asyncio, json, os, time
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from . import config

URL = os.getenv("WINDSOR_MCP_URL", "https://mcp.windsor.ai/")

class WindsorError(RuntimeError): pass

async def _call(tool, args):
    key = config.api_key()
    if not key: raise WindsorError("WINDSOR_API_KEY is not set")
    async with streamablehttp_client(URL, headers={"Authorization": f"Bearer {key}"}, timeout=120) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            res = await s.call_tool(tool, args)
            text = "".join(b.text for b in res.content if getattr(b, "type", "") == "text")
            if res.isError: raise WindsorError(text[:500].replace(key, "***"))
            if res.structuredContent is not None:
                d = res.structuredContent
                return d.get("result", d) if set(d) == {"result"} else d
            try: return json.loads(text)
            except ValueError: return text

def _leaves(e):
    if isinstance(e, BaseExceptionGroup):
        return [x for sub in e.exceptions for x in _leaves(sub)]
    return [e]

def call(tool, args):
    try: return asyncio.run(_call(tool, args))
    except BaseExceptionGroup as eg:
        msg = "; ".join(f"{type(x).__name__}: {x}" for x in _leaves(eg))
        key = config.api_key()
        if key: msg = msg.replace(key, "***")
        raise WindsorError(f"{tool}: {msg[:600]}") from None

def read(fields, preset="last_28d"):
    args = {"connector": "instagram", "accounts": [config.ACCOUNT_ID], "fields": fields}
    if preset: args["date_preset"] = preset
    for _ in range(10):
        out = call("get_data", args)
        if isinstance(out, str): out = json.loads(out)
        if out.get("status") != "pending": return out.get("data", [])
        time.sleep(5)
    raise WindsorError("get_data still pending after 10 polls")

def action(name, params):
    return call("execute_action", {"connector": "instagram", "action": name,
                                   "account": config.ACCOUNT_ID, "params": params})
