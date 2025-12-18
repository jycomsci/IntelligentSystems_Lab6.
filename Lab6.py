import pandas as pd
import random

# ---- Set random seed for consistent behavior ----
random.seed(42)

# Load movie and rating data
movies_df = pd.read_csv(
    r"C:\Users\Jylishcia\Downloads\school\CS Electives\Laboratory\6\movies.csv"
)
ratings_df = pd.read_csv(
    r"C:\Users\Jylishcia\Downloads\school\CS Electives\Laboratory\6\ratings.csv"
)

# ---- Clean movie data ----
movies_df = movies_df.drop_duplicates(subset="title")
movies_df = movies_df[movies_df["genres"] != "(no genres listed)"]
movies_df["year"] = movies_df["title"].str.extract(r"\((\d{4})\)")
movies_df["title"] = movies_df["title"].str.replace(
    r"\s*\(\d{4}\)", "", regex=True
).str.strip()

# ---- Calculate average ratings ----
rating_stats = ratings_df.groupby("movieId")["rating"].agg(["mean"])
movies_df["rating"] = movies_df["movieId"].map(rating_stats["mean"]).fillna(0)

# ---- Get unique genres ----
unique_genres = sorted({g for gs in movies_df["genres"] for g in gs.split("|")})

# ---- Session storage ----
session_feedback = {"likes": set(), "dislikes": set()}
fixed_recommendations = None

# ---- Display genres ----
def display_genres():
    print("\nAvailable Genres:")
    for i, genre in enumerate(unique_genres, start=1):
        print(f"{i}. {genre}")

# ---- Set preference ----
def set_preference():
    display_genres()
    while True:
        user_input = input(
            "\nSelect genre number(s) (space- or comma-separated): "
        ).replace(",", " ").strip()
        try:
            indices = [int(i) for i in user_input.split()]
            selected_genres = [
                unique_genres[i - 1]
                for i in indices
                if 1 <= i <= len(unique_genres)
            ]
            if selected_genres:
                break
            print("Invalid selection.")
        except ValueError:
            print("Please enter numbers only.")

    while True:
        try:
            rating_input = input("Enter preferred rating(s) (0–5): ").replace(",", " ")
            ratings = [float(r) for r in rating_input.split() if 0 <= float(r) <= 5]
            if ratings:
                break
            print("Invalid rating(s).")
        except ValueError:
            print("Invalid rating(s).")

    return {"genres": selected_genres, "rating": ratings}

# ---- Generate fixed recommendations ----
def generate_fixed_recommendations(user, top_n=20):
    global fixed_recommendations

    user_genres = set(user["genres"])
    min_rating = min(user["rating"])
    max_rating = max(user["rating"]) + 1

    recs = movies_df.copy()
    recs = recs[recs["genres"].apply(lambda g: bool(set(g.split("|")) & user_genres))]
    recs = recs[(recs["rating"] >= min_rating) & (recs["rating"] < max_rating)]

    # ---- Split into bands ----
    high_4xx = recs[recs["rating"] >= 4.0].copy()
    mid_3xx  = recs[(recs["rating"] >= 3.0) & (recs["rating"] < 4.0)].copy()

    # ---- Deduplicate rounded ratings ----
    high_4xx["rating_rounded"] = high_4xx["rating"].round(2)
    mid_3xx["rating_rounded"]  = mid_3xx["rating"].round(2)

    high_4xx = high_4xx.drop_duplicates(subset="rating_rounded")
    mid_3xx  = mid_3xx.drop_duplicates(subset="rating_rounded")

    # ---- Top N selection ----
    top_4_count = top_n // 2
    top_3_count = top_n - top_4_count

    selected_4xx = high_4xx.head(top_4_count)
    selected_3xx = mid_3xx.head(top_3_count)

    final_recs = pd.concat([selected_4xx, selected_3xx])
    final_recs = final_recs.sort_values("rating", ascending=False)
    final_recs = final_recs.reset_index(drop=True)
    final_recs["original_index"] = final_recs.index

    fixed_recommendations = final_recs

# ---- Recommend ----
def recommend():
    global fixed_recommendations
    if fixed_recommendations is None:
        print("Set preferences first.")
        return None

    display_df = fixed_recommendations.copy()

    def adjust_rating(row):
        r = row["rating"]
        if row["movieId"] in session_feedback["likes"]:
            return min(r + 0.01, 5)
        if row["movieId"] in session_feedback["dislikes"]:
            return max(r - 0.01, 0)
        return r

    display_df["rating"] = display_df.apply(adjust_rating, axis=1)
    display_df = display_df.sort_values(
        by=["rating", "original_index"],
        ascending=[False, True]
    ).reset_index(drop=True)

    display_df.index += 1
    display_df["rating"] = display_df["rating"].round(2)

    print("\nTOP 20 RECOMMENDATION")
    print(display_df[["title", "year", "genres", "rating"]])

    return display_df

# ---- Feedback ----
def simple_feedback(recommended_df):
    if recommended_df is None or recommended_df.empty:
        return

    print("\nFEEDBACK\nPress ENTER if none")
    like_input = input("Enter movie/s (number) you like: ").replace(",", " ").strip()
    if like_input:
        for i in map(int, like_input.split()):
            if 1 <= i <= len(recommended_df):
                session_feedback["likes"].add(recommended_df.iloc[i - 1]["movieId"])

    dislike_input = input("Enter movie/s (number) you dislike: ").replace(",", " ").strip()
    if dislike_input:
        for i in map(int, dislike_input.split()):
            if 1 <= i <= len(recommended_df):
                session_feedback["dislikes"].add(recommended_df.iloc[i - 1]["movieId"])

# ---- Main loop ----
def start():
    while True:
        print("\nChoose option:")
        print("1. Set Preference")
        print("2. See Recommendation")
        print("3. Exit")
        choice = input("Select option: ").strip()

        if choice == "1":
            user = set_preference()
            generate_fixed_recommendations(user, top_n=20)
            print("Preferences saved!")
        elif choice == "2":
            recs = recommend()
            simple_feedback(recs)
        elif choice == "3":
            print("Exiting program.")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    start()
