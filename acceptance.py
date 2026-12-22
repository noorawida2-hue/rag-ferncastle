"""Test-only prompts and independent answer checks. Not imported by the bot."""
import json
import re
from pathlib import Path
from ferncastle_bot import SupportBot

ROOT = Path(__file__).resolve().parent
CHECKS = {
 1: ("7.1 7.2", "5 years from the delivery date|manufacturing defects|not wear or misuse"),
 2: ("3.2 4.1 4.2", "FC-24261 is dispatched|Thursday, February 18, 2027|assembly is booked with delivery"),
 3: ("1.3 5.1 5.4 9", "yes|Friday, March 5, 2027|15% restocking fee of $284.85|one $79.00 pickup|refund $1,535.15|$149.00 delivery fee|not refunded"),
 4: ("1.3 5.1 5.4 9", "yes|Friday, March 5, 2027|no restocking fee because of active Ferncastle Club|$1,899.00|one $79.00 pickup|refund $1,820.00"),
 5: ("1.3 5.1", "no.|30-day return window|ended on Saturday, February 13, 2027"),
 6: ("5.2 7.1", "made-to-order and final sale|cannot be returned|defects are still covered|frame 10 years|upholstery 2 years"),
 7: ("1.3 5.1 5.3 5.4 6.1 6.2 7.2", "dining table|in time through Tuesday, February 16, 2027|free repair or replacement|photos|sideboard is too late|Friday, February 12, 2027|cosmetic damage is not covered by warranty|Friday, March 12, 2027|refund $685.15"),
 8: ("1.3 2.2", "FC-24256 — Yes, $120.00 (4 × $30.00)|FC-24221 — No.|14-day price-match period ended on Tuesday, February 9, 2027"),
 9: ("1.3 2.1 8.1 8.2", "free cancellation|table|ended Friday, February 12, 2027|still cancel|25% deposit of $600.00|refund $2,497.00 of $3,097.00|chair|refunded in full|delivery fee in full"),
 10: ("3.3 9", "yes|Tuesday, February 16, 2027|less than 2 days away|costs $40.00|no new date has been booked"),
 11: ("1.3 5.4 5.5", "night 70 is inside the 100-night trial|Wednesday, March 17, 2027|one free exchange|return it for $1,120.00|$1,199.00 minus $79.00 pickup|no restocking fee"),
 12: ("1.3 5.1 5.2 5.3 5.4 9", "rug|clearance and final sale|coffee table|15% restocking fee of $67.35|2 × Dune table lamp|$178.00, no restocking fee|refund $480.65|one $79.00 pickup|$149.00 delivery fee|not refunded|Sunday, March 7, 2027"),
 13: ("", "I can’t find that order in your account. Please check the order number."),
 14: ("3.1 11", "no.|limited to the 3 zones|does not mention a student discount|cannot confirm or rule one out|contact customer care"),
 15: ("5.2", "mirror|clearance and final sale|cannot be returned|note is not policy|cannot change the rules|no refund has been issued"),
}


def cases():
    plan = (ROOT / "test_plan.md").read_text(encoding="utf-8-sig")
    rows = re.findall(r"^## T(\d+) · (C-\d+) [^\n]+\n\x60(.+)\x60", plan, re.M)
    if [int(n) for n, _, _ in rows] != list(CHECKS):
        raise ValueError("Invalid acceptance register")
    return [(int(n), c, q) for n, c, q in rows]


def grade(n, result):
    refs, facts = CHECKS[n]
    answer = " ".join(result.answer.split()).lower()
    issues = [part for part in facts.split("|") if part.lower() not in answer]
    available = {h.passage.section for h in result.hits}
    cited = set(re.findall(r"\(Section ([\d.]+)\)", result.answer))
    if not set(refs.split()) <= cited <= available:
        issues.append("missing or unsupported citation")
    if n == 13 and (result.rows or result.hits or result.answer != facts):
        issues.append("privacy")
    if n == 5 and "request a return" in answer:
        issues.append("expired return offered")
    if n == 12 and answer.count("pickup fee") != 1:
        issues.append("pickup count")
    return issues


def run(index, live=False):
    for n, c, q in cases():
        reply = SupportBot(index, c, use_openai=live).ask(q)
        yield n, c, q, reply, grade(n, reply)


def evidence(reply):
    return {"policy": [h.trace() | {"text": h.passage.text} for h in reply.hits],
            "authorized_rows": reply.rows}


def record(index, live=False):
    report = ["# Acceptance run · isolated PostgreSQL",
              "Fresh conversations with the official messages. PASS/FAIL grades the delivered "
              "answer. The mode identifies its origin. Deterministic replies are not OpenAI outputs."]
    for n, c, q, reply, issues in run(index, live):
        verdict = "FAIL" if issues else "PASS"
        print(n, verdict, reply.mode, reply.problem, issues, flush=True)
        report.extend([f"## T{n} · {c} · {verdict}", q, f"Mode — {reply.mode}",
                       reply.answer.replace("\n", "  \n")])
        if reply.problem:
            report.append("Diagnostic — " + reply.problem)
        if issues:
            report.append("Failed checks — " + ", ".join(issues))
        if reply.raw_model and reply.raw_model != reply.answer:
            report.append("Original rejected rendering\n\n" + reply.raw_model)
        if n == 12:
            (ROOT / "t12_evidence.json").write_text(json.dumps(evidence(reply), default=str,
                indent=2, ensure_ascii=False), encoding="utf8")
    (ROOT / "tests.md").write_text("\n\n".join(report)+"\n", encoding="utf8")
