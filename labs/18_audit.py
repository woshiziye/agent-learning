from dataclasses import replace

from desk.audit import replay
from desk.control import Desk, SAMPLE

if __name__ == "__main__":
    d = Desk()
    d.submit(SAMPLE, 0)
    d.submit(replace(SAMPLE, key="R2"), 1)
    d.approve("mei", SAMPLE, 2)
    d.submit(SAMPLE, 3)
    d.submit(SAMPLE, 4)
    for event in d.events:
        print(event)
    for rows in (d.events[::-1], d.events[:1] + d.events[2:]):
        print("R1", replay(rows, "lin", "R1"))
    print("R2", replay(d.events, "lin", "R2"))
    print("R3", replay(d.events, "lin", "R3"))
