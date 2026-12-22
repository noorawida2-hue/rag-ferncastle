"""Interpret the approved PDF's table and clause formats. Fail closed on absent evidence."""
import re
from datetime import timedelta
from decimal import Decimal as D, ROUND_HALF_UP
from ferncastle_rag import AS_OF_DATE as TODAY


class MissingEvidence(Exception):
    pass


def capture(text, pattern):
    match = re.search(pattern, text, re.I)
    if not match:
        raise MissingEvidence(pattern)
    return match.groups()


def cash(amount):
    return amount.quantize(D(".01"), rounding=ROUND_HALF_UP)


def usd(amount):
    return f"\u0024{cash(amount):,.2f}"


def when(day):
    return f"{day:%A, %B} {day.day}, {day.year}"


def cost(line):
    return line["quantity"] * line["unit_price"]


class Rules:
    def __init__(self, hits):
        self.text = {}
        for h in hits:
            p = h.passage
            self.text[p.section] = self.text.get(p.section, "") + " ".join(p.text.split()) + " "
        self.used = []

    def clause(self, section, *patterns):
        text = self.text.get(section, "")
        if not text or not all(re.search(p, text, re.I) for p in patterns):
            raise MissingEvidence(section)
        if section not in self.used:
            self.used.append(section)
        return text

    def extract(self, section, pattern):
        return capture(self.clause(section), pattern)

    def deadline(self, anchor, length):
        self.clause("1.3", "day after", "calendar days")
        return anchor + timedelta(days=int(length))

    def club(self, line, benefit):
        self.clause("9", "active on the day")
        return line["club_member"] and bool(re.search(benefit, self.text["9"], re.I))

    def pickup(self, rows):
        text = self.clause("5.4", "once for each pickup")
        method, fee = capture(text, r"came by ([\w-]+) delivery, we charge a pickup fee of \$([\d.]+)")
        if any(r["delivery_method"] == method.replace("-", "_") for r in rows):
            return D(fee)
        self.clause("5.4", "free return label")
        return D(0)

    def warranty(self, part):
        years, = self.extract("7.1", part + r" (\d+) years?")
        return f"{years} years"

    def window(self, category):
        table = self.clause("5.1")
        for label, days, percent in re.findall(
                r"([A-Z][a-zéô]+(?: and [a-zéô]+)?) (\d+) days (?:(\d+)%|None)", table):
            if category in label.lower().replace("é", "e"):
                return days, D(percent or 0)
        raise MissingEvidence(category)

    def returns(self, rows):
        lines, eligible, net = [], [], D(0)
        final = self.clause("5.2")
        for r in rows:
            item = r["name"]
            reason = next((label for flag, label in (("clearance", "clearance"),
                           ("made_to_order", "made-to-order"))
                           if r[flag] and label in final.lower()), None)
            if reason:
                self.clause("5.2", "final sale", "cannot be returned")
                lines.append(f"{item} is {reason} and final sale. It cannot be returned for a change of mind.")
                if r["category"] == "sofas":
                    self.clause("5.2", "warranty")
                    frame = self.warranty("Frames and structure")
                    cover = self.warranty("Upholstery fabric, leather and cushions")
                    lines.append(f"Defects are still covered from delivery. Frame {frame}, upholstery {cover}.")
                continue
            if r["made_to_order"] or r["clearance"] or not r["delivered_date"]:
                raise MissingEvidence("eligibility")
            if r["category"] == "mattresses":
                lines.append(self.trial(r))
                continue
            days, rate = self.window(r["category"])
            end = self.deadline(r["delivered_date"], days)
            if TODAY > end:
                lines.append(f"No. The {days}-day return window for {item} ended on {when(end)}.")
                continue
            eligible.append(r)
            waived = self.club(r, "no restocking fees")
            fee = cash(cost(r) * rate / 100) if not waived else D(0)
            label = (f"{rate}% restocking fee of {usd(fee)}" if fee else
                     "no restocking fee" + (" because of active Ferncastle Club membership" if waived else ""))
            lines.append(f"Yes. Request a return for {r['quantity']} × {item} by {when(end)}. "
                         f"Paid {usd(cost(r))}, {label}.")
            net += cost(r) - fee
        if eligible:
            self.clause("5.3", "complete", "condition")
            self.clause("5.4", "delivery fee and any assembly fees are not refunded")
            pickup = self.pickup(eligible)
            if net < pickup:
                raise MissingEvidence("negative refund")
            charge = f"one {usd(pickup)} pickup fee" if pickup else "a free parcel return label"
            lines.append(f"Estimated refund {usd(net-pickup)} after {charge}. "
                         f"The original {usd(rows[0]['delivery_fee'])} delivery fee and any assembly fees are not refunded. "
                         "Items must be complete and in their delivered condition.")
        return lines

    def trial(self, r):
        text = self.clause("5.5", "exchange it once", "exchange is free", "no restocking fee",
                           "protector", "stains", "pay the difference")
        low, high = capture(text, r"Between night (\d+) and night (\d+)")
        age = (TODAY-r["delivered_date"]).days
        end = self.deadline(r["delivered_date"], high)
        if not int(low) <= age <= int(high):
            return f"Night {age} is outside the request period of nights {low}–{high}."
        fee = self.pickup([r])
        return (f"Night {age} is inside the {high}-night trial ending {when(end)}. "
                "Choose one free exchange for a different mattress and pay any upgrade difference, "
                f"or return it for {usd(cost(r)-fee)} ({usd(cost(r))} minus {usd(fee)} pickup, "
                "no restocking fee). Use a protector. Stained mattresses are excluded.")

    def damage(self, r):
        days, = self.extract("6.1", r"within (\d+) days")
        end = self.deadline(r["delivered_date"], days)
        if TODAY <= end:
            self.clause("6.1", "photos", "packaging", "repair", "replace", "free of charge")
            return [f"{r['name']} is in time through {when(end)}. Send photos of the damage and "
                    "packaging for free repair or replacement at Ferncastle’s choice."]
        self.clause("6.2", "cosmetic", "not covered")
        self.clause("7.2", "cosmetic")
        return [f"{r['name']} is too late for a delivery damage report. The deadline was {when(end)}. "
                "Late cosmetic damage is not covered by warranty."] + self.returns([r])

    def match(self, r):
        text = self.clause("2.2", "each unit", "clearance", "once", "original payment method")
        days, = capture(text, r"within (\d+) days from your order date")
        end = self.deadline(r["order_date"], days)
        prefix = r["order_id"] + " — "
        if TODAY > end:
            return prefix + f"No. The {days}-day price-match period ended on {when(end)}."
        delta = r["unit_price"] - r["current_price"]
        if r["clearance"] or delta <= 0:
            return prefix + "No eligible price difference."
        return prefix + (f"Yes, {usd(delta*r['quantity'])} ({r['quantity']} × {usd(delta)}) "
                         f"to your original payment method if not already matched. Contact us by {when(end)}.")

    def cancel(self, rows):
        r = rows[0]
        self.clause("8.1", "free of charge until", "dispatched")
        if r["status"] not in ("processing", "in_production"):
            return ["This order is no longer open for cancellation."]
        total = r["delivery_fee"] + sum(cost(x) + x["assembly_fee"] for x in rows)
        kept, lines = D(0), []
        for x in rows:
            if not x["made_to_order"]:
                lines.append(f"{x['quantity']} × {x['name']} refunded in full on cancellation.")
                continue
            t = self.clause("8.2", "next day", "including the delivery fee")
            pct, = capture(t, r"deposit of (\d+)%")
            end = self.deadline(r["order_date"], 1)  # 'next day' parsed above
            if TODAY > end:
                kept += cash(cost(x) * D(pct) / 100)
                lines.append(f"Free cancellation for {x['name']} ended {when(end)}. "
                             f"Ferncastle retains a {pct}% deposit of {usd(cash(cost(x)*D(pct)/100))}.")
        lines.append(f"You can still cancel {r['order_id']}. Estimated refund {usd(total-kept)} "
                     f"of {usd(total)} paid at order level, including the {usd(r['delivery_fee'])} delivery fee in full.")
        if r["payment_method"] == "installments":
            self.clause("2.1", "installments")
            lines.append("The installment payment history is unavailable.")
        return lines

    def move(self, r):
        days, fee = self.extract("3.3", r"at least (\d+) days.*?rescheduling costs \$(\d+)")
        late = (r["delivery_slot"]-TODAY).days < int(days)
        charge = D(fee) if late and not self.club(r, "free rescheduling") else D(0)
        notice = f"less than {days} days away" if late else f"at least {days} days away"
        return (f"Yes, you can request a move. The slot is {when(r['delivery_slot'])}, {notice}. "
                f"Rescheduling costs {usd(charge)}. No new date has been booked.")
