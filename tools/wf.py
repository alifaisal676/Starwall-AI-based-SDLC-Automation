"""Tiny helpers to build n8n workflow JSON from Python (bootstrap tool for the M1–M4 rebuild).

After a workflow is imported, n8n is where it lives; `scripts/backup.ps1` exports it to n8n/workflows/.
Regenerating from these scripts overwrites UI edits, so once a workflow is being edited in the n8n UI,
stop regenerating it (or port the change back here first).
"""
import json
import uuid

PG = {"postgres": {"id": "swPgSdlc0000001", "name": "Postgres sdlc (local)"}}
GW = {"httpHeaderAuth": {"id": "swGatewayKey001", "name": "Gateway API key"}}
JIRA = {"httpBasicAuth": {"id": "swJiraAli000001", "name": "Jira (Ali)"}}
LOCAL = "http://localhost:5678/webhook"   # n8n calling its own webhooks from inside the container


def _id(workflow_id, name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{workflow_id}/{name}"))


class Workflow:
    def __init__(self, wf_id, name, error_workflow="swErrors0000001"):
        self.id, self.name = wf_id, name
        self.nodes, self.connections = [], {}
        self.error_workflow = error_workflow
        self._x = {}

    def add(self, name, type_, version, params, pos, creds=None, **extra):
        node = {"parameters": params, "id": _id(self.id, name), "name": name, "type": type_,
                "typeVersion": version, "position": list(pos)}
        if creds:
            node["credentials"] = creds
        node.update(extra)
        self.nodes.append(node)
        return name

    def link(self, src, dst, out=0):
        outs = self.connections.setdefault(src, {"main": []})["main"]
        while len(outs) <= out:
            outs.append([])
        outs[out].append({"node": dst, "type": "main", "index": 0})

    def chain(self, *names):
        for a, b in zip(names, names[1:]):
            self.link(a, b)

    # ---- node shortcuts
    def webhook(self, name, path, pos, method="POST", respond="onReceived"):
        params = {"httpMethod": method, "path": path, "responseMode": respond, "options": {}}
        return self.add(name, "n8n-nodes-base.webhook", 2, params, pos, webhookId=_id(self.id, "hook/" + path))

    def code(self, name, js, pos, per_item=False):
        params = {"jsCode": js.strip()}
        if per_item:
            params["mode"] = "runOnceForEachItem"
        return self.add(name, "n8n-nodes-base.code", 2, params, pos)

    def sql(self, name, query, args_expr, pos, per_item=False):
        """args_expr: JS expression returning an array, e.g. "[JSON.stringify($json)]"."""
        options = {"queryReplacement": "={{ " + args_expr + " }}"}
        if per_item:
            options["queryBatching"] = "independently"
        params = {"operation": "executeQuery", "query": query, "options": options}
        return self.add(name, "n8n-nodes-base.postgres", 2.6, params, pos, creds=PG)

    def http(self, name, method, url, pos, body_expr=None, creds=None, timeout=120000, on_error=None, auth=None):
        params = {"method": method, "url": url, "options": {"timeout": timeout}}
        if auth:
            params["authentication"] = "genericCredentialType"
            params["genericAuthType"] = auth
        if body_expr is not None:
            params.update({"sendBody": True, "specifyBody": "json", "jsonBody": "={{ " + body_expr + " }}"})
        extra = {"onError": on_error} if on_error else {}
        return self.add(name, "n8n-nodes-base.httpRequest", 4.2, params, pos, creds=creds, **extra)

    def gateway(self, name, path, body_expr, pos, timeout=300000, retry=False):
        node = self.http(name, "POST", "={{ $env.GATEWAY_URL }}" + path, pos, body_expr, GW, timeout,
                         auth="httpHeaderAuth")
        if retry:  # DeepSeek now and then returns JSON the gateway can't parse (HTTP 502): one retry, never more
            next(n for n in self.nodes if n["name"] == name).update(
                {"retryOnFail": True, "maxTries": 2, "waitBetweenTries": 5000})
        return node

    def respond_html(self, name, pos):
        params = {"respondWith": "text", "responseBody": "={{ $json.html }}",
                  "options": {"responseHeaders": {"entries": [
                      {"name": "Content-Type", "value": "text/html; charset=utf-8"}]}}}
        return self.add(name, "n8n-nodes-base.respondToWebhook", 1.1, params, pos)

    def switch(self, name, expr, outputs, pos):
        params = {"mode": "expression", "numberOutputs": outputs, "output": "={{ " + expr + " }}"}
        return self.add(name, "n8n-nodes-base.switch", 3.2, params, pos)

    def to_json(self):
        settings = {"executionOrder": "v1", "saveManualExecutions": True}
        if self.error_workflow and self.error_workflow != self.id:
            settings["errorWorkflow"] = self.error_workflow
        return {"id": self.id, "name": self.name, "active": False, "nodes": self.nodes,
                "connections": self.connections, "settings": settings, "pinData": {}}

    def save(self, folder):
        path = f"{folder}/{self.id}.json"
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(self.to_json(), f, indent=2, ensure_ascii=False)
        return path
