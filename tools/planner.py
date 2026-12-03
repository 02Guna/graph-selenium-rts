# Algorithm 2: navigation reuse planning (prefix tree + read-only first + session-ending last)
import os, json, glob

def session_user(trace):
    """Who the test logs in as ('anon' if it stays logged out), as recorded during the test."""
    for s in trace["steps"]:
        if s.get("user"):
            return s["user"]
    for s in trace["steps"]:                     # older recordings (Microblog): from the Home page title
        if s["title"].startswith("Hi, "):
            return s["title"][4:].rstrip("!")
    return "anon"

class Planner:
    def __init__(self, data_dir):
        g = json.load(open(os.path.join(data_dir, "graph.json")))
        self.paths, self.types = g["paths"], g["types"]
        self.user = {}
        for f in glob.glob(os.path.join(data_dir, "traces", "*.json")):
            tr = json.load(open(f, encoding="utf-8"))
            self.user[tr["test"]] = session_user(tr)

    def plan(self, selected, default_order):
        # 1. prefix tree: the key of each test is (session user, state path)
        trie = {}
        for t in selected:
            node = trie
            for k in [self.user.get(t, "anon")] + self.paths[t]:
                node = node.setdefault(k, {})
            node.setdefault("$tests", []).append(t)
        rank = {"readonly": 0, "statechanging": 1, "sessionending": 2}
        pos = {t: i for i, t in enumerate(default_order)}
        order, ending = [], []

        # 2. depth-first traversal: read-only tests at a node first, then deeper
        #    branches, then state-changing tests; session-ending tests at the very end
        def visit(node):
            here = sorted(node.get("$tests", []), key=lambda t: (rank[self.types[t]], pos[t]))
            order.extend(t for t in here if self.types[t] == "readonly")
            for k in sorted(k for k in node if k != "$tests"):
                visit(node[k])
            order.extend(t for t in here if self.types[t] == "statechanging")
            ending.extend(t for t in here if self.types[t] == "sessionending")

        # logged-out tests first (they need no login), then one group per user
        for u in sorted(trie, key=lambda u: (u != "anon", u)):
            visit(trie[u])
        return order + ending
