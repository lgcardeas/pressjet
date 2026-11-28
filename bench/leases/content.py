"""The synthetic PitaRent lease set: the same documents in every form a renderer receives.

PitaRent wrote these documents for its round-3 benchmark (Nov 28 2026) and gave them to Pressjet
as a public fixture. Every name, address and amount is made up.
"""

POOL = [
    "The Tenant shall pay the Rent in full on or before the first day of each month without demand or deduction.",
    "Payments received after the fifth day of the month are late, and the Late Fee stated in the Key Terms applies once per month.",
    "The Landlord may apply any payment first to unpaid fees and then to Rent, unless the law of the Commonwealth requires otherwise.",
    "The Tenant shall keep the Premises clean and safe and shall dispose of all waste in the containers provided.",
    "The Tenant shall not make alterations, install fixtures or paint any surface without the prior written consent of the Landlord.",
    "The Landlord shall make repairs needed to keep the Premises fit and habitable within a reasonable time after written notice.",
    "Either party may give notice by delivering it in person, by first-class mail, or through the PitaRent portal to the addresses below.",
    "The Security Deposit is held in a separate account used only for security deposits, at the bank named in the Key Terms.",
    "At the end of the tenancy the Landlord shall inspect the Premises and list any damage with an estimated cost of repair.",
    "No pet, other than an assistance animal, may be kept on the Premises without a signed Pet Addendum.",
    "The Tenant shall carry renter's insurance with liability coverage of at least one hundred thousand dollars during the Term.",
    "The Landlord may enter the Premises at reasonable times after two days' notice to inspect, repair or show the Premises.",
    "In an emergency the Landlord may enter without notice and shall inform the Tenant of the entry as soon as practicable.",
    "The Tenant shall not assign this Lease or sublet any part of the Premises without the written consent of the Landlord.",
    "Smoking of any substance is not permitted inside the dwelling, the garage or within twenty feet of any entrance.",
    "The Tenant is responsible for electricity, gas and internet service; the Landlord pays water, sewer and trash collection.",
    "Parking is limited to the driveway and the street in front of the Premises; inoperable vehicles may not be stored.",
    "If any provision of this Lease is held invalid, the remaining provisions remain in full force and effect.",
    "This Lease is the entire agreement of the parties and may be changed only by a written amendment signed by all parties.",
    "Each person who signs as Tenant is jointly and severally responsible for all obligations under this Lease.",
    "The Tenant acknowledges receipt of the lead-based paint disclosure and the pamphlet Protect Your Family From Lead in Your Home.",
    "The move-in damage list, signed by both parties, is attached as Attachment B and forms part of this Lease.",
    "Holding over after the end of the Term without a written renewal creates a month-to-month tenancy on the same terms.",
    "The Landlord shall return the Security Deposit, less itemized deductions, in the manner required by law.",
]
TITLES = [
    "Parties", "Premises", "Term", "Rent", "Late fees", "Security deposit", "Deposit account", "Utilities",
    "Occupants", "Use of the premises", "Pets", "Smoking", "Parking", "Maintenance by the tenant",
    "Repairs by the landlord", "Alterations", "Entry by the landlord", "Insurance", "Assignment and subletting",
    "Notices", "Move-in condition", "Move-out inspection", "Holding over", "Default", "Remedies", "Abandonment",
    "Lead-based paint", "Mold and moisture", "Smoke detectors", "Keys and locks", "Guests", "Noise", "Trash",
    "Yard care", "Snow and ice", "Appliances", "Pest control", "Joint liability", "Severability", "Entire agreement",
]
SIGNERS = [
    {"key": "t1", "name": "Maya Collins", "role": "Tenant"},
    {"key": "t2", "name": "Derek Collins", "role": "Tenant"},
    {"key": "m1", "name": "Sam Ortiz", "role": "Property manager, as agent for the owner"},
    {"key": "o1", "name": "Fenwyn Trail LLC, by Luis Cardenas, member", "role": "Owner"},
    {"key": "o2", "name": "Priya Shah", "role": "Owner"},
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

        rates = ["Rent: $2,350.00 per month", "Late fee: $50.00 after the 5th", "Returned payment fee: $35.00"]
        out.append({"n": i + 1, "title": TITLES[i % len(TITLES)], "paras": paras,
                    "list": rates if i % 6 == 3 else None})

    return out


BASE = {
    "id": "KY-2026-0001",
    "version": 3,
    "property": "2210 Fenwyn Trl, Louisville, KY 40205",
    "keyTerms": [
        ["Property", "2210 Fenwyn Trl, Louisville, KY 40205"],
        ["Landlord", "Fenwyn Trail LLC, by Luis Cardenas, member"],
        ["Tenants", "Maya Collins and Derek Collins"],
        ["Term", "November 1, 2026 to October 31, 2027"],
        ["Rent", "$2,350.00 on the 1st"],
        ["Security deposit", "$2,350.00"],
    ],
}
SCHEDULE = [[f"{MONTHS[(10 + m) % 12]} {2026 + (10 + m) // 12}", "1st", "$2,350.00"] for m in range(12)]
DAMAGE = [row.split("|") for row in [
    "Living room: scuff on wall by door|$40", "Kitchen: chipped counter edge|$120",
    "Bath: cracked tile near tub|$85", "Bedroom 1: torn window screen|$30", "Bedroom 2: carpet stain|$75",
    "Hall: missing outlet cover|$5", "Back door: sticking lock|$60", "Garage: dent in door panel|$150",
]]


def lease(count):
    return {**BASE, "title": "Residential Lease Agreement", "clauses": clauses(count), "schedule": SCHEDULE,
            "damage": DAMAGE, "signers": SIGNERS}


def notice():
    items = [{**c, "title": title} for c, title in zip(clauses(2), ["Amount due", "What happens next"])]

    return {**BASE, "title": "Notice of Late Rent", "clauses": items, "signers": SIGNERS[3:4]}


DOCS = {
    "notice": notice(),
    "addendum": {**BASE, "title": "Pet Addendum", "clauses": clauses(7), "signers": SIGNERS[:2] + SIGNERS[3:4]},
    "lease10": lease(16),
    "lease20": lease(40),
    "lease50": lease(104),
}
