from database.db import init_db
from data.historical import load_season
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true", help="Initialize the database")
    parser.add_argument("--load", type=int, help="Load a season (e.g. 2025)")
    parser.add_argument("--pregame", type=str, help="Team abbreviation for projection")
    parser.add_argument("--line", type=float, help="Book's hits line")
    parser.add_argument("--over", type=int, help="Over odds (e.g. -115)")
    parser.add_argument("--under", type=int, help="Under odds (e.g. -105)")
    args = parser.parse_args()

    if args.init:
        init_db()

    if args.load:
        load_season(args.load)

    if args.pregame and args.line and args.over and args.under:
        from models.projections import pregame_projection
        result = pregame_projection(args.pregame, args.line, args.over, args.under)
        print("\n--- Pregame Projection ---")
        for k, v in result.items():
            print(f"  {k}: {v}")

if __name__ == "__main__":
    main()