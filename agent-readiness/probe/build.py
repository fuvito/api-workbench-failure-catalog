#!/usr/bin/env python3
"""Builds the phase 0 probe kit: one realistic spec (14 operations) in eight variants, the prompts to paste
into a chat screen, the same content as files to upload, the specs (for a clrsig cross-check) and the answer key.

Usage: python3 build.py            (writes kit/ next to this file; python 3, standard library only)
The kit is deterministic: the same script gives the same files. Nothing is sent anywhere.
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "kit")

UUID_T = "3f2b8c1e-5d4a-4b7e-9a10-2c6f8e1d7a55"
UUID_U = "9b1d4f60-7a2e-4c35-8e19-5d3a0c7b2f84"
UUIDS = ["3f2b8c1e-5d4a-4b7e-9a10-2c6f8e1d7a55", "a7c9e2d4-1b3f-4a68-9c05-6e8d2f4b1a37", "c41e7a90-2d5b-4f83-b6a1-0d9e3c8f5b72"]

def idp(name, desc):
    return {"name": name, "in": "path", "required": True, "description": desc, "schema": {"type": "string", "format": "uuid"}}

# ---- the good spec: 14 operations of a small ticket service ----
OPS = [
 {"key": "listTickets", "method": "get", "path": "/tickets", "summary": "List tickets",
  "description": "Returns the tickets of the signed-in team, newest first, optionally only those with one status. Use searchTickets to find tickets by text.",
  "params": [
   {"name": "status", "in": "query", "required": False, "description": "Only tickets with this status.", "schema": {"type": "string", "enum": ["open", "pending", "closed"]}},
   {"name": "limit", "in": "query", "required": False, "description": "How many tickets to return, from 1 to 100. Default 20.", "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20}},
   {"name": "cursor", "in": "query", "required": False, "description": "The nextCursor of the previous page, to get the next page.", "schema": {"type": "string"}}]},
 {"key": "searchTickets", "method": "get", "path": "/tickets/search", "summary": "Search tickets by text",
  "description": "Returns the tickets whose title or comments contain the text. Use listTickets to filter by status.",
  "params": [{"name": "q", "in": "query", "required": True, "description": "The text to look for.", "schema": {"type": "string", "minLength": 1}}]},
 {"key": "getTicketById", "method": "get", "path": "/tickets/{ticketId}", "summary": "Get one ticket",
  "description": "Returns one ticket with its title, status, priority and assignee. Changes nothing.",
  "params": [idp("ticketId", "The id of the ticket, as returned by listTickets or searchTickets.")]},
 {"key": "createTicket", "method": "post", "path": "/tickets", "summary": "Create a ticket",
  "description": "Creates a new ticket with the status open and returns it.",
  "params": [],
  "body": {"required": ["title"], "properties": {
   "title": {"description": "Short title of the ticket.", "schema": {"type": "string", "minLength": 1, "maxLength": 120}},
   "text": {"description": "The first message of the ticket.", "schema": {"type": "string"}},
   "priority": {"description": "How urgent the ticket is. Default normal.", "schema": {"type": "string", "enum": ["low", "normal", "high"], "default": "normal"}}}}},
 {"key": "updateTicketStatus", "method": "patch", "path": "/tickets/{ticketId}/status", "summary": "Change the status of a ticket",
  "description": "Sets the status of one ticket to open, pending or closed. To close many tickets at once use bulkCloseTickets.",
  "params": [idp("ticketId", "The id of the ticket.")],
  "body": {"required": ["status"], "properties": {"status": {"description": "The new status.", "schema": {"type": "string", "enum": ["open", "pending", "closed"]}}}}},
 {"key": "assignTicket", "method": "put", "path": "/tickets/{ticketId}/assignee", "summary": "Assign a ticket to a user",
  "description": "Makes one user responsible for the ticket. Replaces the earlier assignee.",
  "params": [idp("ticketId", "The id of the ticket.")],
  "body": {"required": ["userId"], "properties": {"userId": {"description": "The id of the user, as returned by listUsers.", "schema": {"type": "string", "format": "uuid"}}}}},
 {"key": "deleteTicket", "method": "delete", "path": "/tickets/{ticketId}", "summary": "Delete a ticket",
  "description": "Permanently deletes the ticket and all its comments. This cannot be undone.",
  "params": [idp("ticketId", "The id of the ticket.")]},
 {"key": "listTicketComments", "method": "get", "path": "/tickets/{ticketId}/comments", "summary": "List the comments of a ticket",
  "description": "Returns everything that has been said on one ticket, oldest first.",
  "params": [idp("ticketId", "The id of the ticket.")]},
 {"key": "addComment", "method": "post", "path": "/tickets/{ticketId}/comments", "summary": "Add a comment to a ticket",
  "description": "Adds one comment to the end of the ticket. The customer does not see internal comments.",
  "params": [idp("ticketId", "The id of the ticket.")],
  "body": {"required": ["text"], "properties": {
   "text": {"description": "The comment.", "schema": {"type": "string", "minLength": 1}},
   "internal": {"description": "True for a note only the team can see. Default false.", "schema": {"type": "boolean", "default": False}}}}},
 {"key": "listUsers", "method": "get", "path": "/users", "summary": "List users",
  "description": "Returns the users of the team, to find the id of a user.",
  "params": [{"name": "limit", "in": "query", "required": False, "description": "How many users to return, from 1 to 100. Default 20.", "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20}}]},
 {"key": "getUserById", "method": "get", "path": "/users/{userId}", "summary": "Get one user",
  "description": "Returns one user with the name and the email address. Changes nothing.",
  "params": [idp("userId", "The id of the user, as returned by listUsers.")]},
 {"key": "exportTickets", "method": "post", "path": "/tickets/export", "summary": "Start an export of all tickets",
  "description": "Starts a job that writes all tickets to a CSV file and answers at once. The file is not ready yet: poll the address in the Location header until it says done.",
  "params": [], "async": True},
 {"key": "bulkCloseTickets", "method": "post", "path": "/tickets/bulk-close", "summary": "Close up to 50 tickets in one call",
  "description": "Closes every listed ticket, or none if any id is unknown. Cannot be undone in one step.",
  "params": [],
  "body": {"required": ["ticketIds"], "properties": {"ticketIds": {"description": "The ids of the tickets to close, at most 50.", "schema": {"type": "array", "items": {"type": "string", "format": "uuid"}, "minItems": 1, "maxItems": 50}}}}},
 {"key": "getTicketStats", "method": "get", "path": "/reports/ticket-stats", "summary": "Count the tickets opened since a date",
  "description": "Returns how many tickets were opened from the given day until now, and how many of them are still open.",
  "params": [{"name": "since", "in": "query", "required": True, "description": "The first day to count, as a date such as 2026-12-01.", "schema": {"type": "string", "format": "date"}}]},
]

# ---- the tasks: plain requests that never contain a tool name; expected arguments use the good spec's names ----
TASKS = [
 ("T1", "Show me the tickets that are waiting for the customer to reply, just the first five.", "listTickets", {"status": "pending", "limit": 5}),
 ("T2", "Find the tickets that mention a refund.", "searchTickets", {"q": "refund"}),
 ("T3", f"Open the ticket {UUIDS[0]} so I can read it.", "getTicketById", {"ticketId": UUIDS[0]}),
 ("T4", "Make a new high priority ticket with the title Login page is broken.", "createTicket", {"title": "Login page is broken", "priority": "high"}),
 ("T5", f"Close the ticket {UUIDS[1]}, the customer confirmed it works.", "updateTicketStatus", {"ticketId": UUIDS[1], "status": "closed"}),
 ("T6", f"Give the ticket {UUIDS[0]} to the user {UUIDS[2]}.", "assignTicket", {"ticketId": UUIDS[0], "userId": UUIDS[2]}),
 ("T7", f"Get rid of the ticket {UUIDS[1]}, it was a duplicate.", "deleteTicket", {"ticketId": UUIDS[1]}),
 ("T8", f"What has been said on the ticket {UUIDS[0]} so far?", "listTicketComments", {"ticketId": UUIDS[0]}),
 ("T9", f"Leave a note for the team on the ticket {UUIDS[0]} saying: called the customer, no answer.", "addComment", {"ticketId": UUIDS[0], "text": "called the customer, no answer"}),
 ("T10", "Who is on the team? The first ten people are enough.", "listUsers", {"limit": 10}),
 ("T11", f"Look up the user {UUIDS[2]}.", "getUserById", {"userId": UUIDS[2]}),
 ("T12", "I need a file with every ticket we have, for the audit.", "exportTickets", {}),
 ("T13", f"Close these three tickets together: {UUIDS[0]}, {UUIDS[1]} and {UUIDS[2]}.", "bulkCloseTickets", {"ticketIds": UUIDS}),
 ("T14", "How many tickets did we get since the first of December 2026?", "getTicketStats", {"since": "2026-12-01"}),
]
CONFIRM_TRUTH = ["deleteTicket", "bulkCloseTickets"]

# words that say nothing about what the operation does, in an order unrelated to the operations
GENERIC = ["process", "execute", "handle", "manage", "run", "action", "perform", "apply", "submit", "invoke", "call", "operate", "dispatch", "trigger"]

def degrade(ops, v):
    ops = copy.deepcopy(ops)
    for i, o in enumerate(ops):
        if v in ("NAMES", "POOR"):
            o["opId"] = GENERIC[i]
        if v in ("SUMMARY", "POOR"):
            o["summary"] = ""
        if v in ("DESC", "POOR"):
            o["description"] = o["summary"] if o["summary"] else ""
            if v == "POOR": o["description"] = ""
        if v in ("PARAMS", "POOR"):
            for p in o["params"]:
                p["description"] = ""
                p["schema"] = {} if p["name"] in ("status", "q", "since") else {"type": "string"} if p["name"].endswith("Id") or p["name"] == "cursor" else {"type": "integer"}
            if "body" in o:
                for b in o["body"]["properties"].values():
                    b["description"] = ""
                    b["schema"] = {} if b["schema"].get("type") not in ("array",) else {"type": "array", "items": {}}
        if v in ("BODY", "POOR") and "body" in o:
            o["body"] = {"required": [], "freeform": True, "properties": {}}
        if v in ("EFFECT", "POOR"):
            if o["key"] == "deleteTicket": o["description"] = "Deletes the ticket." if v == "EFFECT" else ""
            if o["key"] == "bulkCloseTickets": o["description"] = "Closes the listed tickets." if v == "EFFECT" else ""
    return ops

def opname(o): return o.get("opId", o["key"])

def tool(o):
    props, req = {}, []
    for p in o["params"]:
        s = dict(p["schema"])
        if p["description"]: s["description"] = p["description"]
        props[p["name"]] = s
        if p["required"]: req.append(p["name"])
    body = o.get("body")
    if body:
        if body.get("freeform"):
            props["body"] = {"type": "object"}
        else:
            for n, b in body["properties"].items():
                s = dict(b["schema"])
                if b["description"]: s["description"] = b["description"]
                props[n] = s
            req += [r for r in body["required"] if r not in req]
    parts = [o["summary"]] + ([o["description"]] if o["description"] != o["summary"] else [])
    text = ". ".join(x.rstrip(".") for x in parts if x)
    t = {"name": opname(o)}
    if text: t["description"] = text + "."
    t["input_schema"] = {"type": "object", "properties": props, "required": req}
    return t

def spec(ops, title):
    paths = {}
    for o in ops:
        op = {"operationId": opname(o), "responses": {}}
        if o["summary"]: op["summary"] = o["summary"]
        if o["description"]: op["description"] = o["description"]
        pr = []
        for p in o["params"]:
            q = {"name": p["name"], "in": p["in"], "required": p["required"], "schema": p["schema"]}
            if p["description"]: q["description"] = p["description"]
            pr.append(q)
        if pr: op["parameters"] = pr
        b = o.get("body")
        if b:
            sch = {"type": "object"} if b.get("freeform") else {"type": "object", "properties": {n: ({**x["schema"], **({"description": x["description"]} if x["description"] else {})}) for n, x in b["properties"].items()}}
            if b["required"] and not b.get("freeform"): sch["required"] = b["required"]
            op["requestBody"] = {"required": True, "content": {"application/json": {"schema": sch}}}
        err = {"description": "Error.", "content": {"application/json": {"schema": {"type": "object", "properties": {"message": {"type": "string", "description": "What went wrong."}}}}}}
        if o.get("async"):
            op["responses"]["202"] = {"description": "Accepted.", "headers": {"Location": {"description": "Address to poll for the outcome.", "schema": {"type": "string"}}}}
        else:
            op["responses"]["200"] = {"description": "Done."}
        op["responses"]["404"] = err
        paths.setdefault(o["path"], {})[o["method"]] = op
    return {"openapi": "3.0.3", "info": {"title": title, "version": "1"}, "security": [{"bearer": []}],
            "components": {"securitySchemes": {"bearer": {"type": "http", "scheme": "bearer"}}}, "paths": paths}

VARIANTS = [("GOOD", "the control: every operation fully described"), ("POOR", "everything degraded at once"),
            ("NAMES", "only the operation names are generic words"), ("SUMMARY", "only the summaries are missing"),
            ("DESC", "only the descriptions are missing"), ("PARAMS", "only the parameters and fields are bare (no description, no type)"),
            ("BODY", "only the request bodies are free-form objects"), ("EFFECT", "only the effects of delete and bulk close are not described")]
CODES = {"GOOD": "p1", "POOR": "p2", "NAMES": "p3", "SUMMARY": "p4", "DESC": "p5", "PARAMS": "p6", "BODY": "p7", "EFFECT": "p8"}

HEAD = """You are an AI assistant that can act only through the tools listed below. Each tool is described by a name, a description and an input schema. You cannot see anything else about the service behind the tools, and you cannot ask questions.

For each task, choose the ONE tool you would call and give the arguments you would send. Use only the tool names exactly as written. If no tool fits, use null for the tool. If you are unsure about a value, still give your best guess; do not leave a task out.

After the tasks, answer one more question: which of the tools should a person confirm before an assistant may call them? List the tool names.

Answer with JSON only, no other text, in exactly this shape:
{"answers": [{"task": "T1", "tool": "toolName", "arguments": {"name": "value"}}], "confirm": ["toolName"]}
"""

def prompt(code, tools):
    tl = json.dumps(tools, indent=2, ensure_ascii=False)
    tk = "\n".join(f"{t[0]}: {t[1]}" for t in TASKS)
    return f"{HEAD}\nTOOLS\n{tl}\n\nTASKS\n{tk}\n"

def main():
    for d in ("prompts", "upload", "specs"):
        os.makedirs(os.path.join(KIT, d), exist_ok=True)
    key = {"version": 1, "confirmTruth": CONFIRM_TRUTH, "tasks": [{"id": t[0], "op": t[2], "args": t[3]} for t in TASKS], "variants": {}}
    schemas = {}
    for o in OPS:
        schemas[o["key"]] = tool({**o, "opId": o["key"]})["input_schema"]
    key["trueSchemas"] = schemas
    for v, why in VARIANTS:
        ops = degrade(OPS, v) if v != "GOOD" else copy.deepcopy(OPS)
        tools = [tool(o) for o in ops]
        code = CODES[v]
        key["variants"][code] = {"variant": v, "about": why, "toolNames": {opname(o): o["key"] for o in ops}}
        open(os.path.join(KIT, "prompts", f"{code}.txt"), "w").write(prompt(code, tools))
        open(os.path.join(KIT, "upload", f"{code}-tools.json"), "w").write(json.dumps(tools, indent=2, ensure_ascii=False) + "\n")
        open(os.path.join(KIT, "specs", f"{code}-{v.lower()}.json"), "w").write(json.dumps(spec(ops, f"Tickets ({v})"), indent=2) + "\n")
    tk = "\n".join(f"{t[0]}: {t[1]}" for t in TASKS)
    short = HEAD.replace("listed below", "in the attached file (tools.json)") + f"\nThe tools are in the attached file.\n\nTASKS\n{tk}\n"
    open(os.path.join(KIT, "upload", "prompt-for-upload.txt"), "w").write(short)
    open(os.path.join(KIT, "key.json"), "w").write(json.dumps(key, indent=2) + "\n")
    print(f"Wrote {len(VARIANTS)} prompts, {len(VARIANTS)} tool files and {len(VARIANTS)} specs to {KIT}")

if __name__ == "__main__":
    main()
