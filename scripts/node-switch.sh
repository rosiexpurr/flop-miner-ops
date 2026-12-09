#!/usr/bin/env bash
# Move the miner worker's chain RPC to another local node without touching the worker.
#
# The worker keeps FLOP_RPC=ws://172.17.0.1:19944. Nothing listens there directly: an iptables
# DNAT rule sends the worker's NEW connections to the node you choose. Connections that are
# already open stay on the old target (conntrack), so the worker only moves when its
# websocket reconnects, for example when you restart the old node.
#
# Usage:
#   node-switch.sh status
#   node-switch.sh to <port>        # e.g. 19945 (node A) or 19946 (node B)
#
# Environment (defaults match the layout in docs/two-nodes.md):
#   WORKER_NET=172.18.0.0/16   docker network of the worker
#   GW=172.17.0.1              docker0 address the nodes publish RPC on
#   FRONT=19944                port written in the worker's FLOP_RPC
set -euo pipefail
WORKER_NET=${WORKER_NET:-172.18.0.0/16}; GW=${GW:-172.17.0.1}; FRONT=${FRONT:-19944}

rule() { echo "-s $WORKER_NET -d $GW -p tcp --dport $FRONT -j DNAT --to-destination $GW:$1"; }
current() { iptables -t nat -S PREROUTING | grep -- "--dport $FRONT" | grep -oE "to-destination [0-9.]+:[0-9]+" | cut -d: -f2 || true; }
head_of() {  # best block of an RPC endpoint, or 0
  local n; n=$(curl -s -m 8 -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":1,"method":"chain_getHeader","params":[]}' "$1" | jq -r '.result.number // empty' 2>/dev/null)
  echo $(( ${n:-0} ))
}

case "${1:-status}" in
  status)
    c=$(current); echo "worker RPC $GW:$FRONT -> ${c:+$GW:$c}${c:-no DNAT rule (whatever listens on :$FRONT, e.g. rpc-proxy.py)}"
    echo "public head $(head_of https://testnet.flop.network)"
    for p in 19945 19946; do echo "node :$p head $(head_of http://$GW:$p)"; done ;;
  to)
    tgt=${2:?port}
    pub=$(head_of https://testnet.flop.network); loc=$(head_of "http://$GW:$tgt")
    if [ "$loc" -eq 0 ] || [ $(( pub - loc )) -gt 5 ]; then
      echo "refused: node :$tgt is at $loc, public head is $pub" >&2; exit 1
    fi
    for old in $(current); do iptables -t nat -D PREROUTING $(rule "$old"); done
    iptables -t nat -I PREROUTING 1 $(rule "$tgt")
    echo "new worker connections now go to :$tgt (node at $loc, public $pub)" ;;
  *) echo "usage: $0 status | to <port>" >&2; exit 2 ;;
esac
