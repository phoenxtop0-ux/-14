from db import DATABASE, connection, initialize

if __name__ == "__main__":
    initialize()
    print("База готова:", DATABASE.name)
    with connection() as db:
        for table in ("users", "categories", "posters", "reviews"):
            total = db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
            print(f"{table:12} {total}")
