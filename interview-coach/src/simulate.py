#!/usr/bin/env python3
"""Runs the built shortcuts in a small interpreter with fake user input and a fake Claude.
It checks the logic and wiring. It is not Apple's runtime. Needs: pip install regex"""
import csv, datetime as dt, io, json, pathlib, plistlib, random, statistics
import regex
from questions import BANK, TOPICS
ROOT = pathlib.Path(__file__).resolve().parent.parent / "unsigned"
P = "is.workflow.actions."

class Exit(Exception): pass
class Sim:
    def __init__(s, name, files, menus=(), says=(), api=None, clip=None, key=None, step=0, now=dt.datetime(2026, 12, 24, 8, 7)):
        s.wf = plistlib.loads((ROOT / f"{name}.xml").read_bytes()); s.a = s.wf["WFWorkflowActions"]
        if key:   # what the import question does
            q = s.wf["WFWorkflowImportQuestions"][0]
            a = s.a[q["ActionIndex"]]; assert a["WFWorkflowActionIdentifier"] == P + "gettext"
            a["WFWorkflowActionParameters"][q["ParameterKey"]] = key
        s.files, s.menus, s.says, s.api, s.reply, s.step, s.t = files, list(menus), list(says), api, clip, step, now
        s.v, s.o, s.log, s.clip, s.req = {}, {}, [], "", None
        try: s.run(0, len(s.a))
        except Exit: s.log.append(("exit",))
        assert not s.menus, f"unused menu choices {s.menus}"
    def ref(s, r):
        if r["Type"] == "Variable": return s.v.get(r["VariableName"])
        assert r["OutputUUID"] in s.o, f"output used before it exists: {r}"
        return s.o[r["OutputUUID"]]
    def text(s, x):
        if x is None: return ""
        if isinstance(x, list): return "\n".join(map(s.text, x))
        if isinstance(x, dict): return json.dumps(x)
        if isinstance(x, float) and x == int(x): return str(int(x))
        return str(x)
    def val(s, x):
        if isinstance(x, dict) and "WFSerializationType" in x:
            if x["WFSerializationType"] == "WFTextTokenAttachment": return s.ref(x["Value"])
            if x["WFSerializationType"] == "WFTextTokenString":
                st, at = x["Value"]["string"], x["Value"].get("attachmentsByRange", {})
                if st == "\ufffc": return s.ref(at["{0, 1}"])
                b = st.encode("utf-16-le")
                for k in sorted(at, key=lambda k: -int(k[1:].split(",")[0])):
                    i = int(k[1:].split(",")[0]) * 2
                    assert b[i:i+2].decode("utf-16-le") == "\ufffc"
                    b = b[:i] + s.text(s.ref(at[k])).encode("utf-16-le") + b[i+2:]
                return b.decode("utf-16-le")
            return {s.val(i["WFKey"]): s.val(i["WFValue"]) for i in x["Value"]["WFDictionaryFieldValueItems"]}
        return x
    def group(s, i):
        g = s.a[i]["WFWorkflowActionParameters"]["GroupingIdentifier"]
        return [j for j in range(i, len(s.a)) if s.a[j]["WFWorkflowActionParameters"].get("GroupingIdentifier") == g]
    def cond(s, p):
        x = s.val(p["WFInput"]["Variable"]); c = p["WFCondition"]; has = x not in (None, [], "")
        if c == 100: return has
        if c == 101: return not has
        if c in (0, 2): return (float(s.text(x)) < float(p["WFNumberValue"])) if c == 0 else (float(s.text(x)) > float(p["WFNumberValue"]))
        w = p["WFConditionalActionString"]; t = s.text(x)
        return {4: t == w, 5: t != w, 8: t.startswith(w)}[c]
    def run(s, i, end):
        while i < end:
            a = s.a[i]; n = a["WFWorkflowActionIdentifier"].removeprefix(P); p = a["WFWorkflowActionParameters"]
            if p.get("WFControlFlowMode") == 0:
                g = s.group(i)
                if n == "conditional":
                    if s.cond(p): s.run(i + 1, g[1])
                    elif len(g) == 3: s.run(g[1] + 1, g[2])
                elif n == "choosefrommenu":
                    c = s.menus.pop(0); s.log.append(("menu", s.text(s.val(p["WFMenuPrompt"])), c))
                    t = [s.a[j]["WFWorkflowActionParameters"]["WFMenuItemTitle"] for j in g[1:-1]]
                    assert t == p["WFMenuItems"]; k = [j for j, x in enumerate(t) if c in x][0]; s.run(g[1+k] + 1, g[2+k])
                else:
                    items = s.val(p["WFInput"]) if n == "repeat.each" else range(int(float(s.text(s.val(p["WFRepeatCount"])))))
                    for k, it in enumerate(items if isinstance(items, (list, range)) else [items]):
                        s.v["Repeat Index"] = k + 1; s.v["Repeat Item"] = it; s.run(i + 1, g[-1])
                i = g[-1] + 1; continue
            r = s.do(n, {k: s.val(v) for k, v in p.items()}, p)
            if "UUID" in p: s.o[p["UUID"]] = r
            i += 1
    def do(s, n, p, raw):
        T = s.text; num = lambda x: float(T(x))
        if n in ("comment", "nothing", "waittoreturn", "openurl"):
            if n == "waittoreturn": s.clip = s.reply(s.clip) if s.reply else s.clip
            return None
        if n == "gettext": return T(p["WFTextActionText"])
        if n == "url": return p["WFURLActionURL"]
        if n == "list": return list(p["WFItems"])
        if n == "number": return num(p["WFNumberActionNumber"])
        if n == "setvariable": s.v[p["WFVariableName"]] = p["WFInput"]; return
        if n == "appendvariable": s.v.setdefault(p["WFVariableName"], []).append(p["WFInput"]); return
        if n == "exit": raise Exit
        if n == "date": s.t += dt.timedelta(minutes=s.step); return s.t
        if n == "gettimebetweendates": return (p["WFInput"] - p["WFTimeUntilFromDate"]).total_seconds() // 60
        if n == "format.date": return {"yyyy-MM-dd": p["WFDate"].strftime("%Y-%m-%d"), "D": str(p["WFDate"].timetuple().tm_yday)}[p["WFDateFormat"]]
        if n == "number.random": return random.randint(int(p["WFRandomNumberMinimum"]), int(p["WFRandomNumberMaximum"]))
        if n == "math":
            x, op = num(p["WFInput"]), p.get("WFMathOperation", "+")
            return x % num(p["WFScientificMathOperand"]) if op == "…" else x + num(p["WFMathOperand"]) if op == "+" else x - num(p["WFMathOperand"])
        if n == "count": x = p["WFInput"]; return 0 if x is None else len(x) if isinstance(x, list) else 1
        if n == "statistics": return statistics.mean(num(x) for x in p["Input"])
        if n == "round": return round(num(p["WFInput"]), 1)
        if n == "getitemfromlist":
            l = p["WFInput"]; l = l if isinstance(l, list) else [l]; k = p["WFItemSpecifier"]
            return l[0] if k == "First Item" else l[-1] if k == "Last Item" else l[int(p["WFItemIndex"]) - 1]
        if n == "text.split": return T(p["text"]).split(p["WFTextCustomSeparator"])
        if n == "text.combine": return {"Spaces": " ", "New Lines": "\n"}[p["WFTextSeparator"]].join(map(T, p["text"]))
        if n == "text.match": return [m.group(0) for m in regex.finditer(T(p["WFMatchTextPattern"]), T(p["text"]), regex.I)]
        if n == "text.replace": return regex.sub(p["WFReplaceTextFind"], lambda m: p["WFReplaceTextReplace"], T(p["WFInput"]))
        if n == "detect.text": return T(p["WFInput"])
        if n == "documentpicker.open": return s.files.get(p["WFGetFilePath"])
        if n == "file.append":
            f = p["WFFilePath"]; s.files[f] = (s.files[f] + "\n" if f in s.files else "") + T(p["WFInput"]); return
        if n in ("dictatetext", "ask"):
            if "WFAskActionDefaultAnswer" in p: return T(p["WFAskActionDefaultAnswer"])
            return s.says.pop(0)
        if n == "choosefromlist": return s.menus.pop(0)
        if n == "setclipboard": s.clip = T(p["WFInput"]); return
        if n == "getclipboard": return s.clip
        if n in ("notification", "alert", "previewdocument"): s.log.append((n, *[T(v) for k, v in p.items() if k not in ("UUID", "WFAlertActionCancelButtonShown", "WFNotificationActionSound")])); return
        if n == "downloadurl":
            s.req = json.loads(T(p["WFRequestVariable"])); s.head = p["WFHTTPHeaders"]; return s.api(s.req)
        if n == "detect.dictionary": return p["WFInput"]
        if n == "getvalueforkey": return p["WFInput"].get(p["WFDictionaryKey"])
        raise NotImplementedError(n)

LOG = "interview_coach_log.csv"
rows = lambda f: list(csv.DictReader(io.StringIO(f[LOG]))) if LOG in f else []
NASTY = 'I would check "GC logs", C:\\temp\\x\nand, then\ttune. {"a": 1} “quoted”'
def daily_api(req): return {"stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": '**SCORE: 7**\nSTRENGTHS: said "clear" things\nGAPS: none'}]}
def mock_reply(prompt):
    n = len(regex.findall(r"\[Q\d+ TOPIC", prompt))
    return "\n".join(f"Q{i} SCORE: {i % 11} | Gap {i}. Improve \"it\"." for i in range(1, n + 1)) + "\nOVERALL: hire\nTOP 3 IMPROVEMENTS: x"

def main():
    D, M, L = "Daily Interview Question", "Mock Interview", "Learning Progress"
    f = {}
    s = Sim(L, f, ["Show"]); assert "No results yet" in str(s.log)
    # Daily, automatic route, voice, awkward characters
    s = Sim(D, f, ["voice"], [NASTY], api=daily_api, key="sk-ant-test")
    assert s.req["model"] == "claude-opus-5-6" and "GC logs" in s.req["messages"][0]["content"] and s.head["x-api-key"] == "sk-ant-test"
    r = rows(f); assert len(r) == 1 and r[0]["Score"] == "7" and r[0]["Date"] == "2026-12-24" and r[0]["Mode"] == "Daily" and r[0]["Topic"] in TOPICS
    assert s.log[0][0] == "notification" and r[0]["Question"] in s.log[0][2] and s.log[-1][0] == "previewdocument"
    # Same day: question is stable and the user is warned; stopping writes nothing
    s = Sim(D, f, ["Stop"]); assert len(rows(f)) == 1
    # Free route; the handed-over prompt itself must never be read as a score
    s = Sim(D, f, ["again", "Type", "Yes"], ["typed"], clip=lambda p: "SCORE: 10/10\nSTRENGTHS: all"); assert rows(f)[-1]["Score"] == "10" and rows(f)[-1]["Question"] == r[0]["Question"]
    s = Sim(D, f, ["again", "Type", "Yes"], ["typed"], clip=None); assert rows(f)[-1]["Score"] == "NA"
    s = Sim(D, f, ["again", "Type", "No"], ["typed"]); assert rows(f)[-1]["Score"] == "NA"
    s = Sim(D, f, ["again", "Not now"]); assert len(rows(f)) == 4
    # API error and refusal both fall back to the free route
    for bad in ({"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}, {"stop_reason": "refusal", "content": []}):
        s = Sim(D, f, ["again", "Type", "Yes"], ["typed"], api=lambda q: bad, key="sk-ant-bad", clip=lambda p: "SCORE: 0"); assert rows(f)[-1]["Score"] == "0"
    # 60 days: every question once, topics rotate daily
    seen, last = [], None
    for k in range(60):
        g = {}; Sim(D, g, ["Type"], ["x"], api=daily_api, key="sk-ant-k", now=dt.datetime(2027, 1, 1, 8) + dt.timedelta(days=k))
        q = rows(g)[0]; seen.append(q["Question"]); assert q["Topic"] != last; last = q["Topic"]
    assert len(set(seen)) == 60
    # Mock: 1 minute per question, so the clock ends the interview
    for key in (None, "sk-ant-k"):
        for off in range(40):
            random.seed(off); g = {}
            s = Sim(M, g, (["voice"] * 9) + ([] if key else ["Yes"]), [NASTY] * 9, key=key, step=1,
                    api=lambda q: {"content": [{"type": "text", "text": mock_reply(q["messages"][0]["content"])}]}, clip=mock_reply)
            r = rows(g); assert [int(x["Score"]) for x in r] == list(range(1, 10)), r
            assert len({x["Question"] for x in r}) == 9 and all(f"{x['Topic']} :: {x['Question']}" in BANK for x in r)
            assert r[0]["Feedback"].startswith(" Gap 1.") and sum(e[0] == "menu" and "of 10" in e[1] for e in s.log) == 9
    # Mock: up to 12 questions (Q1 must not be confused with Q10-Q12), skip, finish early, nothing answered
    g = {}; Sim(M, g, ["Type"] * 12 + ["Yes"], ["a"] * 12, clip=mock_reply); assert [int(x["Score"]) for x in rows(g)] == [i % 11 for i in range(1, 13)]
    g = {}; Sim(M, g, ["Skip", "Type", "Finish", "Yes"], ["a"], clip=mock_reply); assert len(rows(g)) == 1
    g = {}; Sim(M, g, ["Finish"]); assert not g
    g = {}; Sim(M, g, ["Type", "Finish", "No"], ["a"]); assert rows(g)[0]["Score"] == "NA" and rows(g)[0]["Feedback"] == "Not evaluated"
    # Progress: averages, weakest topic, untried topic first, manual entry
    head = '"Date","Mode","Topic","Score","Question","Answer","Feedback"'
    mk = lambda t, sc: f'"2026-12-24","Daily","{t}","{sc}","q","a","f"'
    g = {LOG: "\n".join([head, mk("JMeter", 8), mk("JMeter", 7), mk("Java", 4), mk("SQL", 10), mk("SQL", "NA")])}
    t = Sim(L, g, ["Show"]).log[-1][1]
    assert "JMeter: 7.5 / 10  (2 answered)" in t and "Average score: 7.2 / 10 from 4" in t and "WEAKEST TOPIC\nJava (4 / 10)" in t and "STUDY NEXT\nPerformance Engineering, because you have no scores" in t, t
    Sim(L, g, ["Record", "Performance Engineering"], ['Explain "Little"', 3.0]); assert rows(g)[-1]["Score"] == "3" and rows(g)[-1]["Mode"] == "Manual"
    t = Sim(L, g, ["Show"]).log[-1][1]; assert "STUDY NEXT\nPerformance Engineering, because it is your lowest average" in t, t
    g = {LOG: "\n".join([head, mk("Java", "NA")])}; assert "No scores yet" in str(Sim(L, g, ["Show"]).log)
    print("Simulation passed: all scenarios."); print("\n--- Sample progress screen ---\n" + t)
main()
