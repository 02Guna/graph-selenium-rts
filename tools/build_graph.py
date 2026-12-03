# Builds the UI state-transition graph G(V, E), test paths and artefact map A (step 4)
import os, sys, json, glob, hashlib
import networkx as nx
DATA = sys.argv[1]
an = json.load(open(os.path.join(DATA, "analysis.json")))
EP, ART = an["endpoints"], an["artefacts"]

def ep_of(url):
    return EP.get(url, "unknown")

def state_key(step):
    sig = hashlib.sha1(json.dumps([step["tags"], step["inputs"]]).encode()).hexdigest()[:6]
    return ep_of(step["url"]) + "#" + sig

traces = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(DATA, "traces", "*.json")))]

# ----- states (V) -----
states, names, first_seen = {}, {}, {}
traces.sort(key=lambda t: t["test"])
for t in traces:
    for s in t["steps"]:
        k = state_key(s)
        if k not in states:
            first_seen[k] = len(first_seen)
            states[k] = {"endpoint": ep_of(s["url"]), "example_title": s["title"], "example_url": s["url"], "nav": s["nav"]}
start = {}
for t in traces:                                   # the entry state (most common first page) becomes v0
    k0 = state_key(t["steps"][0]); start[k0] = start.get(k0, 0) + 1
entry = max(start, key=start.get)
order = sorted(states, key=lambda k: (k != entry, states[k]["endpoint"], first_seen[k]))
for i, k in enumerate(order):
    names[k] = "v%d" % i

G = nx.MultiDiGraph()
for k in order:
    st = states[k]
    G.add_node(names[k], key=k, endpoint=st["endpoint"], title=st["example_title"],
               files=ART.get(st["endpoint"], []))

# ----- transitions (E) and test paths -----
# each transition is linked to the files of the request it sends (link target or form action)
paths, edge_paths, types = {}, {}, {}
def add_transition(u, v, lab, target):
    ep = EP.get(target, "unknown") if target else "unknown"
    G.add_edge(u, v, key=lab, label=lab, kind="test", endpoint=ep, files=ART.get(ep, []))
    return "%s|%s|%s" % (u, v, lab)
for t in traces:
    seq, eseq, prev = [], [], None
    for s in t["steps"]:
        cur = names[state_key(s)]
        if prev is None or s["action"] == "open":
            if prev is not None:
                lab = "open " + s["label"].replace("http://127.0.0.1:5001", "")
                eseq.append(add_transition(prev, cur, lab, ""))
        else:
            eseq.append(add_transition(prev, cur, s["label"], s.get("target", "")))
        seq.append(cur)
        prev = cur
    paths[t["test"]] = seq; edge_paths[t["test"]] = eseq; types[t["test"]] = t["type"]

# ----- candidate transitions from the navigation menu (used only for planning) -----
first_state = {}
for k in order:
    first_state.setdefault(states[k]["endpoint"], names[k])
existing = {(u, v, k) for u, v, k in G.edges(keys=True)}
for k in order:
    for text, href in states[k]["nav"]:
        if not href: continue
        tgt_ep = EP.get("http://127.0.0.1" + href if href.startswith("/") else href)
        if tgt_ep in first_state and (names[k], first_state[tgt_ep], text) not in existing:
            G.add_edge(names[k], first_state[tgt_ep], key=text, label=text, kind="menu")

# ----- save -----
out = {"nodes": [dict(id=n, **G.nodes[n]) for n in G.nodes],
       "edges": [dict(source=u, target=v, **d) for u, v, d in G.edges(data=True)],
       "paths": paths, "edge_paths": edge_paths, "types": types, "startup_only": an["startup_only"]}
json.dump(out, open(os.path.join(DATA, "graph.json"), "w"), indent=1)

# ----- summary -----
test_edges = sum(1 for *_, d in G.edges(data=True) if d["kind"] == "test")
print("UI STATE-TRANSITION GRAPH")
print("  States |V|            :", G.number_of_nodes())
print("  Test transitions      :", test_edges)
print("  Menu transitions      :", G.number_of_edges() - test_edges)
print("  Tests recorded        :", len(paths))
print("  Start-up-only files   :", len(an["startup_only"]))
print()
for n in G.nodes:
    d = G.nodes[n]
    print("  %-4s %-26s %d files" % (n, d["endpoint"], len(d["files"])))

# ----- picture -----
try:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    S = nx.DiGraph()
    for u, v, d in G.edges(data=True):
        if d["kind"] == "test": S.add_edge(u, v)
    S.add_nodes_from(G.nodes)
    root = names[order[0]]
    dist = nx.single_source_shortest_path_length(S, root)
    for n in S.nodes:
        S.nodes[n]["layer"] = dist.get(n, max(dist.values()) + 1)
    pos = nx.multipartite_layout(S, subset_key="layer", align="vertical")
    pos = {n: (x, -y) for n, (x, y) in pos.items()}
    plt.figure(figsize=(12, 7))
    nx.draw_networkx_nodes(S, pos, node_color="#dbe8f5", edgecolors="#1f4e79", node_size=2300)
    nx.draw_networkx_labels(S, pos, {n: n + "\n" + (lambda e: e.replace("_", "\n") if len(e) > 12 else e)(G.nodes[n]["endpoint"].split(".")[-1]) for n in S}, font_size=8)
    nx.draw_networkx_edges(S, pos, arrows=True, arrowsize=14, node_size=2300, connectionstyle="arc3,rad=0.08")
    plt.axis("off"); plt.tight_layout()
    plt.savefig(os.path.join(DATA, "graph.png"), dpi=150)
    print("\n  Picture saved:", os.path.join(DATA, "graph.png"))
except Exception as e:
    print("  (picture not drawn:", e, ")")
