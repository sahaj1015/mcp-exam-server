import hashlib
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

app = FastAPI()

# Your registered exam email, trimmed and lowercased.
REGISTERED_EMAIL = "24f3005134@ds.study.iitm.ac.in"

TOOL_DEF = {
    "name": "solve_challenge",
    "description": "Solves the exam challenge using the X-Exam-Challenge HTTP header.",
    "inputSchema": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}


@app.get("/")
def root():
    return {"status": "ok", "message": "MCP server is running. POST to /mcp"}


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
            status_code=400,
        )

    method = body.get("method")
    msg_id = body.get("id")
    params = body.get("params") or {}

    # JSON-RPC notifications carry no "id" and expect no JSON-RPC response body.
    if msg_id is None:
        return Response(status_code=202)

    if method == "initialize":
        session_id = str(uuid.uuid4())
        result = {
            "protocolVersion": "2025-03-26",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "exam-mcp-server", "version": "1.0.0"},
        }
        resp = JSONResponse({"jsonrpc": "2.0", "id": msg_id, "result": result})
        resp.headers["Mcp-Session-Id"] = session_id
        return resp

    elif method == "tools/list":
        result = {"tools": [TOOL_DEF]}
        return JSONResponse({"jsonrpc": "2.0", "id": msg_id, "result": result})

    elif method == "tools/call":
        tool_name = params.get("name")
        if tool_name != "solve_challenge":
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32602, "message": f"Unknown tool: {tool_name}"},
                }
            )

        # Headers are case-insensitive in Starlette, so this matches
        # X-Exam-Challenge, x-exam-challenge, etc.
        challenge = request.headers.get("x-exam-challenge")

        if not challenge:
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32000, "message": "Missing X-Exam-Challenge header"},
                }
            )

        raw = f"{challenge}:{REGISTERED_EMAIL}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        answer = digest[:16]

        result = {"content": [{"type": "text", "text": answer}]}
        return JSONResponse({"jsonrpc": "2.0", "id": msg_id, "result": result})

    else:
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        )
