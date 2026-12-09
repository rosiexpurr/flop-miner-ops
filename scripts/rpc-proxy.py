#!/usr/bin/env python3
# Plain ws/http on a local address -> the public Testnet RPC over TLS (wss/https testnet.flop.network).
# Use it as a stand-in while your own node is down, so the worker keeps its FLOP_RPC unchanged.
# Usage: rpc-proxy.py <listen-address> <port>   e.g. rpc-proxy.py 172.17.0.1 19944
import asyncio, ssl, sys
LISTEN = sys.argv[1] if len(sys.argv) > 1 else "172.17.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 19944
UP = "testnet.flop.network"
CTX = ssl.create_default_context()

async def pipe(r, w):
    try:
        while True:
            d = await r.read(65536)
            if not d:
                break
            w.write(d); await w.drain()
    except Exception:
        pass
    finally:
        try: w.close()
        except Exception: pass

async def handle(cr, cw):
    try:
        head = await asyncio.wait_for(cr.readuntil(b"\r\n\r\n"), 30)
    except Exception:
        cw.close(); return
    lines = head.decode("latin-1").split("\r\n")
    up = any(l.lower().startswith("upgrade:") for l in lines)
    out = [lines[0]]
    for l in lines[1:]:
        k = l.split(":", 1)[0].strip().lower()
        if k in ("host", "origin") or (k == "connection" and not up):
            continue
        out.append(l)
    out.insert(1, "Host: " + UP)
    if not up:
        out.insert(2, "Connection: close")
    try:
        ur, uw = await asyncio.wait_for(asyncio.open_connection(UP, 443, ssl=CTX, server_hostname=UP), 15)
    except Exception:
        cw.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"); await cw.drain(); cw.close(); return
    uw.write("\r\n".join(out).encode("latin-1")); await uw.drain()
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw))

async def main():
    srv = await asyncio.start_server(handle, LISTEN, PORT)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
