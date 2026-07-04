"""Ground a §103 obviousness argument in the MPEP — with real citations.

A patent-prosecution assistant should never assert what the MPEP says from
memory. This walks the same path a good agent would: search the manual, pull
the governing section's authorities, and resolve the key case to its holding —
every claim backed by a section number you can check.

    pip install mpep
    export MPEP_API_KEY=...        # free key at https://mpep.io/keys
    python office_action.py
"""

from mpep import Client

TOPIC = "obviousness rationale — motivation to combine references"

def main() -> None:
    mpep = Client()  # reads MPEP_API_KEY

    # 1. Find the governing sections.
    hits = mpep.search(TOPIC, scope="structured", limit=3)["results"]
    print(f"Governing MPEP sections for: {TOPIC}\n")
    for h in hits:
        print(f"  MPEP § {h['section']} — {h['where'].split('§')[-1].strip()[:70]}")

    top = hits[0]["section"]

    # 2. Pull that section's cited authorities (statutes + cases).
    section = mpep.get_section(top)
    cited = section.get("cited_authorities", {})
    print(f"\n§ {top} rests on:")
    for st in cited.get("statutes", [])[:4]:
        print(f"  statute  {st['citation']}")
    for cs in cited.get("cases", [])[:4]:
        print(f"  case     {cs['citation']}")

    # 3. Resolve the controlling case to its holding (verify before citing).
    ksr = mpep.resolve_citation("KSR")
    print("\nControlling authority — KSR Int'l Co. v. Teleflex Inc.:")
    print("  holding:", ksr.get("holding", "(no summary)"))
    print("  note   :", ksr.get("holding_note", ""))

    # 4. Where else the manual applies KSR — your citation ladder.
    cites = mpep.what_cites("KSR", limit=5).get("cited_in", [])
    print("\nKSR is applied in:")
    for c in cites:
        prop = c.get("proposition", "")
        print(f"  MPEP § {c['section']} ({c['mentions']}x)" + (f" — {prop[:60]}" if prop else ""))

    print("\nEvery line above is grounded in a pinned corpus revision.")


if __name__ == "__main__":
    main()
