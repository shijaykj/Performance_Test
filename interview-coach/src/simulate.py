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
        s.v, s.o, s.log, s.clip, s.req, s.reqs, s.depth, s.ran = {}, {}, [], "", None, [], 0, set()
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
        w = s.text(s.val(w)); return {4: t == w, 5: t != w, 8: t.startswith(w), 9: t.endswith(w), 99: w in t, 999: w not in t}[c]
    def run(s, i, end):
        while i < end:
            a = s.a[i]; n = a["WFWorkflowActionIdentifier"].removeprefix(P); p = a["WFWorkflowActionParameters"]
            if p.get("WFControlFlowMode") == 0:
                g = s.group(i)
                if n == "conditional":
                    if s.cond(p): s.run(i + 1, g[1])
                    elif len(g) == 3: s.run(g[1] + 1, g[2])
                elif n == "choosefrommenu":
                    c = s.menus.pop(0); assert c in "".join(p["WFMenuItems"]), (c, p["WFMenuItems"]); s.log.append(("menu", s.text(s.val(p["WFMenuPrompt"])), c))
                    t = [s.a[j]["WFWorkflowActionParameters"]["WFMenuItemTitle"] for j in g[1:-1]]
                    assert t == p["WFMenuItems"]; k = [j for j, x in enumerate(t) if c in x][0]; s.run(g[1+k] + 1, g[2+k])
                else:
                    items = s.val(p["WFInput"]) if n == "repeat.each" else range(int(float(s.text(s.val(p["WFRepeatCount"])))))
                    for k, it in enumerate(items if isinstance(items, (list, range)) else [items]):
                        s.depth += 1; x = f" {s.depth}" if s.depth > 1 else ""   # nested loops get numbered names
                        s.v["Repeat Index" + x] = k + 1; s.v["Repeat Item" + x] = it; s.run(i + 1, g[-1]); s.depth -= 1
                i = g[-1] + 1; continue
            s.ran.add(i); r = s.do(n, {k: s.val(v) for k, v in p.items()}, p)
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
            return l[0] if k == "First Item" else l[-1] if k == "Last Item" else l[int(p["WFItemRangeStart"])-1:int(p["WFItemRangeEnd"])] if k == "Items in Range" else l[int(p["WFItemIndex"]) - 1]
        if n == "text.split": return T(p["text"]).split(p.get("WFTextCustomSeparator", "\n"))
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
            s.req = json.loads(T(p["WFRequestVariable"])); s.reqs.append(s.req["messages"][0]["content"]); s.head = p["WFHTTPHeaders"]; return s.api(s.req)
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

HIST = "interview_question_history.txt"
KEY = dict(key="sk-ant-test")
ideal_text = "SPOKEN ANSWER\nI would start with the *evidence*.\nQUESTION: is this a trap?\nSCORE: 3"
class Claude:
    """Fake API: answers by request type and writes a different question each time."""
    def __init__(s): s.n = 0
    def __call__(s, req):
        c = req["messages"][0]["content"]; assert "\n" not in c
        if "completely new interview question" in c: s.n += 1; x = f"QUESTION: Generated {s.n} for {c.split('TOPIC: ')[1].split(' RECENT')[0]}?"
        elif "SPOKEN ANSWER" in c: x = ideal_text
        else: return daily_api(req)
        return {"content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": x}]}
kinds = lambda s: ["new" if "completely new interview question" in c else "ideal" if "SPOKEN ANSWER" in c else "score" for c in s.reqs]
hist = lambda f: [l.split(" | ", 1)[1].split(" :: ") for l in f.get(HIST, "").splitlines()]
qmenus = lambda s: [e[1].split("\n\n", 1) for e in s.log if e[0] == "menu" and "\n\n" in e[1]]
shown = lambda s: [e[1] for e in s.log if e[0] == "previewdocument"]

def daily_tests(f):
    D = "Daily Interview Question"; ran = set()
    def run(*a, **k):
        s = Sim(D, *a, **k); ran.update(s.ran); return s
    MENU = ["Answer by voice", "Type my answer", "View ideal interview answer", "Next question", "Not now"]
    acts = plistlib.loads((ROOT / f"{D}.xml").read_bytes())["WFWorkflowActions"]
    lists = [a["WFWorkflowActionParameters"]["WFMenuItems"] for a in acts if "WFMenuItems" in a["WFWorkflowActionParameters"]]
    assert MENU in lists and ["Practice this answer", "Next question", "Return to question menu"] in lists
    assert sum(a["WFWorkflowActionIdentifier"].endswith("downloadurl") for a in acts) == 1   # one Claude step
    # Not now: question is shown and remembered, nothing is sent or logged, nothing is revealed
    s = run(f, ["Not now"], api=Claude(), **KEY); assert not s.reqs and not rows(f) and len(hist(f)) == 1 and not shown(s) and s.log[0][0] == "notification"
    q0 = hist(f)[0]
    # Voice, with awkward characters. Same question as before, and one history line only
    s = run(f, ["Answer by voice"], [NASTY], api=Claude(), **KEY)
    r = rows(f); assert kinds(s) == ["score"] and len(r) == 1 and [r[0]["Topic"], r[0]["Question"]] == q0 and r[0]["Score"] == "7" and r[0]["Mode"] == "Daily" and r[0]["Date"] == "2026-12-24"
    assert s.req["model"] == "claude-opus-5-6" and "GC logs" in s.reqs[0] and s.head["x-api-key"] == "sk-ant-test" and len(hist(f)) == 1
    assert "Score: 7" in shown(s)[-1] and not any("IDEAL" in x for x in shown(s))
    # Already answered today
    s = run(f, ["Stop"]); assert len(rows(f)) == 1
    # Typed, free route
    s = run(f, ["Open", "Type my", "Yes"], ["typed"], clip=lambda p: "SCORE: 10/10\nSTRENGTHS: all"); assert rows(f)[-1]["Score"] == "10" and rows(f)[-1]["Answer"] == "typed"
    s = run(f, ["Open", "Type my", "Yes"], ["typed"]); assert rows(f)[-1]["Score"] == "NA" and rows(f)[-1]["Feedback"] == "Not evaluated."   # copied nothing
    s = run(f, ["Open", "Type my", "No"], ["typed"]); assert rows(f)[-1]["Score"] == "NA"
    # API error and refusal fall back to the free route for answers
    for bad in ({"type": "error", "error": {"message": "invalid x-api-key"}}, {"stop_reason": "refusal", "content": []}):
        s = run(f, ["Open", "Type my", "Yes"], ["typed"], api=lambda q: bad, clip=lambda p: "SCORE: 0", **KEY); assert rows(f)[-1]["Score"] == "0"
    # Ideal answer, then each of its three choices, on both routes
    for auto in (True, False):
        kw = dict(api=Claude(), **KEY) if auto else dict(clip=lambda p: ideal_text if "SPOKEN" in p else "SCORE: 6")
        y = [] if auto else ["Yes"]
        g = {}; s = run(g, ["View", *y, "Practice", *y], ["in my words"], **kw)
        assert "IDEAL INTERVIEW ANSWER" in shown(s)[0] and hist(g)[0][1] in shown(s)[0] and "SPOKEN ANSWER" in shown(s)[0] and len(shown(s)) == 2
        assert rows(g)[0]["Mode"] == "Practice" and rows(g)[0]["Answer"] == "in my words" and rows(g)[0]["Score"] == ("7" if auto else "6")
        if auto: assert kinds(s) == ["ideal", "score"] and hist(g)[0][1] in s.reqs[0] and hist(g)[0][0] in s.reqs[0]
        g = {}; s = run(g, ["View", *y, "Return", "Not now"], **kw); m = qmenus(s); assert m[0] == m[1] and not rows(g) and len(hist(g)) == 1
        g = {}; s = run(g, ["View", *y, "Next", "Type my", *y], ["a"], **kw); m = qmenus(s)
        assert m[0] != m[1] and m[1] == hist(g)[1] and rows(g)[0]["Question"] == m[1][1] and rows(g)[0]["Mode"] == "Daily"
    for no in (["No"], ["Yes"]):   # reply skipped, or the prompt itself pasted back
        g = {}; s = run(g, ["View", *no, "Not now"]); assert not shown(s) and "No ideal answer received" in str(s.log)
    # Next question with a key: Claude writes it, topics rotate, recent questions are sent along
    g = {}; c = Claude(); s = run(g, ["Next question"] * 50 + ["Not now"], api=c, **KEY); m = qmenus(s)
    assert len(m) == 51 and m == hist(g) and len({q for _, q in m}) == 51 and kinds(s) == ["new"] * 50
    assert all(TOPICS[(TOPICS.index(a[0]) + 1) % 4] == b[0] for a, b in zip(m, m[1:])) and all(q == f"Generated {i} for {t}?" for i, (t, q) in enumerate(m[1:], 1))
    assert "Generated 49 " in s.reqs[-1] and "Generated 10 " in s.reqs[-1] and "Generated 9 " not in s.reqs[-1]   # last 40
    # Next question for free: every stored question once, no Claude app, then the Claude app writes new ones
    g = {}; s = run(g, ["Next question"] * 59 + ["Not now"]); m = qmenus(s)
    assert len({q for _, q in m}) == 60 and not any("Claude app" in str(e) for e in s.log) and all(TOPICS[(TOPICS.index(a[0]) + 1) % 4] == b[0] for a, b in zip(m, m[1:]))
    s = run(g, ["Next question", "Yes", "Not now"], clip=lambda p: "QUESTION: Brand new one?"); m = qmenus(s); assert m[1][1] == "Brand new one?" and hist(g)[-1] == m[1]
    s = run(g, ["Next question", "Yes", "Next question", "No", "Not now"], clip=lambda p: "QUESTION: Brand new one?"); m = qmenus(s)
    assert m[0] == m[1] == m[2] and str(s.log).count("No new question yet") == 2 and len(hist(g)) == 61   # exact repeat, then skipped
    # Next question when the API fails or repeats itself: stored question instead
    for bad in ({"error": {"message": "overloaded"}}, {"content": []}, {"content": [{"type": "text", "text": "Sorry"}]}):
        g = {}; s = run(g, ["Next question", "Not now"], api=lambda q: bad, **KEY); m = qmenus(s); assert m[0] != m[1] and f"{m[1][0]} :: {m[1][1]}" in BANK
    g = {}; same = lambda q: {"content": [{"type": "text", "text": "QUESTION: Same \"one\"?"}]}
    s = run(g, ["Next question"] * 3 + ["Not now"], api=same, **KEY); m = qmenus(s); assert m[1][1] == "Same 'one'?" and len({q for _, q in m}) == 4
    # Existing users: questions in the old log are not offered again
    old = [b.split(" :: ") for b in BANK[:40]]
    g = {LOG: "\n".join(['"Date","Mode","Topic","Score","Question","Answer","Feedback"'] + [f'"2026-12-01","Mock","{t}","5","{q}","a","f"' for t, q in old])}
    s = run(g, ["Next question"] * 19 + ["Not now"]); assert not {q for _, q in qmenus(s)} & {q for _, q in old}
    # 60 days: no repeats and the topic changes daily, also with extra questions on some days
    g, seen, last, c = {}, [], None, Claude()
    for k in range(60):
        extra = k % 12 == 5
        s = run(g, ["Next question"] * extra + ["Type my"], ["x"], api=c, now=dt.datetime(2027, 1, 1, 8) + dt.timedelta(days=k), **KEY)
        m = qmenus(s); seen.append(m[0][1]); assert m[0][0] != last; last = m[0][0]
    assert len(set(seen)) == 60
    s = run(g, ["Not now"], now=dt.datetime(2027, 3, 2, 8)); assert len(qmenus(s)) == 1   # stored list used up: starts over
    missed = [i for i, a in enumerate(acts) if i not in ran and "WFControlFlowMode" not in a["WFWorkflowActionParameters"] and not a["WFWorkflowActionIdentifier"].endswith("comment")]
    assert not missed, f"actions never reached: {missed}"
    print(f"Daily: all menu branches passed, every one of its {len(acts)} actions was reached.")

def check_if_inputs():
    """Every If that compares a value must read the output of an action with a fixed type (see build.py)."""
    n = 0
    for f in sorted(ROOT.glob("*.xml")):
        acts = plistlib.loads(f.read_bytes())["WFWorkflowActions"]
        made = {a["WFWorkflowActionParameters"].get("UUID"): a["WFWorkflowActionIdentifier"].removeprefix(P) for a in acts}
        for i, a in enumerate(acts):
            p = a["WFWorkflowActionParameters"]
            if a["WFWorkflowActionIdentifier"] != P + "conditional" or p["WFControlFlowMode"] or p["WFCondition"] in (100, 101): continue
            v = p["WFInput"]["Variable"]["Value"]; text = p["WFCondition"] in (4, 5, 8, 9, 99, 999)
            assert v["Type"] == "ActionOutput" and made[v["OutputUUID"]] in (("gettext",) if text else ("math", "count")), (f.name, i, v)
            assert p["WFConditionalActionString" if text else "WFNumberValue"]; n += 1
    print(f"If inputs: all {n} comparisons read a fixed-type output.")

def main():
    check_if_inputs()
    D, M, L = "Daily Interview Question", "Mock Interview", "Learning Progress"
    f = {}
    s = Sim(L, f, ["Show"]); assert "No results yet" in str(s.log)
    daily_tests(f)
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
