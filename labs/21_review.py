import sys
from desk.review import review

if __name__ == "__main__":
    for ref in sys.argv[1:] or ("D1", "D2", "D3", "D4"):
        print(ref, review(ref))
