"""The synthetic lease set: the same documents in every form a renderer receives.

Pressjet wrote these documents as a test fixture, modelled on the structure of a residential lease
(key terms, numbered clauses, a rent schedule, signatures and a move-in damage list). Every name,
address, amount and clause is made up.
"""

POOL = [
    "The Resident shall pay the monthly Rent on or before the first day of each month, in one payment and without setoff.",
    "Rent received after the fourth day of the month is late, and the Late Charge in the Key Terms is added once for that month.",
    "The Owner may credit any payment first to outstanding charges and then to Rent, except where state law sets another order.",
    "The Resident shall keep the Unit in a clean and sanitary condition and shall place all refuse in the bins supplied for it.",
    "The Resident shall not remove fixtures, change locks, hang shelving or repaint walls without the Owner's written approval.",
    "The Owner shall carry out the repairs needed to keep the Unit safe and habitable within a reasonable time after a written request.",
    "Notices under this Agreement may be delivered by hand, sent by certified mail, or posted through the online resident portal.",
    "The Security Deposit is kept in a separate trust account that holds only deposits, at the institution named in the Key Terms.",
    "When the Resident moves out, the Owner shall walk through the Unit and record any damage together with a repair estimate.",
    "No animal other than a service or support animal may live in the Unit unless the parties have signed an Animal Addendum.",
    "The Resident shall keep a renter's insurance policy with at least one hundred thousand dollars of liability cover for the whole Term.",
    "The Owner may enter the Unit at reasonable hours on forty-eight hours' notice to inspect it, make repairs or show it to others.",
    "If there is an emergency the Owner may enter at once and shall tell the Resident about the entry as soon as it is practical.",
    "The Resident shall not transfer this Agreement or rent out any room of the Unit without first obtaining the Owner's consent in writing.",
    "No one may smoke or vape inside the Unit, on its balcony, in the storage room or within twenty-five feet of any doorway.",
    "The Resident pays for electricity, heating gas and broadband; the Owner pays for water, sewer and the collection of refuse.",
    "Vehicles may be parked only in the assigned space and the visitor bays; vehicles that do not run may not be kept on site.",
    "Should a court find any clause of this Agreement unenforceable, every other clause continues to bind the parties.",
    "This Agreement contains the whole understanding of the parties and can be amended only in a writing signed by each of them.",
    "Every person who signs as Resident is liable, together and individually, for every obligation in this Agreement.",
    "The Resident confirms receiving the lead-based paint disclosure for older housing and the federal pamphlet that goes with it.",
    "The move-in condition report, signed by both parties, is Attachment B and is incorporated into this Agreement.",
    "If the Resident stays after the Term ends without a signed renewal, the tenancy continues from month to month on these terms.",
    "The Owner shall refund the Security Deposit, minus any itemized deductions, within the time and in the way the law requires.",
]
TITLES = [
    "Parties", "Unit", "Term", "Rent", "Late charges", "Security deposit", "Deposit account", "Utilities",
    "Occupants", "Use of the unit", "Animals", "Smoking", "Parking", "Care by the resident",
    "Repairs by the owner", "Alterations", "Entry by the owner", "Insurance", "Transfer and subletting",
    "Notices", "Move-in condition", "Move-out walk-through", "Holding over", "Default", "Remedies", "Abandonment",
    "Lead-based paint", "Mold and moisture", "Smoke alarms", "Keys and locks", "Guests", "Quiet hours", "Refuse",
    "Common areas", "Winter weather", "Appliances", "Pest control", "Joint liability", "Severability", "Whole agreement",
]
SIGNERS = [
    {"key": "t1", "name": "Nora Whitfield", "role": "Resident"},
    {"key": "t2", "name": "Owen Whitfield", "role": "Resident"},
    {"key": "m1", "name": "Ravi Menon", "role": "Managing agent, on behalf of the owner"},
    {"key": "o1", "name": "Larkspur Court LLC, by Elena Brandt, member", "role": "Owner"},
    {"key": "o2", "name": "Hannah Lowe", "role": "Owner"},
]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


def clauses(count):
    out, k = [], 0

    for i in range(count):
        paras = []

        for p in range(2):
            sentences = []

            for _ in range(5 + (i + p) % 3):
                sentences.append(POOL[(k * 7) % len(POOL)])
                k += 1

            paras.append(" ".join(sentences))

        rates = ["Rent: $1,975.00 per month", "Late charge: $45.00 after the 4th", "Returned payment charge: $30.00"]
        out.append({"n": i + 1, "title": TITLES[i % len(TITLES)], "paras": paras,
                    "list": rates if i % 6 == 3 else None})

    return out


BASE = {
    "id": "OH-2026-0417",
    "version": 2,
    "property": "1847 Larkspur Ct, Columbus, OH 43214",
    "keyTerms": [
        ["Unit", "1847 Larkspur Ct, Columbus, OH 43214"],
        ["Owner", "Larkspur Court LLC, by Elena Brandt, member"],
        ["Residents", "Nora Whitfield and Owen Whitfield"],
        ["Term", "December 1, 2026 to November 30, 2027"],
        ["Rent", "$1,975.00 on the 1st"],
        ["Security deposit", "$1,975.00"],
    ],
}
SCHEDULE = [[f"{MONTHS[(11 + m) % 12]} {2026 + (11 + m) // 12}", "1st", "$1,975.00"] for m in range(12)]
DAMAGE = [row.split("|") for row in [
    "Entry: scratched door frame|$35", "Kitchen: burn mark on counter|$110",
    "Bath: loose towel bar|$25", "Bedroom 1: bent blind slats|$40", "Bedroom 2: worn carpet by closet|$90",
    "Hall: cracked switch plate|$6", "Patio door: torn screen|$55", "Storage room: dented door|$140",
]]


def lease(count):
    return {**BASE, "title": "Residential Rental Agreement", "clauses": clauses(count), "schedule": SCHEDULE,
            "damage": DAMAGE, "signers": SIGNERS}


def notice():
    items = [{**c, "title": title} for c, title in zip(clauses(2), ["Balance due", "Next steps"])]

    return {**BASE, "title": "Notice of Overdue Rent", "clauses": items, "signers": SIGNERS[3:4]}


DOCS = {
    "notice": notice(),
    "addendum": {**BASE, "title": "Animal Addendum", "clauses": clauses(7), "signers": SIGNERS[:2] + SIGNERS[3:4]},
    "lease10": lease(16),
    "lease20": lease(40),
    "lease50": lease(104),
}
