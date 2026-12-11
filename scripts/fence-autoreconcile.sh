#!/bin/bash
# Release the miner-worker signer fence automatically, but only when the worker
# has already proven on chain that the fenced transaction finalized successfully.
#
# It POSTs mode=reconcile only if all of these hold:
#   - fenced == true
#   - lastAutoReconcile.outcome == finalized_success
#   - lastAutoReconcile.fenceSha256 equals the current fenceSha256 (64 hex chars)
# Any other outcome (unresolved, never_included, ...) is left alone.
# The worker re-checks the chain itself before it releases the fence.
#
# The session auth token is read inside the container from its own environment
# and is never printed. Run from the systemd timer in ../systemd/.
set -u
WORKER=${WORKER:-flop-miner-01-worker-1}
PORT=${PORT:-8645}
LOG=${LOG:-/var/log/fence-autoreconcile.log}

J=$(docker exec "$WORKER" node -e "fetch('http://127.0.0.1:$PORT/internal/signer-fence',{headers:{authorization:'Bearer '+process.env.SESSION_AUTH_TOKEN},signal:AbortSignal.timeout(20000)}).then(r=>r.json()).then(j=>console.log(JSON.stringify(j))).catch(e=>console.log(JSON.stringify({err:String(e)})))" 2>/dev/null)
F=$(echo "$J" | jq -r '.fenced // empty'); [ "$F" = "true" ] || exit 0
S=$(echo "$J" | jq -r '.fenceSha256 // empty')
O=$(echo "$J" | jq -r '.lastAutoReconcile.outcome // empty')
LS=$(echo "$J" | jq -r '.lastAutoReconcile.fenceSha256 // empty')
echo "$(date -u +%FT%TZ) fenced sha=${S:0:12} outcome=$O" >> "$LOG"
[ "$O" = "finalized_success" ] && [ -n "$S" ] && [ "$S" = "$LS" ] || exit 0
echo "$S" | grep -qE '^[0-9a-f]{64}$' || exit 0
R=$(docker exec "$WORKER" node -e "fetch('http://127.0.0.1:$PORT/internal/signer-fence',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+process.env.SESSION_AUTH_TOKEN},body:JSON.stringify({expectedFenceSha256:'$S',mode:'reconcile'}),signal:AbortSignal.timeout(120000)}).then(async r=>console.log(r.status+' '+(await r.text()).slice(0,120))).catch(e=>console.log('ERR '+e))" 2>&1)
echo "$(date -u +%FT%TZ) reconcile sha=${S:0:12} -> $R" >> "$LOG"
