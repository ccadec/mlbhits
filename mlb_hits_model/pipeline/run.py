from data.historical import load_season
from config.settings import LAST_SEASON, CURRENT_SEASON

def run_pipeline():
    print(f"Loading {LAST_SEASON} data...")
    load_season(LAST_SEASON)
    print(f"Loading {CURRENT_SEASON} data...")
    load_season(CURRENT_SEASON)
    print("Pipeline complete.")

if __name__ == "__main__":
    run_pipeline()